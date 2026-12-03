#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Option Desk  <->  stock60.py bridge  (runs inside the Android app through Chaquopy)

The scanner itself (stock60.py) is used UNCHANGED. This module only:
  * runs stock60.main() in-process for ONE timeframe with the token / folders the app supplies,
  * gives every timeframe its own output folder (stock60 names a run folder by the minute, so two
    timeframes started in the same minute would otherwise overwrite each other),
  * forwards stock60's log lines to the app (token redacted) for the progress screen,
  * downloads only the NSE part of the Upstox instrument master and keeps only the NSE_FO rows in
    memory (the complete master is far larger than a phone needs),
  * returns the ranked candidates + report.txt path as JSON for the results screen.

Public API (called from Kotlin):
    run_scan(token, timeframe, base_dir, options_json, listener) -> JSON string
    script_info() -> JSON string
"""
from __future__ import annotations

import datetime as _dt
import gzip
import json
import logging
import math
import os
import re
import shlex
import sys
import threading
import traceback

BRIDGE_VERSION = "1.0.0"

TIMEFRAME_KEYS = {"15min": "15min", "30min": "30min", "1hour": "1hour", "1day": "1day"}
TIMEFRAME_LABELS = {"15min": "15 mins", "30min": "30 mins", "1hour": "1 hr", "1day": "1 day"}

# options the app must control itself - never accepted from the "extra arguments" setting
_BLOCKED_ARGS = {"--token", "--out", "--cache", "--backtest", "--collect-iv", "--paper-review",
                 "--show-plan", "--timeframe", "-t", "--log-level", "--help", "-h"}

NSE_INSTRUMENTS_URL = "https://assets.upstox.com/market-quote/instruments/exchange/NSE.json.gz"

_scan_lock = threading.Lock()
_JWT_RE = re.compile(r"eyJ[\w-]{8,}\.[\w-]{8,}\.[\w-]{8,}")


def _redact(text, token=None) -> str:
    s = _JWT_RE.sub("<TOKEN>", str(text))
    if token and len(token) > 8:
        s = s.replace(token, "<TOKEN>")
    return s


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def _num(x, n=2):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    if math.isnan(v) or math.isinf(v):
        return None
    return round(v, n)


def _str(x):
    if x is None:
        return None
    if isinstance(x, (_dt.date, _dt.datetime)):
        return x.isoformat()
    return str(x)


def _json_default(o):
    if isinstance(o, float) and (math.isnan(o) or math.isinf(o)):
        return None
    if isinstance(o, (_dt.date, _dt.datetime)):
        return o.isoformat()
    try:                                     # numpy scalars
        return o.item()
    except Exception:
        return str(o)


class _ListenerHandler(logging.Handler):
    """Sends each formatted log record to the Kotlin listener (onLog(String))."""

    def __init__(self, listener, token):
        super().__init__(level=logging.INFO)
        self.listener = listener
        self.token = token
        self.setFormatter(logging.Formatter("%(asctime)s %(levelname)-7s %(message)s", "%H:%M:%S"))

    def emit(self, record):
        if self.listener is None:
            return
        try:
            self.listener.onLog(_redact(self.format(record), self.token))
        except Exception:
            pass                             # the UI must never break the scan


def _parse_extra_args(text: str):
    if not text or not str(text).strip():
        return []
    parts = shlex.split(str(text))
    for p in parts:
        flag = p.split("=", 1)[0]
        if flag in _BLOCKED_ARGS:
            raise ValueError(f"'{flag}' is controlled by the app and cannot be used in extra arguments")
    return parts


def _install_light_instrument_loader(s):
    """Replaces stock60.load_upstox_instruments with a phone-friendly version: NSE-only master
    (falls back to the complete master) and only NSE_FO rows are turned into a DataFrame.
    universe_from_upstox() only ever uses NSE_FO rows, so the result is identical."""
    import pandas as pd
    import requests

    original = s.load_upstox_instruments

    def load(cfg):
        os.makedirs(cfg.cache_dir, exist_ok=True)
        today = s.now_ist().date()
        path = os.path.join(cfg.cache_dir, f"upstox_instruments_{today:%Y%m%d}.json.gz")
        if not os.path.exists(path):
            last = None
            for url in (NSE_INSTRUMENTS_URL, s.UPSTOX_INSTRUMENTS_URL):
                try:
                    s.log.info("Downloading Upstox instrument master (%s) ...", url.rsplit("/", 1)[-1])
                    r = requests.get(url, timeout=120)
                    r.raise_for_status()
                    tmp = path + ".part"
                    with open(tmp, "wb") as fh:
                        fh.write(r.content)
                    os.replace(tmp, path)
                    last = None
                    break
                except Exception as e:     # noqa: BLE001
                    last = e
            if last is not None:
                raise last
            for old in os.listdir(cfg.cache_dir):    # keep only today's master on the phone
                if old.startswith("upstox_instruments_") and old != os.path.basename(path):
                    try:
                        os.remove(os.path.join(cfg.cache_dir, old))
                    except OSError:
                        pass
        try:
            with gzip.open(path, "rt", encoding="utf-8") as fh:
                rows = [r for r in json.load(fh) if r.get("segment") == "NSE_FO"]
        except Exception:
            os.remove(path)
            return original(cfg)
        return pd.DataFrame(rows)

    s.load_upstox_instruments = load
    return original


def _candidate_rows(s, ctx):
    rows = []
    for i, c in enumerate(ctx.get("ranked") or [], 1):
        f, side = c["f"], c["side"]
        p = f["plans"][side]
        fin = c.get("final") or {}
        der = c.get("der") or {}
        best = der.get("best")
        exp = der.get("expiry")
        opt_plan = (best or {}).get("plan") or {}
        sizing = fin.get("sizing") or {}
        rs = f.get("rs_pct")
        rows.append(dict(
            rank=i,
            symbol=f["symbol"],
            sector=(f.get("info") or {}).get("sector"),
            side=side,
            action="BUY CALL" if side == "LONG" else "BUY PUT",
            state=fin.get("state"),
            tech_score=_num(c.get("score"), 1),
            final_score=_num(fin.get("final_score"), 1),
            rel_strength=_num(rs if side == "LONG" else (100 - rs if rs is not None else None), 0),
            price=_num(f.get("price")),
            day_chg_pct=_num((f.get("day_chg") or 0) * 100 if f.get("day_chg") is not None else None),
            setup=p.get("setup"),
            entry=_num(p.get("entry")), stop=_num(p.get("stop")),
            t1=_num(p.get("t1")), t2=_num(p.get("t2")), t3=_num(p.get("t3")),
            rr=_num(p.get("rr2")), hold_days=p.get("hold_days"),
            underlying_key=(f.get("info") or {}).get("instrument_key"),
            lot_size=(f.get("info") or {}).get("lot_size"),
            option=s.opt_name(f["symbol"], exp, best["strike"], best["type"]) if best and exp else None,
            option_key=(best or {}).get("instrument_key"),
            strike=_num((best or {}).get("strike")),
            option_type=(best or {}).get("type"),
            expiry=_str(exp),
            square_off_by=_str(der.get("square_off_by")),
            opt_ltp=_num((best or {}).get("ltp")),
            opt_entry=_num(opt_plan.get("entry")), opt_stop=_num(opt_plan.get("stop")),
            opt_t1=_num(opt_plan.get("t1")), opt_t2=_num(opt_plan.get("t2")), opt_t3=_num(opt_plan.get("t3")),
            opt_rr=_num(opt_plan.get("rr")),
            iv=_num((best or {}).get("iv")), delta=_num((best or {}).get("delta"), 3),
            oi_lots=_num((best or {}).get("oi_lots"), 0), vol_lots=_num((best or {}).get("vol_lots"), 0),
            spread_pct=_num((best or {}).get("spread_pct")), strike_score=_num((best or {}).get("score"), 1),
            derivatives=((der.get("deriv") or {}).get("label")),
            lots=sizing.get("lots"),
            reasons=[t for _, t in (fin.get("tags") or [])],
        ))
    return rows


# ---------------------------------------------------------------------------
# public API
# ---------------------------------------------------------------------------
def script_info() -> str:
    try:
        import stock60 as s
        doc = (s.__doc__ or "").strip().splitlines()
        title = doc[0].strip() if doc else "stock60.py"
        m = re.search(r"v(\d+(?:\.\d+)+)", title)
        version = m.group(1) if m else "?"
    except Exception as e:                    # noqa: BLE001
        title, version = f"stock60.py could not be loaded: {e}", "?"
    return json.dumps(dict(title=title, version=version, bridge=BRIDGE_VERSION,
                           python=sys.version.split()[0]))


def run_scan(token, timeframe, base_dir, options_json="{}", listener=None) -> str:
    """Runs one stock60 scan. Always returns JSON: {ok, ...}. Never raises."""
    tf = TIMEFRAME_KEYS.get(str(timeframe))
    if tf is None:
        return json.dumps(dict(ok=False, error=f"unknown timeframe {timeframe}"))
    if not token:
        return json.dumps(dict(ok=False, error="No Upstox token - add and test it in Settings"))
    if not _scan_lock.acquire(blocking=False):
        return json.dumps(dict(ok=False, error="Another scan is already running"))

    handler = None
    root = logging.getLogger()
    old_level = root.level
    old_cwd = os.getcwd()
    s = None
    restore_loader = None
    original_run = None
    try:
        opts = json.loads(options_json or "{}")
        work = os.path.join(base_dir, "engine")                 # cache, settings.json, ban_list.txt, events.csv
        out_root = os.path.join(base_dir, "runs", tf)
        cache = os.path.join(work, "cache")
        for d in (work, out_root, cache):
            os.makedirs(d, exist_ok=True)
        os.chdir(work)                                          # stock60 reads optional files from the cwd

        handler = _ListenerHandler(listener, token)
        root.addHandler(handler)
        root.setLevel(logging.INFO)

        import stock60 as s                                     # noqa: F811
        restore_loader = _install_light_instrument_loader(s)
        captured = {}
        original_run = s.run

        def capture_run(cfg):
            ctx = original_run(cfg)
            captured["ctx"], captured["cfg"] = ctx, cfg
            return ctx

        s.run = capture_run

        argv = [tf, "--token", token, "--out", out_root, "--cache", cache, "--no-color",
                "--workers", str(int(opts.get("workers") or 3))]
        if opts.get("top"):
            argv += ["--top", str(int(opts["top"]))]
        if opts.get("max_symbols"):
            argv += ["--max-symbols", str(int(opts["max_symbols"]))]
        if opts.get("symbols"):
            argv += ["--symbols", ",".join(x.strip().upper() for x in str(opts["symbols"]).split(",") if x.strip())]
        if opts.get("capital"):
            argv += ["--capital", str(float(opts["capital"]))]
        argv += _parse_extra_args(opts.get("extra_args", ""))

        if listener is not None:
            shown = [a if a != token else "<TOKEN>" for a in argv]
            listener.onLog("stock60.py " + " ".join(shown))
        started = _dt.datetime.now()
        try:
            s.main(argv)
        except SystemExit as e:
            if "ctx" not in captured:
                msg = e.code if isinstance(e.code, str) else f"stock60 stopped (exit code {e.code})"
                return json.dumps(dict(ok=False, timeframe=tf, error=_redact(msg, token)))

        ctx = captured.get("ctx")
        if ctx is None:
            return json.dumps(dict(ok=False, timeframe=tf, error="stock60 finished without a result"))
        cfg = captured["cfg"]
        now = ctx["now"]
        run_dir = os.path.join(cfg.out_dir, f"{now:%Y%m%d_%H%M}")
        view = s.build_view(ctx)
        reg = ctx.get("regime") or {}
        result = dict(
            ok=True,
            timeframe=tf,
            timeframe_label=TIMEFRAME_LABELS[tf],
            generated=now.isoformat(),
            date=f"{now:%Y-%m-%d}",
            seconds=round((_dt.datetime.now() - started).total_seconds(), 1),
            run_dir=run_dir,
            report_txt=os.path.join(run_dir, "report.txt"),
            report_html=os.path.join(run_dir, "report.html"),
            verdict=list(view.get("verdict") or []),
            verdict_sub=view.get("sub"),
            regime=reg.get("regime"),
            regime_words=list(view.get("regime_words") or []),
            funnel=list(view.get("funnel") or []),
            derivatives_checked=bool(ctx.get("derivs_enabled")),
            deriv_problem=ctx.get("deriv_problem"),
            notes=[_redact(n, token) for n in (ctx.get("notes") or [])],
            skipped=ctx.get("skipped") or [],
            candidates=_candidate_rows(s, ctx),
            script_version=json.loads(script_info()).get("version"),
        )
        return json.dumps(result, default=_json_default)
    except Exception as e:                                       # noqa: BLE001
        tb = _redact(traceback.format_exc(limit=6), token)
        if listener is not None:
            try:
                listener.onLog(tb)
            except Exception:
                pass
        return json.dumps(dict(ok=False, timeframe=tf, error=_redact(f"{type(e).__name__}: {e}", token)))
    finally:
        if s is not None:
            if original_run is not None:
                s.run = original_run
            if restore_loader is not None:
                s.load_upstox_instruments = restore_loader
        if handler is not None:
            root.removeHandler(handler)
        root.setLevel(old_level)
        try:
            os.chdir(old_cwd)
        except OSError:
            pass
        _scan_lock.release()
