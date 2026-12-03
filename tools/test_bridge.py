#!/usr/bin/env python3
"""
Offline end-to-end test of optiondesk_bridge + the real stock60.py.

All network calls are replaced with a synthetic Upstox (instrument master, candles, quotes,
option chains), so the full scan pipeline - data gate, features, scoring, derivatives stage,
strike selection, report.txt - runs exactly as on the phone, just with made-up prices.

    python tools/test_bridge.py            (Python 3.11 + pandas 2.1.3 = the versions in the app)
"""
import gzip
import io
import json
import math
import os
import random
import shutil
import sys
import tempfile
from datetime import date, datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "app", "src", "main", "python"))

import requests  # noqa: E402
import stock60  # noqa: E402
import optiondesk_bridge as bridge  # noqa: E402

TOKEN = "eyJ0eXAiOiJKV1QiLCJhbGciOi.eyJzdWIiOiJURVNUVVNFUiIsImlhdCI6MTcwMDAwMDAwMH0.c2lnbmF0dXJlc2lnbmF0dXJl"
SYMS = {"ALPHA": ("NSE_EQ|INE000A01001", 1000.0, 0.0012), "BETA": ("NSE_EQ|INE000B01002", 500.0, -0.0012),
        "GAMMA": ("NSE_EQ|INE000C01003", 2000.0, 0.0004), "DELTA": ("NSE_EQ|INE000D01004", 750.0, 0.0009)}
LOT = 500
IST = stock60.IST
TODAY = stock60.now_ist().date()


def expiries():
    out, d = [], TODAY
    while len(out) < 3:
        d += timedelta(days=1)
        nxt = d + timedelta(days=7)
        if d.weekday() == 3 and nxt.month != d.month:          # last Thursday of the month
            out.append(d)
    return out


EXPS = expiries()


def instrument_master():
    rows = []
    for sym, (key, px, _) in SYMS.items():
        for j, e in enumerate(EXPS):
            ms = int(datetime(e.year, e.month, e.day, 15, 30).timestamp() * 1000)
            rows.append(dict(segment="NSE_FO", instrument_type="FUT", underlying_type="EQUITY", underlying_symbol=sym,
                             underlying_key=key, instrument_key=f"NSE_FO|{sym}FUT{j}", expiry=ms, lot_size=LOT))
            for k in range(-10, 11):
                strike = round(px * (1 + k * 0.01))
                for t in ("CE", "PE"):
                    rows.append(dict(segment="NSE_FO", instrument_type=t, underlying_type="EQUITY",
                                     underlying_symbol=sym, underlying_key=key, expiry=ms, lot_size=LOT,
                                     instrument_key=f"NSE_FO|{sym}{e:%y%m%d}{strike}{t}", strike_price=strike))
    rows.append(dict(segment="NSE_EQ", instrument_type="EQ", instrument_key="NSE_EQ|X"))
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode="wb") as gz:
        gz.write(json.dumps(rows).encode())
    return buf.getvalue()


LAST_PX = {}


def series(key, unit, interval, frm, to):
    """Deterministic random walk per instrument, sampled on the session grid."""
    sym = next((s for s, v in SYMS.items() if v[0] == key), None)
    base, drift = (SYMS[sym][1], SYMS[sym][2]) if sym else (22000.0, 0.0003)
    if key.startswith("NSE_FO|") and "FUT" in key:
        sym = key.split("|")[1].split("FUT")[0]
        base, drift = SYMS[sym][1] * 1.003, SYMS[sym][2]
    rng = random.Random(hash(key) & 0xFFFF)
    step = {"minutes": interval, "hours": 60 * interval}.get(unit)
    start = TODAY - timedelta(days=1500)
    px, rows, d = base * 0.55 if drift > 0 else base * 1.6, [], start
    if drift == 0:
        px = base
    while d <= to:
        if d.weekday() < 5:
            if step is None:
                bars = [datetime(d.year, d.month, d.day, 0, 0)]
            else:
                t0 = datetime(d.year, d.month, d.day, 9, 15)
                bars = [t0 + timedelta(minutes=m) for m in range(0, 375, step)]
            for ts in bars:
                k = 1 if step is None else 375 / step
                mu = drift / k
                sig = 0.012 / math.sqrt(k)
                o = px
                c = o * math.exp(mu + rng.gauss(0, sig))
                h = max(o, c) * (1 + abs(rng.gauss(0, sig / 2)))
                l_ = min(o, c) * (1 - abs(rng.gauss(0, sig / 2)))
                px = c
                if frm <= d <= to:
                    rows.append([ts.strftime("%Y-%m-%dT%H:%M:%S+05:30"), round(o, 2), round(h, 2), round(l_, 2),
                                 round(c, 2), int(rng.uniform(5e4, 3e5)), int(rng.uniform(1e6, 2e6))])
        d += timedelta(days=1)
    if step is not None or key not in LAST_PX:
        LAST_PX[key] = px
    return rows, px


def chain(key, expiry):
    sym = next(s for s, v in SYMS.items() if v[0] == key)
    spot = LAST_PX.get(key) or series(key, "days", 1, TODAY - timedelta(days=5), TODAY)[1]
    out = []
    dte = max((expiry - TODAY).days, 1) / 365
    for k in range(-10, 11):
        strike = round(spot * (1 + k * 0.01) / 5) * 5
        item = dict(strike_price=strike, underlying_spot_price=spot)
        for t, name in (("CE", "call_options"), ("PE", "put_options")):
            iv = 0.28
            p = stock60.bs_price(spot, strike, dte, iv, 0.065, t == "CE")
            g = stock60.bs_greeks(spot, strike, dte, iv, 0.065, t == "CE")
            item[name] = dict(instrument_key=f"NSE_FO|{sym}{expiry:%y%m%d}{strike}{t}",
                              market_data=dict(ltp=round(p, 2), bid_price=round(p * 0.997, 2),
                                               ask_price=round(p * 1.003, 2), bid_qty=5000, ask_qty=5000,
                                               volume=400000, oi=900000, prev_oi=800000, close_price=round(p, 2)),
                              option_greeks=dict(iv=iv * 100, delta=g["delta"], gamma=g["gamma"],
                                                 theta=g["theta"], vega=g["vega"], pop=50))
        out.append(item)
    return out


def fake_get(self, path, params=None, retries=4):
    from urllib.parse import unquote
    if "/v3/historical-candle/intraday/" in path:
        key, unit, interval = unquote(path.split("/intraday/")[1]).rsplit("/", 2)
        rows, _ = series(key, unit, int(interval), TODAY, TODAY)
        return dict(data=dict(candles=rows))
    if path.startswith("/v3/historical-candle/"):
        rest = unquote(path[len("/v3/historical-candle/"):])
        key, unit, interval, to, frm = rest.rsplit("/", 4)
        to_d, frm_d = date.fromisoformat(to), date.fromisoformat(frm)
        rows, _ = series(key, unit, int(interval), frm_d, min(to_d, TODAY - timedelta(days=1)))
        return dict(data=dict(candles=rows[::-1]))
    if path == "/v2/market-quote/quotes":
        out = {}
        for k in params["instrument_key"].split(","):
            px = LAST_PX.get(k) or series(k, "days", 1, TODAY - timedelta(days=3), TODAY)[1]
            out[k.replace("|", ":")] = dict(instrument_token=k, last_price=round(px, 2), oi=1500000, net_change=px * 0.01,
                                            volume=1000000, timestamp=datetime.now().isoformat() + "+05:30")
        return dict(data=out)
    if path == "/v2/option/chain":
        return dict(data=chain(params["instrument_key"], date.fromisoformat(params["expiry_date"])))
    raise AssertionError("unexpected path " + path)


class FakeResp:
    def __init__(self, content=b"", status=200):
        self.content, self.status_code, self.text = content, status, content.decode("latin1") if content else ""

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(str(self.status_code))

    def json(self):
        return json.loads(self.text)


MASTER = instrument_master()
calls = {"master_urls": []}


def fake_requests_get(url, *a, **k):
    if "instruments" in url:
        calls["master_urls"].append(url)
        return FakeResp(MASTER)
    return FakeResp(b"", 404)


class Listener:
    def __init__(self):
        self.lines = []

    def onLog(self, s):  # noqa: N802 (Java-style name, as called from Kotlin)
        self.lines.append(s)


def main():
    stock60.UpstoxClient.get = fake_get
    requests.get = fake_requests_get
    requests.Session.get = lambda self, url, *a, **k: fake_requests_get(url)
    base = tempfile.mkdtemp(prefix="od_")
    failures = []
    try:
        info = json.loads(bridge.script_info())
        print("script_info:", info)
        assert info["version"] == "6.0", info

        for tf in ("1day", "1hour", "15min"):
            lis = Listener()
            out = json.loads(bridge.run_scan(TOKEN, tf, base, json.dumps(dict(workers=2, top=4)), lis))
            if not out.get("ok"):
                print("\n".join(lis.lines[-30:]))
                failures.append(f"{tf}: {out.get('error')}")
                continue
            assert os.path.exists(out["report_txt"]), "report.txt missing"
            txt = open(out["report_txt"], encoding="utf-8").read()
            assert "SMART STOCKALPHA+" in txt
            leaked = [ln for ln in lis.lines if TOKEN in ln] + ([1] if TOKEN in txt else [])
            assert not leaked, "token leaked into logs/report"
            assert f"{os.sep}runs{os.sep}{tf}{os.sep}" in out["run_dir"]
            print(f"\n[{tf}] ok in {out['seconds']}s | verdict={out['verdict']} | regime={out['regime']} | "
                  f"funnel={out['funnel']} | candidates={len(out['candidates'])} | log lines={len(lis.lines)}")
            for c in out["candidates"]:
                print(f"   {c['rank']}. {c['symbol']:<6} {c['action']:<8} {c['state']:<9} score={c['tech_score']} "
                      f"price={c['price']} entry={c['entry']} t2={c['t2']} option={c['option']} key={c['option_key']} "
                      f"opt_entry={c['opt_entry']} reasons={c['reasons'][:1]}")
            json.dumps(out)
        # a second scan in the same minute must not overwrite the first one (separate folders per timeframe)
        assert len(os.listdir(os.path.join(base, "runs"))) == 3
        assert calls["master_urls"] and calls["master_urls"][0] == bridge.NSE_INSTRUMENTS_URL
        # blocked extra args
        bad = json.loads(bridge.run_scan(TOKEN, "1day", base, json.dumps(dict(extra_args="--out /sdcard"))))
        assert not bad["ok"] and "controlled by the app" in bad["error"], bad
        assert not json.loads(bridge.run_scan("", "1day", base))["ok"]
        assert not json.loads(bridge.run_scan(TOKEN, "2h", base))["ok"]
    finally:
        shutil.rmtree(base, ignore_errors=True)
    if failures:
        print("\nFAILED:", failures)
        sys.exit(1)
    print("\nALL BRIDGE TESTS PASSED")


if __name__ == "__main__":
    main()
