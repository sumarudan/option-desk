#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SMART STOCKALPHA+ v6.0  —  F&O stock & best option-strike selection engine
==========================================================================

What is new in v6.0 (accuracy fixes - same as Index56 / Commodity56)
-------------------------------------------------------------------
* Option R:R gate   : default 1.25 (was 1.5). With the stock R:R at 1:2, theta leaves the option at about
                      1:1.0-1.5, so 1.5 rejected most strikes even for good setups. --min-option-rr to tune.
* Option timing     : decay modelled in fractional sessions (each leg was rounded UP to whole days).
* Targets           : only MAJOR levels (3+ touch clusters, previous-week / 3-month / 52-week extremes) cap T2/T3;
                      minor levels (previous-day extreme, 2-touch clusters) cap only T1.
* Fresh triggers    : a pattern is TRIGGERED only within 3 bars of its breakout. Older breakouts are EXTENDED and
                      no longer chased at market (index backtest: chased entries -0.38R/trade vs +0.09R pending).
* After hours       : empty bid/ask and zero volume no longer reject every strike when the market is closed.
* Stale check       : freshest of the spot / futures timestamps.
* Data time         : "price data up to" shows when the last candle CLOSED (a 15m candle labelled 10:15 ends 10:30).
* Re-run --backtest on each timeframe: the old calibration was measured on the old rules.

What is new in v5.9
-------------------
* STRICTER VALIDATION     : a backtest calibration is only VALIDATED (and applied to live scans) when the test
                            covers at least --min-validate-days (default 180) and the "chance above zero" check
                            resamples whole DAYS, not single trades (trades on the same day move together).
                            The 60-day 15min and 120-day 30min calibrations would no longer have passed.
* PAPER TEST: SHORT PULLBACK (15min only, information only - NOT part of the normal picks)
                            Rule tested on 13 months of 15m data (train Nov-25..Aug-26, unseen Sep..Nov-26):
                              stock down >= 2% on the day, >= 0.5% weaker than NIFTY, full-day volume >= normal,
                              broke below its opening range, below VWAP; then a bounce up to VWAP - 0.5 ATR that
                              closes red. Entry next candle (market), stop above max(bounce high, VWAP) + 0.2 ATR,
                              exit at the NEXT session's close (no target). One signal per stock per day.
                            Backtest (stock move, 0.10% cost): train +0.21R, unseen +0.17R per trade - but the
                            edge disappears at 0.20% cost and swings strongly month to month. PAPER TRADE ONLY.
                            Every signal is appended to output/paper_journal_short_pullback.csv;
                            python3 stock59.py --paper-review   scores each logged signal from the candles.
                            --no-paper-test turns the section off.

What is new in v5.8 (fixes found by reviewing live scans against the day's actual movers)
-----------------------------------------------------------------------------------------
* EXPIRY CHECK BEFORE THE SHORTLIST : stocks with no option expiry that is safe for the holding period
                            (e.g. a stock leaving F&O that only has the current-month contract) are moved to
                            SKIPPED before the top-N is filled, so they no longer take a shortlist slot.
* MOMENTUM LEADERS        : a separate, information-only list of the day's strongest movers in each stock's
                            direction, with distance from EMA20 and a PULLBACK ZONE (EMA20 + 1..2 ATR). The
                            backtest showed entries 1-2 ATR from EMA20 earned the most per trade, so the engine
                            still does not chase; you simply see the leaders. --leaders N (default 10, 0 = off).
                            Also saved as momentum_leaders.csv.
* --top default 15        : 15 stocks (was 8) go to the futures / option-chain stage.
* Label fix               : the setup called "Momentum (no pattern)" was given when the trend was NOT aligned.
                            It is now "No trend, no pattern".
* Old data is no longer silent : if today's intraday candles could not be downloaded, the report warns, the
                            affected stocks are listed, and they are capped at WAIT (never TRIGGERED / READY).
* Sizing made visible     : every candidate shows what 1 lot risks (Rs and % of capital) and the capital you
                            would need for 1 lot at the current risk %. --min-one-lot buys 1 lot when the
                            budget is too small but 1 lot still risks no more than --max-risk.
                            The report warns when most candidates size to 0 lots.

What is new in v5.7 (option-buyer checks - each one is shown with its data in every report)
------------------------------------------------------------------------------------------
* 1) IV PERCENTILE        : today's ATM IV vs this stock's own daily ATM-IV history
                            (cache/iv_history/SYMBOL.csv). Blocks buying at >= --max-ivp (default 80)
                            once --ivp-min-days (default 20) days are saved; until then it is shown as
                            NOT APPLIED. Run  --collect-iv  once a day to build history for ALL F&O stocks.
* 2) VOLATILITY EDGE      : (forecast realised vol - strike IV) / IV for every strike. Scores the strike
                            (5 pts) and blocks strikes below --min-vol-edge (default -25%).
                            A strong signal (score >= --strong-score AND derivatives CONFIRM) may override
                            checks 1 and 2 - the override is printed.
* 3) FRACTIONAL KELLY     : lots = capital x min(kelly_fraction x f*, max_risk) / risk per lot, with f* from
                            the backtest win rate and win/loss ratio (validated calibration, >= 30 trades);
                            otherwise a fixed --fallback-risk (default 0.5%). Kelly <= 0 -> WAIT, 0 lots.
                            --capital (default 5,00,000), --kelly-fraction (0.25), --max-risk (2%).
* OPTION-CHAIN SNAPSHOTS  : every chain fetched is saved to cache/chain_snapshots/DATE/ (csv.gz) - your own
                            history for a future option-premium backtest. --no-chain-snapshot to switch off.
* OUTPUT                  : console, report.txt, report_detailed.md, report.html and report.json show the
                            three checks with their inputs; buyer_checks.csv has one row per candidate.

What is new in v5.6 (volatility engine + honest validation)
-----------------------------------------------------------
* Volatility estimators   : Parkinson, Garman-Klass, Rogers-Satchell and Yang-Zhang range estimators,
                            ATR-implied sigma and close-to-close HV, all on daily bars.
* GARCH(1,1) forecast     : fitted by maximum likelihood with numpy only (no new packages). Forecasts the
                            average daily sigma over the holding period, so a volatility spike is expected
                            to fade. Falls back to EWMA when there are < 120 daily bars.
* Expected move fixed     : v5.5 averaged ATR*sqrt(H) with HV. ATR is ~1.3-1.6x sigma, so the "realistic
                            target" gate was too lenient. Now: price x forecast sigma x sqrt(H).
                            --vol-model legacy restores the v5.5 formula.
* Touch probabilities     : each plan shows the chance that T1 / T2 / stop trade within the holding period.
* IV vs FORECAST vol      : the IV/HV option gate compares IV with the forecast volatility over the hold
                            (IV is forward-looking), not with the last 20 days.
* --vol-model             : blend (default) | garch | yang_zhang | garman_klass | parkinson |
                            rogers_satchell | close | atr | legacy
* Walk-forward calibration: rules are re-learned before each of 5 test slices and judged only on unseen
                            slices + a bootstrap test (>= 80% chance the edge is above zero) before a
                            calibration is applied. (Index/Stock now use the Commodity engine's method.)
* Component diagnostics   : the backtest reports which score components (and the volatility facts
                            info_vol_regime / info_p_t2) separated winners from losers.

What is new in v5.5 (bug fixes - signal logic otherwise unchanged)
------------------------------------------------------------------
* Cache keeps its history : a live scan no longer cuts the on-disk OHLCV cache down to the bars it
                            needs. Older bars stay on disk (up to 6 years); each run reads only its
                            window. Backtests and research scripts keep their multi-year history.
* One holding period      : a plan's hold_days is capped at the configured holding period, so the
                            "realistic move" check, time exit, event window and expiry choice all
                            use the same number of sessions.
* IST dates in reports    : days-to-expiry in the reports use the IST date, not the computer clock.
* Failed breakouts        : a breakout that closes back inside its level by more than 0.1 ATR is
                            FAILED (was: only beyond 0.3 ATR), so the same failed level is not
                            re-signalled as READY.

What is new in v5.4 (safety + correctness)
------------------------------------------
* F&O BAN LIST gate      : stocks in the NSE ban period are skipped (no fresh positions allowed).
                           Source: NSE fo_secban.csv, or your own ban_list.txt (one symbol per line).
* RESULTS / EVENT gate   : stocks with a board meeting / results / corporate event inside the
                           holding window are skipped (IV-crush + gap risk). Source: NSE event
                           calendar, or your own events.csv (columns: symbol,date[,purpose]).
* PHYSICAL SETTLEMENT    : an expiry is only used if the planned exit is at least --settle-buffer
                           sessions (default 4) before expiry. The report shows a "square off by" date.
* Merged stub candles    : the short 15:15-15:30 bar on 30min / 1hour charts is merged into the
                           previous bar, so ATR, ranges and patterns are not distorted.
* Upstox rate limiting   : per-second, per-minute and per-30-minute caps (--upstox-rpm, --upstox-r30m).
* Turnover / HV          : no longer diluted by today's unfinished session.
* Strike list            : keeps the 8 strikes nearest the target delta instead of the first 8 by index.
* Market open            : options are not rejected for "no trades yet" in the first 30 minutes.
* Clear messages         : "token rejected" is reported separately from "no token"; relative strength
                           warns when it is ranked against a small --symbols subset.

Pipeline (see spec section 43):
    ALL CURRENT F&O STOCKS -> OHLCV on the chosen timeframe (15min/30min/1hour/1day),
    exactly as many bars as the indicators need (+ a daily context series)
    -> DATA QUALITY GATE -> TECHNICAL FEATURE ENGINE (trend, momentum, volume,
    volatility, structure, patterns, relative strength, higher-TF context)
    -> LONG / SHORT SCORE -> TOP TECHNICALLY QUALIFIED STOCKS
    -> LIVE FUTURES + OPTION CHAIN -> DERIVATIVE CONFIRMATION
    -> EXPIRY SELECTION -> 3-6 STRIKES -> LIQUIDITY HARD GATE -> STRIKE SCORE
    -> EXPECTED MOVE + R:R VALIDATION -> READY / TRIGGERED / WAIT / NO TRADE

Data sources
------------
* Universe      : Upstox instrument master (current NSE F&O contracts)
* Sector map    : NSE Nifty-500 list (Industry column only - Upstox has no sector field),
                  or your own sector_map.csv (columns: symbol,sector). Sector PRICES come from Upstox.
* OHLCV         : Upstox v3 historical candles (Upstox is the ONLY market-data source)
* Futures/Options: Upstox v2 market quotes + option chain (needs access token)

Setup
-----
    pip install pandas numpy requests
    export UPSTOX_ACCESS_TOKEN="your_daily_token"      # Windows: set UPSTOX_ACCESS_TOKEN=...

Run
---
    python stock59.py                         # full universe scan, 1hour (default)
    python stock59.py 15min                   # timeframe: 15min | 30min | 1hour | 1day
    python stock59.py --timeframe 1day
    python stock59.py --show-plan             # print bars/days needed per timeframe and exit
    python stock59.py 1hour --bars 800        # download more bars than the minimum
    python stock59.py --symbols RELIANCE,SBIN,INFY
    python stock59.py --max-symbols 40 --top 6 --holding-days 5
    python stock59.py --workers 4             # parallel threads (default 4)

Outputs go to ./output/<timestamp>/ (report.html, report.txt, report_detailed.md, report.json, technical_scan.csv,
strikes_<SYMBOL>.csv, rejected_data.csv). OHLCV is cached in ./cache/ so later
runs only download the missing bars.

This is an analytical tool, not investment advice. Option estimates are model
approximations that depend on the underlying's path, IV and time decay.
"""
from __future__ import annotations

import argparse
import bisect
import gzip
import html
import json
import logging
import math
import os
import re
import sys
import threading
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from datetime import date, timedelta, time as dtime
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import quote

import numpy as np
import pandas as pd
import requests


# =============================================================================
# CONSTANTS
# =============================================================================
IST = "Asia/Kolkata"
log = logging.getLogger("stockalpha")

SESSION_OPEN = dtime(9, 15)
SESSION_CLOSE = dtime(15, 30)

UPSTOX_BASE = "https://api.upstox.com"
UPSTOX_INSTRUMENTS_URL = "https://assets.upstox.com/market-quote/instruments/exchange/complete.json.gz"
NIFTY500_URL = "https://niftyindices.com/IndexConstituent/ind_nifty500list.csv"
BROWSER_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/126.0 Safari/537.36",
    "Accept": "*/*",
}

NSE_HOME = "https://www.nseindia.com"
NSE_BAN_URLS = ("https://nsearchives.nseindia.com/content/fo/fo_secban.csv",
                "https://archives.nseindia.com/content/fo/fo_secban.csv")
NSE_EVENT_URLS = ("https://www.nseindia.com/api/event-calendar?index=equities",
                  "https://www.nseindia.com/api/corporate-board-meetings?index=equities"
                  "&from_date={frm}&to_date={to}")
BAN_FILE = "ban_list.txt"                   # optional manual F&O ban list (overrides NSE download)
EVENTS_FILE = "events.csv"                  # optional manual events: symbol,date[,purpose] (added to NSE data)

NIFTY_UPSTOX_KEY = "NSE_INDEX|Nifty 50"      # instrument key - NOT your access token
TOKEN_FILE = "upstox_token.txt"             # optional: put your access token in this file (one line)

_JWT_RE = re.compile(r"eyJ[\w-]{8,}\.[\w-]{8,}\.[\w-]{8,}")
_KEY_RE = re.compile(r"^(NSE|BSE|MCX|NCD|BCD)_[A-Z]+\|.+$")


def redact(text: str) -> str:
    """Never let an access token reach the console or log files."""
    return _JWT_RE.sub("<ACCESS-TOKEN-REDACTED>", str(text))


def check_instrument_key(key: str) -> None:
    if key and _JWT_RE.search(key):
        raise ValueError("An ACCESS TOKEN was passed where an INSTRUMENT KEY belongs "
                         "(e.g. 'NSE_INDEX|Nifty 50'). Do not paste the token into the code - "
                         f"use --token, the UPSTOX_ACCESS_TOKEN variable, or {TOKEN_FILE}.")
    if key and not _KEY_RE.match(key):
        raise ValueError(f"'{key}' is not a valid Upstox instrument key (expected e.g. 'NSE_EQ|INE002A01018')")


def load_token(cli_value: Optional[str]) -> Tuple[Optional[str], str]:
    """Token priority: --token  >  UPSTOX_ACCESS_TOKEN env var  >  upstox_token.txt"""
    if cli_value:
        return cli_value.strip(), "--token"
    env = os.getenv("UPSTOX_ACCESS_TOKEN")
    if env:
        return env.strip(), "UPSTOX_ACCESS_TOKEN"
    for folder in (os.getcwd(), os.path.dirname(os.path.abspath(__file__))):
        path = os.path.join(folder, TOKEN_FILE)
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                tok = fh.read().strip()
            if tok:
                return tok, path
    return None, "none"
INDEX_UNDERLYINGS = {"NIFTY", "BANKNIFTY", "FINNIFTY", "MIDCPNIFTY", "NIFTYNXT50", "SENSEX", "BANKEX"}

# Nifty-500 "Industry" -> (sector name, Upstox index key)
SECTOR_INDEX: Dict[str, Tuple[str, str]] = {
    "Financial Services": ("Financials", "NSE_INDEX|Nifty Fin Service"),
    "Information Technology": ("IT", "NSE_INDEX|Nifty IT"),
    "Automobile and Auto Components": ("Auto", "NSE_INDEX|Nifty Auto"),
    "Healthcare": ("Pharma/Healthcare", "NSE_INDEX|Nifty Pharma"),
    "Fast Moving Consumer Goods": ("FMCG", "NSE_INDEX|Nifty FMCG"),
    "Metals & Mining": ("Metals", "NSE_INDEX|Nifty Metal"),
    "Oil Gas & Consumable Fuels": ("Energy", "NSE_INDEX|Nifty Energy"),
    "Power": ("Energy", "NSE_INDEX|Nifty Energy"),
    "Realty": ("Realty", "NSE_INDEX|Nifty Realty"),
    "Media Entertainment & Publication": ("Media", "NSE_INDEX|Nifty Media"),
    "Construction": ("Infra", "NSE_INDEX|Nifty Infra"),
    "Construction Materials": ("Infra", "NSE_INDEX|Nifty Infra"),
    "Telecommunication": ("Infra", "NSE_INDEX|Nifty Infra"),
    "Capital Goods": ("Infra", "NSE_INDEX|Nifty Infra"),
    "Chemicals": ("Commodities", "NSE_INDEX|Nifty Commodities"),
}

STATUS_WEIGHT = {"TRIGGERED": 1.0, "READY": 0.85, "FORMING": 0.5, "EXTENDED": 0.3, "FAILED": 0.0}
FRESH_TRIGGER_BARS = 3          # v6.0: a breakout is TRIGGERED only if it closed beyond the level within this many bars

# =============================================================================
# TIMEFRAMES & HOW MUCH DATA EACH ONE NEEDS
# =============================================================================
SESSION_MINUTES = 375                    # NSE cash session 09:15-15:30
TRADING_DAYS_PER_YEAR = 248


@dataclass(frozen=True)
class Timeframe:
    key: str
    label: str
    minutes: int                  # bar length (1day = one full session)
    upstox_unit: str
    upstox_interval: int
    upstox_chunk_days: int        # Upstox v3 maximum date range per request
    mid_minutes: Optional[int]    # intermediate timeframe built from primary bars (None -> weekly)
    mid_label: str
    default_hold_days: int

    @property
    def intraday(self) -> bool:
        return self.key != "1day"

    @property
    def stub_minutes(self) -> int:
        """Length of the session's last, shorter candle (e.g. 15:15-15:30 = 15 on 30min / 1hour)."""
        return SESSION_MINUTES % self.minutes if self.intraday else 0

    @property
    def merges_stub(self) -> bool:
        """A stub of at most half a bar is merged into the previous bar."""
        return 0 < self.stub_minutes <= self.minutes / 2

    @property
    def bars_per_day(self) -> int:
        if not self.intraday:
            return 1
        return SESSION_MINUTES // self.minutes if self.merges_stub else math.ceil(SESSION_MINUTES / self.minutes)


TIMEFRAMES: Dict[str, Timeframe] = {
    "15min": Timeframe("15min", "15m", 15, "minutes", 15, 28, 60, "1H", 2),
    "30min": Timeframe("30min", "30m", 30, "minutes", 30, 88, 120, "2H", 3),
    "1hour": Timeframe("1hour", "1H", 60, "hours", 1, 88, 240, "4H", 5),
    "1day": Timeframe("1day", "1D", SESSION_MINUTES, "days", 1, 3000, None, "Weekly", 10),
}
DAILY_TF = TIMEFRAMES["1day"]
TF_ALIASES = {
    "15": "15min", "15m": "15min", "15min": "15min", "15mins": "15min", "15minute": "15min",
    "30": "30min", "30m": "30min", "30min": "30min", "30mins": "30min", "30minute": "30min",
    "60": "1hour", "60m": "1hour", "60min": "1hour", "1h": "1hour", "1hr": "1hour", "1hour": "1hour",
    "hour": "1hour", "hourly": "1hour",
    "1d": "1day", "1day": "1day", "day": "1day", "daily": "1day", "d": "1day",
}


def bar_end(ts: pd.Timestamp, tf: Timeframe) -> pd.Timestamp:
    """When the candle starting at `ts` is complete (a merged last bar runs to 15:30)."""
    close = ts.normalize() + pd.Timedelta(hours=15, minutes=30)
    if not tf.intraday:
        return close
    end = ts + pd.Timedelta(minutes=tf.minutes)
    if tf.merges_stub and (close - end) <= pd.Timedelta(minutes=tf.minutes / 2):
        end = close
    return min(end, close)


def today_candle_expected(now: pd.Timestamp, tf: Timeframe) -> bool:
    """v5.8: True when at least one completed candle of TODAY should exist (weekday, past the first bar;
    daily bars only after the close). NSE holidays are not modelled - on a holiday the warning says so."""
    if now.weekday() >= 5:
        return False
    first_done = now.normalize() + pd.Timedelta(hours=9, minutes=15) + pd.Timedelta(minutes=tf.minutes if tf.intraday else 0)
    if not tf.intraday:
        first_done = now.normalize() + pd.Timedelta(hours=15, minutes=45)
    return now >= first_done + pd.Timedelta(minutes=2)


def session_complete(ts: pd.Timestamp, tf: Timeframe) -> bool:
    return bar_end(ts, tf) >= ts.normalize() + pd.Timedelta(hours=15, minutes=30)


def shift_sessions(d: date, n: int) -> date:
    """Move n weekdays forward (n > 0) or backward (n < 0). NSE holidays are not modelled."""
    roll = "forward" if n >= 0 else "backward"
    return pd.Timestamp(np.busday_offset(np.datetime64(d), n, roll=roll)).date()


def parse_timeframe(text: str) -> Timeframe:
    key = TF_ALIASES.get(str(text).strip().lower().replace(" ", ""))
    if not key:
        raise ValueError(f"unknown timeframe '{text}' (use 15min, 30min, 1hour or 1day)")
    return TIMEFRAMES[key]


def ema_warmup_bars(period: int, tolerance: float = 0.02) -> int:
    """Bars until an EMA's arbitrary starting value weighs less than `tolerance`.
    Each bar the old value is multiplied by (1 - 2/(period+1))."""
    return math.ceil(math.log(tolerance) / math.log(1 - 2 / (period + 1)))


def trading_to_calendar_days(trading_days: int) -> int:
    return math.ceil(trading_days * 365 / TRADING_DAYS_PER_YEAR) + 7   # + weekend/holiday buffer


def data_plan(tf: Timeframe, safety: float = 0.10, bars_override: Optional[int] = None,
              days_override: Optional[int] = None) -> dict:
    """Works out how many bars each calculation needs and converts that to a download range."""
    primary_needs = {
        "EMA200 (start-value influence < 2%)": ema_warmup_bars(200),
        "Bollinger-width percentile (150-bar history)": 150 + 20 + 12,
        "Pattern lookback (VCP / triangles / channels)": 150 + 10,
        "EMA50 + 50-bar volume average": ema_warmup_bars(50),
        "ADX / RSI (Wilder smoothing) warm-up": 5 * 14,
    }
    core = max(primary_needs.values())
    bars = bars_override or math.ceil(core * (1 + safety))
    td = math.ceil(bars / tf.bars_per_day)
    days = days_override or trading_to_calendar_days(td)
    context_needs = {
        "52-week high / low": TRADING_DAYS_PER_YEAR,
        "Weekly EMA20 (in daily bars)": ema_warmup_bars(20) * 5,
        "Daily EMA50": ema_warmup_bars(50),
    }
    ctx_bars = math.ceil(max(context_needs.values()) * (1 + safety))
    nifty_bars = math.ceil(ema_warmup_bars(200) * (1 + safety))       # daily EMA200 for the market regime
    if not tf.intraday:                                                # primary IS the daily series
        ctx_bars = max(ctx_bars, bars)
    ctx_days = trading_to_calendar_days(ctx_bars)
    nifty_days = max(trading_to_calendar_days(nifty_bars), days if not tf.intraday else 0)
    return dict(tf=tf, primary_needs=primary_needs, core_bars=core, bars=bars, trading_days=td, days=days,
                context_needs=context_needs, context_bars=ctx_bars, context_days=ctx_days,
                nifty_bars=nifty_bars, nifty_days=nifty_days,
                min_bars=math.floor(0.9 * min(core, bars)))


def format_plan(pl: dict) -> str:
    tf = pl["tf"]
    L = [f"  DATA PLAN  -  timeframe {tf.key}  ({tf.bars_per_day} bar(s) per trading day)",
         "  Bars each calculation needs on the " + tf.label + " chart:"]
    for k, v in pl["primary_needs"].items():
        mark = "  <- longest" if v == pl["core_bars"] else ""
        L.append(f"      {k:<48} {v:>4} bars{mark}")
    L.append(f"  Download : {pl['bars']} bars = {pl['trading_days']} trading days = about {pl['days']} calendar days"
             f"  (~{pl['days'] / 30.4:.1f} months)")
    if tf.intraday:
        L.append(f"  Context  : {pl['context_bars']} daily bars = about {pl['context_days']} days "
                 f"(52-week levels, daily ATR, daily/weekly trend)")
    L.append(f"  Regime   : NIFTY {pl['nifty_bars']} daily bars = about {pl['nifty_days']} days (daily EMA200)")
    return "\n".join(L)


# =============================================================================
# CONFIG
# =============================================================================
@dataclass
class Config:
    upstox_token: Optional[str] = None
    timeframe: str = "1hour"             # 15min | 30min | 1hour | 1day
    bars: Optional[int] = None           # override: primary bars to download (default = calculated)
    lookback_days: Optional[int] = None  # override: calendar days to download
    bar_safety: float = 0.10             # extra bars on top of the calculated minimum
    cache_dir: str = "cache"
    out_dir: str = "output"
    no_cache: bool = False
    symbols: Optional[List[str]] = None
    max_symbols: Optional[int] = None
    workers: int = 4                     # parallel worker threads
    upstox_rps: float = 8.0              # global Upstox request rate across ALL threads
    upstox_rpm: float = 400.0            # max requests per rolling minute (set to your plan's cap)
    upstox_r30m: float = 1800.0          # max requests per rolling 30 minutes (set to your plan's cap)
    # ---- data quality gate
    max_gap_days: int = 7
    stale_trading_days: int = 3
    max_bar_jump: float = 0.30           # >30% single-bar move = unadjusted split / bad print
    # ---- technical stage
    swing_k: int = 3
    min_direction_score: float = 45.0
    direction_margin: float = 8.0
    min_tech_score: float = 55.0
    min_score_from_user: bool = False    # True when --min-score was given (calibration will not override it)
    top_n: int = 15                      # v5.8: was 8
    leaders_n: int = 10                  # v5.8: rows in the MOMENTUM LEADERS list (0 = off)
    paper_test: bool = True              # v5.9: SHORT-PULLBACK paper-test section (15min only)
    min_validate_days: int = 180         # v5.9: shortest backtest that may be VALIDATED
    min_one_lot: bool = False            # v5.8: size 1 lot when the budget is short but 1 lot <= max_risk_pct
    min_turnover_cr: float = 25.0        # 20D avg daily traded value (Rs crore)
    holding_days: Optional[int] = None   # default depends on timeframe (15m:2, 30m:3, 1H:5, 1D:10)
    # ---- option stage
    min_dte: int = 6
    max_expiries: int = 2                # option chains downloaded per stock (among the SAFE expiries)
    max_expiry_scan: int = 3             # expiries considered before the settlement filter
    settle_buffer_days: int = 4          # square off this many sessions before expiry (physical settlement)
    # ---- tradability
    check_ban: bool = True               # skip stocks in the NSE F&O ban period
    check_events: bool = True            # skip stocks with a board meeting / results inside the holding window
    max_spread_pct: float = 3.0
    min_opt_volume_lots: float = 20.0
    min_opt_oi_lots: float = 50.0
    oi_in_lots: bool = False             # Upstox reports OI/volume as quantity
    risk_free: float = 0.065
    max_iv_hv_ratio: float = 2.0
    min_rr: float = 2.0
    min_option_rr: float = 1.25          # v6.0: was 1.5 - unreachable when the stock R:R is 1:2 (theta eats ~25-35%)
    stale_minutes: int = 20
    color: bool = True                   # coloured console output
    # ---- backtest / calibration
    test_days: Optional[int] = None      # backtest period (calendar days); default per timeframe
    bt_step: int = 1                     # evaluate every Nth bar in the backtest
    bt_cost_pct: float = 0.10            # round-trip cost + slippage, % of price
    bt_fill_bars: int = 3                # a pending entry order stays valid for this many bars
    # ---- option-buyer checks (v5.7)
    max_ivp: float = 80.0                # block buying when the IV percentile is at/above this
    ivp_min_days: int = 20               # days of IV history needed before the IV percentile is applied
    min_vol_edge: float = -0.25          # block strikes whose (forecast vol - IV) / IV is below this
    strong_signal_score: float = 75.0    # score that, with CONFIRMING derivatives, may override checks 1-2
    capital: float = 500000.0            # trading capital (Rs) for the Kelly position size
    kelly_fraction: float = 0.25         # fraction of full Kelly
    max_risk_pct: float = 2.0            # never risk more than this % of capital on one trade
    fallback_risk_pct: float = 0.5       # risk per trade when no validated backtest exists
    kelly_min_trades: int = 30           # backtest trades needed to trust the Kelly inputs
    chain_snapshots: bool = True         # save every option chain fetched (cache/chain_snapshots/)
    vol_model: str = "blend"             # v5.6: blend | garch | yang_zhang | garman_klass | parkinson | ... | legacy
    vol_window: int = 20                 # daily bars used by the range-based estimators
    trail_atr_mult: float = 2.5          # trailing stop distance (x primary-timeframe ATR)
    use_calibration: bool = True
    exit_scheme: str = "fixed_t2"        # fixed_t2 | partial_trail  (calibration may change it)
    blocked_setups: Tuple[str, ...] = ()
    setup_stats: Dict[str, dict] = field(default_factory=dict)
    calibration: Optional[dict] = None


# =============================================================================
# SMALL HELPERS
# =============================================================================
def isnum(x) -> bool:
    try:
        return x is not None and not math.isnan(float(x)) and not math.isinf(float(x))
    except (TypeError, ValueError):
        return False


def nz(x, default=0.0) -> float:
    return float(x) if isnum(x) else default


def r2(x, n=2):
    return round(float(x), n) if isnum(x) else None


def now_ist() -> pd.Timestamp:
    return pd.Timestamp.now(tz=IST)


def is_market_open(ts: pd.Timestamp) -> bool:
    return ts.weekday() < 5 and SESSION_OPEN <= ts.time() <= SESSION_CLOSE


def fmt(x, n=2, dash="—"):
    if not isnum(x):
        return dash
    return f"{float(x):,.{n}f}"


def pct(x, n=2):
    return "—" if not isnum(x) else f"{float(x) * 100:+.{n}f}%"


# =============================================================================
# UPSTOX CLIENT
# =============================================================================
class UpstoxAuthError(RuntimeError):
    pass


class RateLimiter:
    """Thread-safe request pacer shared by all worker threads.

    Each call to wait() reserves the next free time slot: slots are at least 1/rate seconds
    apart, and no rolling 60-second / 30-minute window holds more than `per_minute` /
    `per_30min` slots. N threads together therefore never exceed any of the caps.
    """

    def __init__(self, rate: float, per_minute: Optional[float] = None, per_30min: Optional[float] = None):
        self.interval = 1.0 / rate if rate and rate > 0 else 0.0
        self.windows = [(w, int(n)) for w, n in ((60.0, per_minute), (1800.0, per_30min)) if n and n >= 1]
        self._maxw = max((w for w, _ in self.windows), default=0.0)
        self._lock = threading.Lock()
        self._next = 0.0
        self._hist: List[float] = []          # reserved slot times, sorted

    def wait(self) -> None:
        if not self.interval and not self.windows:
            return
        with self._lock:
            now = time.monotonic()
            if self._hist:
                cut = bisect.bisect_left(self._hist, now - self._maxw)
                if cut:
                    del self._hist[:cut]
            slot = max(now, self._next)
            for w, n in self.windows:
                inside = len(self._hist) - bisect.bisect_right(self._hist, slot - w)
                if inside >= n:
                    slot = max(slot, self._hist[len(self._hist) - n] + w + 1e-3)
            self._next = slot + self.interval
            if self.windows:
                bisect.insort(self._hist, slot)
        delay = slot - now
        if delay > 0:
            if delay > 5:
                log.info("Upstox rate cap reached - pausing %.0fs", delay)
            time.sleep(delay)


class UpstoxClient:
    """Upstox REST client. One requests.Session per thread (Session is not
    guaranteed thread-safe) and one global RateLimiter for all threads."""

    def __init__(self, token: Optional[str], rps: float, rpm: Optional[float] = None, r30m: Optional[float] = None):
        self.token = token
        self.limiter = RateLimiter(rps, rpm, r30m)
        self._local = threading.local()

    @property
    def s(self) -> requests.Session:
        sess = getattr(self._local, "session", None)
        if sess is None:
            sess = requests.Session()
            sess.headers.update({"Accept": "application/json"})
            if self.token:
                sess.headers["Authorization"] = f"Bearer {self.token}"
            self._local.session = sess
        return sess

    @property
    def authed(self) -> bool:
        return bool(self.token)

    def get(self, path: str, params: Optional[dict] = None, retries: int = 4) -> dict:
        if self.token and self.token in path:
            raise ValueError("Access token found inside a request URL - it was used as an instrument key. "
                             "Check NIFTY_UPSTOX_KEY and any edits near the top of the script.")
        if params and params.get("instrument_key"):
            for k in str(params["instrument_key"]).split(","):
                check_instrument_key(k)
        last: Any = None
        for attempt in range(retries):
            self.limiter.wait()
            try:
                r = self.s.get(UPSTOX_BASE + path, params=params, timeout=30)
            except requests.RequestException as e:
                last = e
                time.sleep(1.5 * (attempt + 1))
                continue
            if r.status_code in (401, 403):
                raise UpstoxAuthError(redact(f"HTTP {r.status_code}: {r.text[:200]}"))
            if r.status_code == 429 or r.status_code >= 500:
                last = f"HTTP {r.status_code}"
                time.sleep(2 ** attempt)
                continue
            if r.status_code >= 400:
                raise RuntimeError(redact(f"HTTP {r.status_code} {path}: {r.text[:300]}"))
            return r.json()
        raise RuntimeError(redact(f"GET {path} failed after {retries} tries: {last}"))

    def candles(self, key: str, unit: str, interval: int, frm: date, to: date, chunk_days: int) -> list:
        check_instrument_key(key)
        rows, end = [], to
        while end >= frm:
            start = max(frm, end - timedelta(days=chunk_days - 1))
            path = (f"/v3/historical-candle/{quote(key, safe='')}/{unit}/{interval}/"
                    f"{end:%Y-%m-%d}/{start:%Y-%m-%d}")
            j = self.get(path)
            rows.extend((j.get("data") or {}).get("candles") or [])
            end = start - timedelta(days=1)
        return rows

    def intraday(self, key: str, unit: str, interval: int) -> list:
        check_instrument_key(key)
        j = self.get(f"/v3/historical-candle/intraday/{quote(key, safe='')}/{unit}/{interval}")
        return (j.get("data") or {}).get("candles") or []

    def quotes(self, keys: List[str]) -> Dict[str, dict]:
        j = self.get("/v2/market-quote/quotes", params={"instrument_key": ",".join(keys)})
        out = {}
        for k, v in (j.get("data") or {}).items():
            out[v.get("instrument_token") or k] = v
        return out

    def option_chain(self, key: str, expiry: date) -> list:
        j = self.get("/v2/option/chain", params={"instrument_key": key, "expiry_date": expiry.isoformat()})
        return j.get("data") or []


def candles_to_df(rows: list) -> pd.DataFrame:
    cols = ["ts", "open", "high", "low", "close", "volume", "oi"]
    if not rows:
        return pd.DataFrame(columns=cols[1:])
    df = pd.DataFrame([list(r[:7]) + [None] * (7 - len(r[:7])) for r in rows], columns=cols)
    df["ts"] = pd.to_datetime(df["ts"], utc=True).dt.tz_convert(IST)
    df = df.set_index("ts").sort_index()
    for c in cols[1:]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def parse_upstox_ts(q: dict) -> Optional[pd.Timestamp]:
    for k in ("last_trade_time", "timestamp"):
        v = q.get(k)
        if v in (None, "", "0"):
            continue
        try:
            if str(v).isdigit():
                return pd.to_datetime(int(v), unit="ms", utc=True).tz_convert(IST)
            return pd.to_datetime(v, utc=True).tz_convert(IST)
        except Exception:
            continue
    return None


# =============================================================================
# 1. UNIVERSE
# =============================================================================
def load_upstox_instruments(cfg: Config) -> pd.DataFrame:
    os.makedirs(cfg.cache_dir, exist_ok=True)
    path = os.path.join(cfg.cache_dir, f"upstox_instruments_{now_ist().date():%Y%m%d}.json.gz")
    if not os.path.exists(path):
        log.info("Downloading Upstox instrument master ...")
        r = requests.get(UPSTOX_INSTRUMENTS_URL, timeout=90)
        r.raise_for_status()
        with open(path, "wb") as fh:
            fh.write(r.content)
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        return pd.DataFrame(json.load(fh))


def universe_from_upstox(inst: pd.DataFrame, today: pd.Timestamp) -> List[dict]:
    fo = inst[inst.get("segment") == "NSE_FO"].copy()
    if "underlying_type" in fo.columns:
        fo = fo[fo["underlying_type"] == "EQUITY"]
    else:
        fo = fo[fo["underlying_key"].astype(str).str.startswith("NSE_EQ")]
    fo["expiry_dt"] = pd.to_datetime(fo["expiry"], unit="ms", utc=True).dt.tz_convert(IST).dt.normalize()
    fo = fo[fo["expiry_dt"] >= today.normalize()]
    sym_col = "underlying_symbol" if "underlying_symbol" in fo.columns else "asset_symbol"
    out = []
    for sym, g in fo.groupby(sym_col):
        sym = str(sym).strip()
        if sym in INDEX_UNDERLYINGS:
            continue
        futs = g[g["instrument_type"] == "FUT"].sort_values("expiry_dt")
        opts = g[g["instrument_type"].isin(["CE", "PE"])]
        ukey = str(g["underlying_key"].iloc[0])
        lot = futs["lot_size"].iloc[0] if len(futs) else g["lot_size"].iloc[0]
        out.append(dict(
            symbol=sym, instrument_key=ukey, isin=ukey.split("|")[-1], lot_size=int(nz(lot, 1)),
            fno_eligible=True, futures_available=len(futs) > 0, options_available=len(opts) > 0,
            fut_keys=list(futs["instrument_key"]), fut_expiries=[d.date() for d in futs["expiry_dt"]],
            opt_expiries=sorted({d.date() for d in opts["expiry_dt"]}),
            sector="Unknown", industry="Unknown", sector_key=None,
        ))
    return out


def load_sector_map(cfg: Config) -> Dict[str, str]:
    """symbol -> Nifty-500 'Industry'. A local sector_map.csv overrides."""
    local = "sector_map.csv"
    try:
        if os.path.exists(local):
            df = pd.read_csv(local)
            return {str(s).strip().upper(): str(v).strip() for s, v in zip(df["symbol"], df["sector"])}
        path = os.path.join(cfg.cache_dir, "nifty500_industry.csv")
        if not os.path.exists(path) or (time.time() - os.path.getmtime(path)) > 7 * 86400:
            r = requests.get(NIFTY500_URL, headers=BROWSER_HEADERS, timeout=60)
            r.raise_for_status()
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(r.text)
        df = pd.read_csv(path)
        df.columns = [c.strip() for c in df.columns]
        return {str(s).strip().upper(): str(i).strip() for s, i in zip(df["Symbol"], df["Industry"])}
    except Exception as e:
        log.warning("Sector map unavailable (%s) — sector RS will be skipped", e)
        return {}


def build_universe(cfg: Config) -> List[dict]:
    today = now_ist()
    try:
        uni = universe_from_upstox(load_upstox_instruments(cfg), today)
    except Exception as e:
        raise SystemExit(f"Could not load the Upstox instrument master ({e}). Check your internet connection.")
    smap = load_sector_map(cfg)
    for u in uni:
        ind = smap.get(u["symbol"].upper())
        if ind:
            u["industry"] = ind
            sec = SECTOR_INDEX.get(ind)
            if sec:
                u["sector"], u["sector_key"] = sec
            else:
                u["sector"] = ind
    uni = [u for u in uni if u["fno_eligible"] and (u["futures_available"] or u["options_available"])]
    if cfg.symbols:
        wanted = {s.upper() for s in cfg.symbols}
        uni = [u for u in uni if u["symbol"].upper() in wanted]
    uni.sort(key=lambda u: u["symbol"])
    if cfg.max_symbols:
        uni = uni[: cfg.max_symbols]
    log.info("F&O universe: %d stocks", len(uni))
    return uni


# =============================================================================
# 1b. TRADABILITY  —  F&O BAN LIST & CORPORATE EVENTS
# =============================================================================
def _nse_session() -> requests.Session:
    """NSE needs browser-like headers and the cookies set by its home page."""
    s = requests.Session()
    s.headers.update(dict(BROWSER_HEADERS, **{"Accept-Language": "en-US,en;q=0.9", "Referer": NSE_HOME + "/"}))
    try:
        s.get(NSE_HOME, timeout=20)
    except Exception:
        pass
    return s


def parse_ban_text(text: str) -> Tuple[set, Optional[date]]:
    """Parses NSE fo_secban.csv ('Securities in Ban For Trade Date 21-OCT-2026:' then '1,SYMBOL' rows)
    or a plain list with one symbol per line."""
    syms: set = set()
    trade_date = None
    m = re.search(r"(\d{1,2}-[A-Za-z]{3}-\d{4})", text)
    if m:
        try:
            trade_date = pd.to_datetime(m.group(1), format="%d-%b-%Y").date()
        except Exception:
            trade_date = None
    for line in text.splitlines():
        line = line.strip()
        low = line.lower()
        if not line or line.startswith("#") or "securities" in low or "trade date" in low:
            continue
        parts = [p.strip().strip('"').upper() for p in line.split(",")]
        cand = parts[1] if len(parts) >= 2 and parts[0].isdigit() else parts[0]
        if re.fullmatch(r"[A-Z0-9][A-Z0-9&\-]*", cand) and cand not in ("NIL", "NONE", "SYMBOL"):
            syms.add(cand)
    return syms, trade_date


def load_ban_list(cfg: Config, today: date) -> dict:
    """F&O ban list. ban_list.txt (manual) wins; otherwise NSE's daily file (cached per day)."""
    if not cfg.check_ban:
        return dict(ok=False, symbols=set(), source="disabled", note="F&O ban check disabled (--no-ban-check)")
    if os.path.exists(BAN_FILE):
        with open(BAN_FILE, encoding="utf-8") as fh:
            syms, td = parse_ban_text(fh.read())
        return dict(ok=True, symbols=syms, trade_date=td, source=BAN_FILE,
                    note=f"F&O ban list from {BAN_FILE}: {len(syms)} stock(s)")
    os.makedirs(cfg.cache_dir, exist_ok=True)
    path = os.path.join(cfg.cache_dir, f"fo_secban_{today:%Y%m%d}.csv")
    text = None
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    else:
        sess = _nse_session()
        for url in NSE_BAN_URLS:
            try:
                r = sess.get(url, timeout=30)
                if r.status_code == 200 and "ban" in r.text.lower():
                    text = r.text
                    break
            except Exception as e:
                log.debug("ban list %s failed: %s", url, e)
        if text is not None:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(text)
    if text is None:
        log.warning("F&O ban list unavailable - cannot confirm stocks are tradeable "
                    "(put today's list in %s to check manually)", BAN_FILE)
        return dict(ok=False, symbols=set(), source="none",
                    note=f"F&O ban list could NOT be downloaded - check NSE's ban list yourself (or create {BAN_FILE})")
    syms, td = parse_ban_text(text)
    note = f"F&O ban list (NSE{', trade date ' + format(td, '%d-%b') if td else ''}): " + \
           (", ".join(sorted(syms)) if syms else "no stocks in ban")
    if td and td < today:
        note += "  [list is older than today - re-check]"
    return dict(ok=True, symbols=syms, trade_date=td, source="NSE", note=note)


def _event_rows(payload: Any) -> List[dict]:
    rows = payload.get("data") if isinstance(payload, dict) else payload
    out = []
    for r in rows if isinstance(rows, list) else []:
        if not isinstance(r, dict):
            continue
        sym = r.get("symbol") or r.get("bm_symbol") or r.get("Symbol")
        dt = r.get("date") or r.get("bm_date") or r.get("meetingDate") or r.get("Date")
        purpose = r.get("purpose") or r.get("bm_purpose") or r.get("bm_desc") or r.get("Purpose") or ""
        if not sym or not dt:
            continue
        try:
            txt = str(dt).strip()
            d = pd.to_datetime(txt, dayfirst=not re.match(r"^\d{4}-", txt)).date()
        except Exception:
            continue
        out.append(dict(symbol=str(sym).strip().upper(), date=d, purpose=" ".join(str(purpose).split())))
    return out


def load_events(cfg: Config, today: date, horizon_days: int = 75) -> dict:
    """Upcoming board meetings / results / corporate events: NSE event calendar (cached per day)
    plus events.csv. Returns dict(ok, by_symbol={SYM: [(date, purpose), ...]}, note)."""
    if not cfg.check_events:
        return dict(ok=False, by_symbol={}, note="Results/event check disabled (--no-event-check)")
    rows: List[dict] = []
    sources = []
    if os.path.exists(EVENTS_FILE):
        try:
            df = pd.read_csv(EVENTS_FILE)
            df.columns = [c.strip().lower() for c in df.columns]
            rows += _event_rows([dict(symbol=r.get("symbol"), date=r.get("date"), purpose=r.get("purpose", ""))
                                 for r in df.to_dict("records")])
            sources.append(EVENTS_FILE)
        except Exception as e:
            log.warning("%s unreadable (%s)", EVENTS_FILE, e)
    os.makedirs(cfg.cache_dir, exist_ok=True)
    path = os.path.join(cfg.cache_dir, f"nse_events_{today:%Y%m%d}.json")
    raw = None
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as fh:
                raw = json.load(fh)
        except Exception:
            raw = None
    if raw is None:
        sess = _nse_session()
        got = []
        for tmpl in NSE_EVENT_URLS:
            url = tmpl.format(frm=f"{today:%d-%m-%Y}", to=f"{today + timedelta(days=horizon_days):%d-%m-%Y}")
            try:
                r = sess.get(url, timeout=30, headers={"Accept": "application/json"})
                if r.status_code == 200:
                    p = r.json()
                    if _event_rows(p):
                        got.append(p)
            except Exception as e:
                log.debug("event calendar %s failed: %s", url, e)
        if got:
            raw = got
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(raw, fh)
    if raw is not None:
        for p in raw:
            rows += _event_rows(p)
        sources.append("NSE")
    if not sources:
        log.warning("Event calendar unavailable - results dates are NOT checked (create %s to check manually)",
                    EVENTS_FILE)
        return dict(ok=False, by_symbol={},
                    note=f"Results/event calendar could NOT be downloaded - check results dates yourself (or create {EVENTS_FILE})")
    by: Dict[str, List[Tuple[date, str]]] = {}
    for r in rows:
        if r["date"] >= today:
            by.setdefault(r["symbol"], [])
            if (r["date"], r["purpose"]) not in by[r["symbol"]]:
                by[r["symbol"]].append((r["date"], r["purpose"]))
    for v in by.values():
        v.sort()
    n = sum(len(v) for v in by.values())
    return dict(ok=True, by_symbol=by, note=f"Event calendar ({' + '.join(sources)}): {n} upcoming event(s) checked")


def planned_exit_date(plan: dict, today: date) -> date:
    """Latest date the trade is planned to be open: time exit (1.5 x hold) + 1 session if the entry is pending."""
    return shift_sessions(today, math.ceil(plan["hold_days"] * 1.5) + (1 if plan["pending"] else 0))


def safe_expiries(u: dict, plan: dict, today: date, cfg: "Config") -> Tuple[date, List[Tuple[date, date]]]:
    """Option expiries that leave --settle-buffer sessions after the planned exit (stock options are
    PHYSICALLY settled) and have at least --min-dte days. Returns (planned exit date, [(expiry, last safe day)]).
    v5.8: shared by the pre-shortlist check and the derivatives stage, so both use the same rule."""
    exit_by = planned_exit_date(plan, today)
    out: List[Tuple[date, date]] = []
    for e in [e for e in u.get("opt_expiries", []) if e >= today][: cfg.max_expiry_scan]:
        last_safe = shift_sessions(e, -cfg.settle_buffer_days)
        if exit_by <= last_safe and (e - today).days >= cfg.min_dte:
            out.append((e, last_safe))
    return exit_by, out


def tradability_block(sym: str, plan: dict, ban: dict, events: dict, today: date,
                      u: Optional[dict] = None, cfg: Optional["Config"] = None) -> Optional[str]:
    """Plain-English reason why the stock cannot / should not be traded now, else None."""
    if ban.get("ok") and sym.upper() in ban["symbols"]:
        return "In the F&O ban period - no fresh positions allowed"
    if u is not None and cfg is not None:                   # v5.8: checked BEFORE the shortlist is filled
        if not u.get("options_available") or not u.get("opt_expiries"):
            return "No stock options listed for this stock"
        exit_by, safe = safe_expiries(u, plan, today, cfg)
        if not safe:
            listed = ", ".join(f"{e:%d-%b}" for e in sorted(u["opt_expiries"]) if e >= today) or "none"
            return (f"No safe option expiry (listed: {listed}) - the trade (exit by {exit_by:%d-%b}) must be "
                    f"closed {cfg.settle_buffer_days} sessions before expiry; next-month contract missing "
                    f"(stock may be leaving F&O)")
    if events.get("ok"):
        until = planned_exit_date(plan, today)
        for d, purpose in events["by_symbol"].get(sym.upper(), []):
            if today <= d <= until:
                what = (purpose[:60] + "...") if len(purpose) > 60 else (purpose or "Board meeting / corporate event")
                return f"{what} on {d:%d-%b} - inside the holding window (IV crush / gap risk)"
    return None


# =============================================================================
# 2. HISTORICAL DATA  (one symbol at a time, incremental cache)
# =============================================================================
CACHE_KEEP_DAYS = 6 * 365      # bars older than this are dropped from the on-disk cache


class OhlcvProvider:
    """Upstox-only candle downloader with an incremental on-disk cache (thread-safe)."""

    def __init__(self, cfg: Config, ux: UpstoxClient):
        self.cfg, self.ux = cfg, ux
        self.dir = os.path.join(cfg.cache_dir, "ohlcv")
        os.makedirs(self.dir, exist_ok=True)
        self._name_locks: Dict[str, threading.Lock] = {}
        self._name_guard = threading.Lock()
        self.intraday_failures: List[str] = []          # v5.8: instruments whose TODAY candles failed

    def _lock_for(self, name: str) -> threading.Lock:
        """Per-instrument lock so two threads never write the same cache file."""
        with self._name_guard:
            return self._name_locks.setdefault(name, threading.Lock())

    def _path(self, name: str) -> str:
        safe = "".join(ch if ch.isalnum() else "_" for ch in name)
        return os.path.join(self.dir, f"{safe}__upstox.csv.gz")

    @staticmethod
    def _read(path: str) -> Optional[pd.DataFrame]:
        if not os.path.exists(path):
            return None
        try:
            df = pd.read_csv(path, index_col=0)
            df.index = pd.to_datetime(df.index, utc=True).tz_convert(IST)
            return df
        except Exception:
            return None

    def _fetch(self, key: str, frm: date, to: date, tf: Timeframe) -> pd.DataFrame:
        rows = self.ux.candles(key, tf.upstox_unit, tf.upstox_interval, frm, to, chunk_days=tf.upstox_chunk_days)
        try:
            rows += self.ux.intraday(key, tf.upstox_unit, tf.upstox_interval)   # today's candles
        except UpstoxAuthError:
            raise
        except Exception as e:
            log.debug("intraday fetch failed for %s: %s", key, e)
            with self._name_guard:                        # v5.8: counted and reported, no longer silent
                self.intraday_failures.append(key)
        return candles_to_df(rows)

    def bars(self, name: str, ukey: Optional[str], tf: Timeframe, days: int) -> Tuple[pd.DataFrame, str]:
        """Download `days` calendar days of `tf` candles from Upstox (incrementally, via the cache)."""
        if not ukey:
            raise RuntimeError("no Upstox instrument key")
        with self._lock_for(f"{name}|{tf.key}"):
            return self._bars(name, ukey, tf, days)

    def _bars(self, name: str, ukey: str, tf: Timeframe, days: int) -> Tuple[pd.DataFrame, str]:
        today = now_ist().date()
        start = today - timedelta(days=days)
        path = self._path(f"{name}_{tf.key}")
        cached = None if self.cfg.no_cache else self._read(path)
        frm = start
        if cached is not None and len(cached) and cached.index.min().date() <= start + timedelta(days=7):
            frm = max(start, cached.index.max().date() - timedelta(days=5))
        else:
            cached = None
        new = self._fetch(ukey, frm, today, tf)          # UpstoxAuthError propagates to the caller
        if (new is None or new.empty) and cached is None:
            raise RuntimeError("Upstox returned no candles")
        parts = [p for p in (cached, new) if p is not None and not p.empty]
        df = pd.concat(parts)[["open", "high", "low", "close", "volume"]]
        df = df[~df.index.duplicated(keep="last")].sort_index()
        # v5.5: keep older cached bars on disk (capped at CACHE_KEEP_DAYS) - only the RETURNED frame is
        # trimmed to this run's window. Before, every live scan cut the file down to its own window,
        # which threw away the multi-year history a backtest had downloaded.
        keep = df[df.index >= pd.Timestamp(today - timedelta(days=CACHE_KEEP_DAYS), tz=IST)]
        try:
            keep.to_csv(path, compression="gzip")
        except Exception:
            pass
        return df[df.index >= pd.Timestamp(start, tz=IST)], "upstox"


def validate_ohlcv(df: pd.DataFrame, cfg: Config, now: pd.Timestamp, tf: Timeframe, min_bars: int,
                   lookback_days: int, is_index=False) -> Tuple[pd.DataFrame, dict]:
    flags, hard = [], []
    if df is None or df.empty:
        return df, dict(ok=False, hard=["no data"], flags=[], bars=0)
    df = df.copy().sort_index()
    for c in ("open", "high", "low", "close", "volume"):
        df[c] = pd.to_numeric(df[c], errors="coerce")

    def drop(mask, msg):
        nonlocal df
        mask = np.asarray(mask, dtype=bool)
        if mask.any():
            flags.append(f"{int(mask.sum())} {msg} removed")
            df = df[~mask]

    drop(df.index.duplicated(keep="last"), "duplicate candles")
    drop(df[["open", "high", "low", "close"]].isna().any(axis=1), "NaN-price bars")
    df["volume"] = df["volume"].fillna(0)
    drop((df[["open", "high", "low", "close"]] <= 0).any(axis=1), "zero/negative-price bars")
    eps = 1e-6
    oc_max = df[["open", "close"]].max(axis=1)
    oc_min = df[["open", "close"]].min(axis=1)
    drop((df["high"] + eps < oc_max) | (df["low"] - eps > oc_min) | (df["high"] < df["low"]), "impossible-OHLC bars")
    drop(df.index > now + pd.Timedelta(minutes=5), "future-timestamp bars")
    if tf.intraday:
        mins = df.index.hour * 60 + df.index.minute
        drop((df.index.day_of_week >= 5) | (mins < 9 * 60) | (mins > 15 * 60 + 30), "abnormal-timestamp bars")
    else:
        df.index = df.index.normalize()
        drop(df.index.duplicated(keep="last"), "duplicate daily candles")
        drop(df.index.day_of_week >= 5, "weekend daily bars")
    if df.empty:
        return df, dict(ok=False, hard=["no valid bars"], flags=flags, bars=0)

    # never use an unfinished candle (with merged stubs the last bar of the day ends at 15:30)
    while len(df) and bar_end(df.index[-1], tf) > now:
        flags.append(f"unfinished {tf.label} candle {df.index[-1]:%Y-%m-%d %H:%M} excluded")
        df = df.iloc[:-1]
    if df.empty:
        return df, dict(ok=False, hard=["no confirmed bars"], flags=flags, bars=0)
    df = merge_stub_bars(df, tf)

    jumps = df["close"].pct_change().abs()
    if (jumps > cfg.max_bar_jump).any():
        ts = jumps.idxmax()
        hard.append(f"{jumps.max():.0%} single-bar move at {ts:%Y-%m-%d} (unadjusted corporate action / bad print)")

    days = pd.Series(df.index.normalize().unique())
    gaps = days.diff().dt.days
    big = gaps[gaps > cfg.max_gap_days]
    if len(big):
        msg = f"{len(big)} gap(s) > {cfg.max_gap_days}d (max {int(gaps.max())}d)"
        (hard if gaps.max() > 3 * cfg.max_gap_days else flags).append(msg)
    first_day = days.iloc[0].date()
    if (first_day - (now.date() - timedelta(days=lookback_days))).days > 20:
        flags.append(f"history starts {first_day} (shorter than requested)")
    if len(df) < min_bars:
        hard.append(f"only {len(df)} {tf.label} bars (< {min_bars} needed)")
    lag = int(np.busday_count(np.datetime64(df.index[-1].date()), np.datetime64(now.date())))
    if lag > cfg.stale_trading_days:
        hard.append(f"stale: last candle {df.index[-1]:%Y-%m-%d}")
    tail = df.tail(10)
    if tail["close"].nunique() == 1 and tail["volume"].sum() == 0 and not is_index:
        hard.append("frozen prices with zero volume")
    if not is_index:
        zv = (df["volume"].tail(140) == 0).mean()
        if zv > 0.2:
            flags.append(f"{zv:.0%} zero-volume bars in last 140")
    return df, dict(ok=not hard, hard=hard, flags=flags, bars=len(df),
                    first=str(df.index[0]), last=str(df.index[-1]))


# =============================================================================
# 3. RESAMPLING & INDICATORS
# =============================================================================
AGG = {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}


def resample_ohlcv(df: pd.DataFrame, how: str) -> pd.DataFrame:
    if how == "D":
        return df.groupby(df.index.normalize()).agg(AGG)
    if how == "W":
        return resample_ohlcv(df, "D").resample("W-FRI").agg(AGG).dropna()
    if how == "M":
        return resample_ohlcv(df, "D").resample("MS").agg(AGG).dropna()
    raise ValueError(how)


def merge_stub_bars(df: pd.DataFrame, tf: Timeframe) -> pd.DataFrame:
    """Folds the short 15:15-15:30 candle into the previous bar (30min / 1hour), so every bar of
    the session covers a comparable amount of time (otherwise ATR and ranges are understated)."""
    if not tf.merges_stub or df.empty:
        return df
    mins = np.asarray(df.index.hour * 60 + df.index.minute)
    stub = mins >= 555 + (SESSION_MINUTES // tf.minutes) * tf.minutes
    if not stub.any():
        return df
    key = df.index.where(~stub, df.index - pd.Timedelta(minutes=tf.minutes))
    out = df[list(AGG)].groupby(key).agg(AGG)
    out.index.name = df.index.name
    return out


def resample_session(df: pd.DataFrame, minutes: int) -> pd.DataFrame:
    """Session-anchored intraday blocks starting 09:15 (e.g. 240 -> 09:15-13:15, 13:15-15:30)."""
    mins = np.asarray(df.index.hour * 60 + df.index.minute) - 555
    slot = np.clip(mins // minutes, 0, None)
    key = df.index.normalize() + pd.to_timedelta(555 + slot * minutes, unit="m")
    return df.groupby(key).agg(AGG)


def build_daily(primary: pd.DataFrame, daily_ctx: Optional[pd.DataFrame], tf: Timeframe) -> pd.DataFrame:
    """Daily series = downloaded daily history + today's partial bar built only from CONFIRMED primary bars."""
    if not tf.intraday:
        return primary
    last_day = primary.index[-1].normalize()
    today = resample_ohlcv(primary[primary.index.normalize() == last_day], "D")
    if daily_ctx is None or daily_ctx.empty:
        return resample_ohlcv(primary, "D")
    hist = daily_ctx.copy()
    hist.index = hist.index.normalize()
    hist = hist[hist.index < last_day][list(AGG)]
    return pd.concat([hist, today]).sort_index()


def build_frames(primary: pd.DataFrame, daily_ctx: Optional[pd.DataFrame], tf: Timeframe) -> dict:
    """Primary chart + intermediate + two higher timeframes, all with indicators."""
    d = build_daily(primary, daily_ctx, tf)
    w = resample_ohlcv(d, "W")
    p = add_indicators(primary)
    if tf.intraday:
        srv = slot_rvol(primary)
        p["rvol"] = srv.where(srv.notna(), p["rvol"])      # fall back to plain RVOL while history is short
    di, wi = add_indicators(d), add_indicators(w)          # each frame computed once and reused
    if tf.intraday:
        mid, htf1, htf2, names = add_indicators(resample_session(primary, tf.mid_minutes)), di, wi, (tf.label, "Daily", "Weekly")
    else:
        mid, htf1, htf2, names = wi, wi, add_indicators(resample_ohlcv(d, "M")), ("Daily", "Weekly", "Monthly")
    return dict(p=p, d=di, w=wi, mid=mid, htf1=htf1, htf2=htf2, names=names)


def ema(s, n):
    return s.ewm(span=n, adjust=False, min_periods=n).mean()


def rma(s, n):
    return s.ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean()


def rsi(c, n=14):
    d = c.diff()
    up, dn = rma(d.clip(lower=0), n), rma(-d.clip(upper=0), n)
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))


def true_range(df):
    pc = df["close"].shift(1)
    return pd.concat([df["high"] - df["low"], (df["high"] - pc).abs(), (df["low"] - pc).abs()], axis=1).max(axis=1)


# =============================================================================
# 3b. VOLATILITY ESTIMATORS + GARCH FORECAST  (v5.6)
# =============================================================================
# Every estimator returns a DAILY sigma as a decimal (0.009 = 0.9% per session), measured on DAILY bars
# (`dd` in compute_features: the daily frame without today's unfinished session).
#
#   close           : std of close-to-close log returns (the old "HV")
#   parkinson       : high-low range only. ~5x more efficient than close-close, but ignores overnight gaps
#   garman_klass    : high-low + open-close. ~7x more efficient, also ignores overnight gaps
#   rogers_satchell : like GK but unbiased when the market trends (drift)
#   yang_zhang      : overnight gap + open-close + Rogers-Satchell. Handles gaps AND drift -> best single
#                     range estimator for NSE/BSE/MCX daily bars, which gap at the open
#   atr             : ATR(14) / price / 1.596 (for a random walk E[high-low] = 2*sqrt(2/pi)*sigma)
#   garch           : GARCH(1,1) fitted by maximum likelihood (variance targeting, no extra packages);
#                     forecasts the AVERAGE daily sigma over the next H sessions (mean-reverting term
#                     structure), so a volatility spike is expected to fade over a 10-day hold
#   blend (default) : 40% GARCH + 30% Yang-Zhang + 15% ATR-implied + 15% close-close
VOL_MODELS = ("blend", "garch", "yang_zhang", "garman_klass", "parkinson", "rogers_satchell", "close", "atr", "legacy")
VOL_BLEND = {"garch": 0.40, "yang_zhang": 0.30, "atr": 0.15, "close": 0.15}
VOL_LABELS = (("garch", "GARCH"), ("yang_zhang", "Yang-Zhang"), ("garman_klass", "Garman-Klass"),
              ("parkinson", "Parkinson"), ("rogers_satchell", "Rogers-Satchell"), ("close", "Close-close"),
              ("atr", "ATR-implied"))
ATR_TO_SIGMA = 1.0 / 1.596
VOL_ANN = math.sqrt(252)
GARCH_MIN_OBS = 120
_GARCH_CACHE: Dict[tuple, Optional[dict]] = {}


def range_vol_estimators(d: Optional[pd.DataFrame], n: int = 20) -> Dict[str, float]:
    """Daily sigma from the last n DAILY bars with five estimators."""
    if d is None or len(d) < 7:
        return {}
    x = d[["open", "high", "low", "close"]].astype(float).tail(n + 1)
    x = x[(x > 0).all(axis=1)]
    if len(x) < 7:
        return {}
    lo_, hi_, lc_, lop = (np.log(x[k].values) for k in ("low", "high", "close", "open"))
    pc = lc_[:-1]
    o, h, l, c = lop[1:], hi_[1:], lo_[1:], lc_[1:]
    m = len(c)
    hl, co, gap, cc = h - l, c - o, o - pc, c - pc
    rs = float(np.mean((h - c) * (h - o) + (l - c) * (l - o)))
    gk = float(np.mean(0.5 * hl ** 2 - (2 * math.log(2) - 1) * co ** 2))
    k = 0.34 / (1.34 + (m + 1) / (m - 1))
    yz = float(np.var(gap, ddof=1) + k * np.var(co, ddof=1) + (1 - k) * max(rs, 0.0))
    out = {
        "close": float(np.std(cc, ddof=1)),
        "parkinson": math.sqrt(float(np.mean(hl ** 2)) / (4 * math.log(2))),
        "garman_klass": math.sqrt(max(gk, 0.0)),
        "rogers_satchell": math.sqrt(max(rs, 0.0)),
        "yang_zhang": math.sqrt(max(yz, 0.0)),
    }
    return {k_: v for k_, v in out.items() if isnum(v) and v > 0}


def _garch_grid_ll(r: np.ndarray, A: np.ndarray, B: np.ndarray, var0: float) -> Tuple[np.ndarray, np.ndarray]:
    """Gaussian log-likelihood of GARCH(1,1) for many (alpha, beta) pairs at once (vectorised)."""
    omega = var0 * (1.0 - A - B)
    s2 = np.full(A.shape, var0)
    ll = np.zeros(A.shape)
    for x in r:
        ll -= 0.5 * (np.log(s2) + x * x / s2)
        s2 = omega + A * (x * x) + B * s2
    return ll, s2                                    # s2 = forecast variance for the NEXT session


def fit_garch11(returns) -> Optional[dict]:
    """GARCH(1,1) by grid-search maximum likelihood with variance targeting (omega = var*(1-a-b)).
    Needs >= GARCH_MIN_OBS daily returns. Results are cached (the backtest refits once per new day)."""
    r = np.asarray(returns, dtype=float)
    r = r[np.isfinite(r)]
    if len(r) < GARCH_MIN_OBS:
        return None
    key = (len(r), round(float(r[0]), 12), round(float(r[-1]), 12), round(float(r.sum()), 12))
    if key in _GARCH_CACHE:
        return _GARCH_CACHE[key]
    r = r - r.mean()
    var0 = float(r.var())
    if var0 <= 0:
        return None
    a = np.linspace(0.005, 0.30, 40)
    b = np.linspace(0.50, 0.99, 50)
    A, B = np.meshgrid(a, b)
    keep = (A + B) < 0.995
    A, B = A[keep], B[keep]
    ll, _ = _garch_grid_ll(r, A, B, var0)
    i = int(np.nanargmax(ll))
    da, db = a[1] - a[0], b[1] - b[0]                # refine around the best grid point
    A2, B2 = np.meshgrid(np.clip(np.linspace(A[i] - da, A[i] + da, 11), 1e-4, 0.6),
                         np.clip(np.linspace(B[i] - db, B[i] + db, 11), 0.0, 0.999))
    keep = (A2 + B2) < 0.998
    A2, B2 = A2[keep], B2[keep]
    ll2, s2 = _garch_grid_ll(r, A2, B2, var0)
    j = int(np.nanargmax(ll2))
    ll_const = -0.5 * len(r) * (math.log(var0) + 1.0)
    out = dict(alpha=float(A2[j]), beta=float(B2[j]), persistence=float(A2[j] + B2[j]),
               omega=float(var0 * (1 - A2[j] - B2[j])), long_run_var=var0, next_var=float(s2[j]),
               ll_gain=float(ll2[j] - ll_const), n=int(len(r)))
    if len(_GARCH_CACHE) > 20000:
        _GARCH_CACHE.clear()
    _GARCH_CACHE[key] = out
    return out


def garch_horizon_sigma(g: dict, H: int) -> float:
    """Average daily sigma over the next H sessions: var(t+k) = VL + p^(k-1) * (var(t+1) - VL)."""
    p = min(g["persistence"], 0.9999)
    VL, s1 = g["long_run_var"], g["next_var"]
    total = H * VL + (s1 - VL) * (1 - p ** H) / (1 - p)
    return math.sqrt(max(total, 1e-12) / H)


def ewma_sigma(returns, lam: float = 0.94) -> float:
    r = np.asarray(returns, dtype=float)
    r = r[np.isfinite(r)]
    if len(r) < 10:
        return np.nan
    v = float(np.var(r[:10]))
    for x in r:
        v = lam * v + (1 - lam) * x * x
    return math.sqrt(v)


def volatility_forecast(d: Optional[pd.DataFrame], price: float, atr_d: float, H: int, cfg: "Config") -> dict:
    """Forecast of the daily sigma over the next H sessions + the expected move in price points."""
    H = max(1, int(H or 1))
    est = range_vol_estimators(d, cfg.vol_window)
    lr = np.log(d["close"].astype(float)).diff().dropna().values[-500:] if d is not None and len(d) > 2 else np.array([])
    g = fit_garch11(lr)
    kind = "GARCH(1,1)"
    if g:
        est["garch"] = garch_horizon_sigma(g, H)
    elif len(lr) >= 30:
        kind = "EWMA (short history)"
        est["garch"] = ewma_sigma(lr)
    if isnum(atr_d) and atr_d > 0 and price > 0:
        est["atr"] = atr_d / price * ATR_TO_SIGMA
    est = {k: v for k, v in est.items() if isnum(v) and v > 0}
    used = cfg.vol_model
    if used in ("blend", "legacy") or used not in est:
        w = {k: wt for k, wt in VOL_BLEND.items() if k in est}
        sigma = sum(est[k] * wt for k, wt in w.items()) / sum(w.values()) if w else np.nan
        used = "blend" if used in ("blend", "legacy") else f"blend ({used} unavailable)"
    else:
        sigma = est[used]
    if g:
        regime = math.sqrt(g["next_var"] / g["long_run_var"])
    elif "close" in est and len(lr) >= 60:
        regime = est["close"] / float(np.std(lr, ddof=1))
    else:
        regime = np.nan
    return dict(model=used, garch_kind=kind if "garch" in est else None, sigma_d=sigma,
                ann_fc=sigma * VOL_ANN * 100 if isnum(sigma) else np.nan,
                em=price * sigma * math.sqrt(H) if isnum(sigma) else np.nan, horizon=H,
                estimators={k: v * VOL_ANN * 100 for k, v in est.items()},     # annualised %
                garch=g, regime_ratio=regime)


def reach_prob(spot: float, level: float, sigma_d: float, days: float) -> float:
    """Chance price TOUCHES `level` at least once within `days` sessions (driftless random walk,
    reflection principle). Not a forecast of direction - a check that the target is reachable."""
    if not (isnum(spot) and isnum(level) and isnum(sigma_d)) or sigma_d <= 0 or days <= 0 or spot <= 0 or level <= 0:
        return np.nan
    z = abs(math.log(level / spot)) / (sigma_d * math.sqrt(days))
    return float(min(1.0, 2 * (1 - 0.5 * (1 + math.erf(z / math.sqrt(2))))))


def _vol_parts(f: dict) -> str:
    e = (f.get("vol") or {}).get("estimators") or {}
    return " | ".join(f"{lbl} {e[k]:.1f}%" for k, lbl in VOL_LABELS if k in e)


def vol_report_md(f: dict, p: dict) -> str:
    v = f.get("vol") or {}
    if not isnum(v.get("ann_fc")):
        return ""
    pp = lambda x: "—" if not isnum(x) else f"{100 * x:.0f}%"  # noqa: E731
    reg = v.get("regime_ratio")
    reg_txt = "" if not isnum(reg) else (" (volatility ABOVE its normal level)" if reg > 1.15 else
                                          " (volatility BELOW its normal level)" if reg < 0.87 else " (normal)")
    return (f"**Volatility forecast ({v['model']}):** {v['ann_fc']:.1f}% annualised{reg_txt}; expected move "
            f"±{fmt(p.get('expected_move'))} over {v['horizon']} sessions  \n"
            f"**Annualised estimators:** {_vol_parts(f)}  \n"
            f"**Chance of touching within the holding period:** T1 {pp(p.get('p_t1'))}, T2 {pp(p.get('p_t2'))}, "
            f"stop {pp(p.get('p_stop'))}\n")


def vol_report_text(f: dict, p: dict) -> str:
    v = f.get("vol") or {}
    if not isnum(v.get("ann_fc")):
        return ""
    pp = lambda x: "-" if not isnum(x) else f"{100 * x:.0f}%"  # noqa: E731
    return (f"    Volatility ({v['model']}): {v['ann_fc']:.1f}%/yr, expected move +/-{fmt(p.get('expected_move'))} "
            f"in {v['horizon']} sessions | touch chance T1 {pp(p.get('p_t1'))}, T2 {pp(p.get('p_t2'))}, "
            f"stop {pp(p.get('p_stop'))}\n    Estimators: {_vol_parts(f)}")


def vol_info(f: dict, side: str) -> dict:
    """Volatility facts stored with every backtest signal so the diagnostics can test them
    (prefix info_: reported next to the score components but NOT part of the score)."""
    p = f["plans"][side]
    v = f.get("vol") or {}
    return dict(info_vol_regime=v.get("regime_ratio", np.nan), info_vol_annual=v.get("ann_fc", np.nan),
                info_p_t2=p.get("p_t2", np.nan))


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """All indicators, built column-by-column in a dict and joined once (much faster than
    inserting ~30 columns into a DataFrame one at a time - matters for the backtest)."""
    c, h, l, v = df["close"], df["high"], df["low"], df["volume"]
    o: Dict[str, pd.Series] = {}
    for n in (10, 20, 50, 100, 200):
        o[f"ema{n}"] = ema(c, n)
    o["sma20"], o["sma50"] = c.rolling(20).mean(), c.rolling(50).mean()
    o["rsi"] = rsi(c, 14)
    macd = ema(c, 12) - ema(c, 26)
    o["macd"] = macd
    o["macd_sig"] = macd.ewm(span=9, adjust=False, min_periods=9).mean()
    o["macd_hist"] = macd - o["macd_sig"]
    tr = true_range(df)
    atr_ = rma(tr, 14)
    o["atr"], o["atr_pct"] = atr_, atr_ / c * 100
    up, dn = h.diff(), -l.diff()
    pdm = pd.Series(np.where((up > dn) & (up > 0), up, 0.0), index=df.index)
    mdm = pd.Series(np.where((dn > up) & (dn > 0), dn, 0.0), index=df.index)
    pdi, mdi = 100 * rma(pdm, 14) / atr_, 100 * rma(mdm, 14) / atr_
    o["pdi"], o["mdi"] = pdi, mdi
    o["adx"] = rma(100 * (pdi - mdi).abs() / (pdi + mdi).replace(0, np.nan), 14)
    mid, sd = c.rolling(20).mean(), c.rolling(20).std(ddof=0)
    o["bb_mid"], o["bb_up"], o["bb_lo"] = mid, mid + 2 * sd, mid - 2 * sd
    o["bbw"] = (4 * sd) / mid * 100
    vma20 = v.rolling(20).mean()
    o["vol_ma20"], o["vol_ma50"] = vma20, v.rolling(50).mean()
    o["rvol"] = v / vma20.shift(1).replace(0, np.nan)
    obv = (np.sign(c.diff()).fillna(0) * v).cumsum()
    o["obv"], o["obv_ema"] = obv, ema(obv, 20)
    rng = (h - l).replace(0, np.nan)
    mfm = ((c - l) - (h - c)) / rng
    o["cmf"] = (mfm.fillna(0) * v).rolling(20).sum() / v.rolling(20).sum().replace(0, np.nan)
    n = 14
    o["chop"] = 100 * np.log10(tr.rolling(n).sum() / (h.rolling(n).max() - l.rolling(n).min()).replace(0, np.nan)) / np.log10(n)
    o["logret"] = np.log(c).diff()
    return pd.concat([df, pd.DataFrame(o, index=df.index)], axis=1)


def slot_rvol(df: pd.DataFrame, sessions: int = 20) -> pd.Series:
    """Time-of-day relative volume for intraday bars: volume vs the SAME time slot's average over
    the previous `sessions` days. Plain RVOL is misleading intraday because the 09:15 bar always
    carries 2-3x normal volume and the midday bars much less."""
    tod = df.index.hour * 60 + df.index.minute
    prev_avg = df["volume"].groupby(tod).transform(
        lambda x: x.shift(1).rolling(sessions, min_periods=5).mean())
    return df["volume"] / prev_avg.replace(0, np.nan)


# =============================================================================
# 4. STRUCTURE
# =============================================================================
def find_swings(h: pd.DataFrame, k: int) -> Tuple[List[Tuple[int, float]], List[Tuple[int, float]]]:
    """Fractal swings. A swing at bar i is only *known* at bar i+k (the last k bars can't be swings)."""
    win = 2 * k + 1
    rh = h["high"].rolling(win, center=True).max()
    rl = h["low"].rolling(win, center=True).min()
    hi_idx = np.where((h["high"] == rh) & rh.notna())[0]
    lo_idx = np.where((h["low"] == rl) & rl.notna())[0]

    def dedupe(idx, vals):
        out = []
        for i in idx:
            if out and i - out[-1][0] <= k:
                continue
            out.append((int(i), float(vals[i])))
        return out

    return dedupe(hi_idx, h["high"].values), dedupe(lo_idx, h["low"].values)


def key_levels(h, d, w, tf: Timeframe) -> dict:
    prev_day = d.iloc[-2] if len(d) >= 2 else d.iloc[-1]
    prev_wk = w.iloc[-2] if len(w) >= 2 else w.iloc[-1]
    return dict(
        pdh=float(prev_day["high"]), pdl=float(prev_day["low"]),
        pwh=float(prev_wk["high"]), pwl=float(prev_wk["low"]),
        h20=float(h["high"].iloc[-21:-1].max()), l20=float(h["low"].iloc[-21:-1].min()),
        h50=float(h["high"].iloc[-51:-1].max()), l50=float(h["low"].iloc[-51:-1].min()),
        hi3m=float(d["high"].iloc[-64:-1].max()) if len(d) > 5 else np.nan,
        lo3m=float(d["low"].iloc[-64:-1].min()) if len(d) > 5 else np.nan,
        hi52=_hi52(h, d, tf, "high"), lo52=_hi52(h, d, tf, "low"), hist_days=len(d),
    )


def _hi52(h, d, tf: Timeframe, col: str) -> float:
    """52-week extreme EXCLUDING the current bar (daily history + earlier bars of today's session)."""
    vals = [d[col].iloc[-251:-1]]
    if tf.intraday:
        last_day = h.index[-1].normalize()
        vals.append(h[col][h.index.normalize() == last_day].iloc[:-1])
    ser = pd.concat(vals)
    if ser.empty:
        return np.nan
    return float(ser.max() if col == "high" else ser.min())


def sr_levels(swh, swl, price, tol) -> dict:
    pts = sorted([p for _, p in swh[-40:]] + [p for _, p in swl[-40:]])
    clusters: List[List[float]] = []
    for p in pts:
        if clusters and p - clusters[-1][-1] <= tol:
            clusters[-1].append(p)
        else:
            clusters.append([p])
    lv = [(float(np.mean(c)), len(c)) for c in clusters]
    return dict(support=sorted([x for x in lv if x[0] < price], key=lambda x: -x[0])[:5],
                resistance=sorted([x for x in lv if x[0] > price], key=lambda x: x[0])[:5])


def price_structure(h, swh, swl, atr_h) -> dict:
    s = dict(hh=False, hl=False, lh=False, ll=False, label="Mixed", false_breakout=False,
             failed_breakdown=False, retest_long=False, retest_short=False, bull_div=False, bear_div=False)
    if len(swh) >= 2:
        s["hh"], s["lh"] = swh[-1][1] > swh[-2][1], swh[-1][1] < swh[-2][1]
    if len(swl) >= 2:
        s["hl"], s["ll"] = swl[-1][1] > swl[-2][1], swl[-1][1] < swl[-2][1]
    if s["hh"] and s["hl"]:
        s["label"] = "HH-HL (uptrend)"
    elif s["lh"] and s["ll"]:
        s["label"] = "LH-LL (downtrend)"
    elif s["lh"] and s["hl"]:
        s["label"] = "Contracting range"
    c = h["close"].values
    if len(h) > 30:
        ref_hi = h["high"].iloc[-26:-5].max()
        ref_lo = h["low"].iloc[-26:-5].min()
        s["false_breakout"] = bool((h["high"].iloc[-5:] > ref_hi).any() and c[-1] < ref_hi - 0.1 * atr_h)
        s["failed_breakdown"] = bool((h["low"].iloc[-5:] < ref_lo).any() and c[-1] > ref_lo + 0.1 * atr_h)
        s["retest_long"] = bool((h["close"].iloc[-15:-3] > ref_hi).any() and abs(c[-1] - ref_hi) <= 0.5 * atr_h)
        s["retest_short"] = bool((h["close"].iloc[-15:-3] < ref_lo).any() and abs(c[-1] - ref_lo) <= 0.5 * atr_h)
    n = len(h)
    r = h["rsi"].values
    if len(swh) >= 2:
        (i1, p1), (i2, p2) = swh[-2], swh[-1]
        s["bear_div"] = bool(n - 1 - i2 <= 30 and p2 > p1 and isnum(r[i1]) and isnum(r[i2]) and r[i2] < r[i1] - 2)
    if len(swl) >= 2:
        (i1, p1), (i2, p2) = swl[-2], swl[-1]
        s["bull_div"] = bool(n - 1 - i2 <= 30 and p2 < p1 and isnum(r[i1]) and isnum(r[i2]) and r[i2] > r[i1] + 2)
    return s


def compression_state(h, lookback=12) -> dict:
    out = dict(in_compression=False, pctile=np.nan, breakout=None, hi=np.nan, lo=np.nan, expanding=False)
    bbw = h["bbw"].dropna()
    if len(bbw) < 150:
        return out
    recent_min = bbw.iloc[-lookback:].min()
    out["pctile"] = float((bbw.iloc[:-lookback] < recent_min).mean())
    out["in_compression"] = out["pctile"] <= 0.10
    out["hi"] = float(h["high"].iloc[-lookback:-1].max())
    out["lo"] = float(h["low"].iloc[-lookback:-1].min())
    c = h["close"].iloc[-1]
    if out["in_compression"]:
        out["breakout"] = "LONG" if c > out["hi"] else "SHORT" if c < out["lo"] else None
    out["expanding"] = bool(bbw.iloc[-1] > bbw.iloc[-4:-1].mean() * 1.1)
    return out


# =============================================================================
# 5. PATTERN ENGINE  (objective, measurable patterns only)
# =============================================================================
def _status(h, direction, breakout, invalidation, atr_h, lookback=8) -> str:
    c = h["close"].values
    last = c[-1]
    s = 1 if direction == "LONG" else -1
    if s * (last - invalidation) < 0:
        return "FAILED"
    beyond = s * (c[-lookback:] - breakout) > 0
    if beyond[-1]:
        # v6.0: an old breakout is EXTENDED (not chased at market); only a fresh one is TRIGGERED
        run = 0
        for b in beyond[::-1]:
            if not b:
                break
            run += 1
        return "TRIGGERED" if run <= FRESH_TRIGGER_BARS else "EXTENDED"
    if beyond[:-1].any():
        # v5.5: closed back inside the level by > 0.1 ATR = failed breakout (was 0.3 ATR, which let the
        # same failed level come back as READY and be signalled again)
        return "FAILED" if s * (breakout - last) > 0.1 * atr_h else "READY"
    return "READY" if s * (breakout - last) <= 0.5 * atr_h else "FORMING"


def _vol_confirm(h, direction, breakout, lookback=8) -> bool:
    s = 1 if direction == "LONG" else -1
    tail = h.iloc[-lookback:]
    brk = tail[s * (tail["close"] - breakout) > 0]
    return bool(len(brk) and nz(brk["rvol"].max()) >= 1.5)


def _mk(h, name, direction, start_i, breakout, invalidation, quality, atr_h, target=None, note=""):
    st = _status(h, direction, breakout, invalidation, atr_h)
    vc = _vol_confirm(h, direction, breakout)
    q = float(np.clip(quality, 0, 100))
    if st == "TRIGGERED" and not vc:
        q *= 0.85
    return dict(name=name, direction=direction, start=str(h.index[max(0, start_i)]), breakout=float(breakout),
                invalidation=float(invalidation), quality=round(q, 1), volume_confirmed=vc, status=st,
                target=float(target) if isnum(target) else None, note=note)


def pat_rectangle(h, atr_h):
    best = None
    for L in (20, 35, 50):
        if len(h) < L + 5:
            continue
        w = h.iloc[-(L + 3):-3]
        hi, lo = w["high"].max(), w["low"].min()
        width, mid = hi - lo, (hi + lo) / 2
        if width / atr_h > 7 or width / mid > 0.08:
            continue
        tol = max(0.25 * atr_h, 0.25 * width)
        th = int((w["high"] >= hi - tol).sum())
        tl = int((w["low"] <= lo + tol).sum())
        if th < 2 or tl < 2:
            continue
        q = 40 + 30 * max(0, 1 - width / (7 * atr_h)) + min(15, 3 * (th + tl - 4)) + (10 if L >= 35 else 5)
        c = h["close"].iloc[-1]
        if c >= mid:
            p = _mk(h, "Rectangle/Base Breakout", "LONG", len(h) - L - 3, hi, mid, q, atr_h, hi + width)
        else:
            p = _mk(h, "Rectangle Breakdown", "SHORT", len(h) - L - 3, lo, mid, q, atr_h, lo - width)
        if best is None or p["quality"] > best["quality"]:
            best = p
    return [best] if best else []


def pat_triangle(h, swh, swl, atr_h):
    n = len(h)
    H = [(i, p) for i, p in swh if i >= n - 80]
    Lw = [(i, p) for i, p in swl if i >= n - 80]
    if len(H) < 2 or len(Lw) < 2:
        return []
    hx, hy = np.array([i for i, _ in H], float), np.array([p for _, p in H])
    lx, ly = np.array([i for i, _ in Lw], float), np.array([p for _, p in Lw])
    bh, ah = np.polyfit(hx, hy, 1)
    bl, al = np.polyfit(lx, ly, 1)
    s0 = min(hx[0], lx[0])
    span = (n - 1) - s0
    hs, ls = bh * span / atr_h, bl * span / atr_h
    w_start = (bh * s0 + ah) - (bl * s0 + al)
    w_now = (bh * (n - 1) + ah) - (bl * (n - 1) + al)
    if w_start <= 0 or w_now <= 0 or w_now >= 0.85 * w_start:
        return []
    resid = np.concatenate([hy - (bh * hx + ah), ly - (bl * lx + al)]).std()
    q = 45 + 10 * min(len(H) + len(Lw) - 4, 3) + 20 * max(0, 1 - resid / atr_h) + 15 * (1 - w_now / w_start)
    out = []
    if abs(hs) < 1.0 and ls > 1.0:
        brk = hy.max()
        out.append(_mk(h, "Ascending Triangle", "LONG", int(s0), brk, Lw[-1][1], q, atr_h, brk + w_start))
    elif abs(ls) < 1.0 and hs < -1.0:
        brk = ly.min()
        out.append(_mk(h, "Descending Triangle", "SHORT", int(s0), brk, H[-1][1], q, atr_h, brk - w_start))
    elif hs < -0.75 and ls > 0.75:
        e50 = h["ema50"]
        up = nz(e50.iloc[-1]) >= nz(e50.iloc[-10])
        if up:
            brk = bh * (n - 1) + ah
            out.append(_mk(h, "Symmetrical Triangle", "LONG", int(s0), brk, Lw[-1][1], q - 5, atr_h, brk + w_start))
        else:
            brk = bl * (n - 1) + al
            out.append(_mk(h, "Symmetrical Triangle", "SHORT", int(s0), brk, H[-1][1], q - 5, atr_h, brk - w_start))
    return out


def pat_flag(h, atr_h):
    c, hi, lo, v = h["close"].values, h["high"].values, h["low"].values, h["volume"].values
    n = len(c)
    best = None
    for f in range(5, 16):
        for p in (5, 8, 10):
            if n < f + p + 2:
                continue
            ps, pe = n - 1 - f - p, n - 1 - f
            move = c[pe] - c[ps]
            if abs(move) < 3.5 * atr_h:
                continue
            fh, fl = hi[pe + 1:n - 1], lo[pe + 1:n - 1]
            if len(fh) < 3:
                continue
            up = move > 0
            if up:
                top = hi[ps:pe + 1].max()
                retr = (top - fl.min()) / abs(move)
            else:
                bot = lo[ps:pe + 1].min()
                retr = (fh.max() - bot) / abs(move)
            if retr > 0.5 or retr < 0 or (fh.max() - fl.min()) > 0.6 * abs(move):
                continue
            x = np.arange(len(fh), dtype=float)
            conv = np.polyfit(x, fh, 1)[0] < 0 < np.polyfit(x, fl, 1)[0]
            dry = v[pe + 1:n - 1].mean() < v[ps:pe + 1].mean()
            q = 50 + 25 * (1 - retr / 0.5) + 15 * min(1, abs(move) / (6 * atr_h)) + (10 if dry else 0)
            kind = "Pennant" if conv else "Flag"
            if up:
                pat = _mk(h, f"Bull {kind}", "LONG", ps, fh.max(), fl.min(), q, atr_h, fh.max() + abs(move))
            else:
                pat = _mk(h, f"Bear {kind}", "SHORT", ps, fl.min(), fh.max(), q, atr_h, fl.min() - abs(move))
            if best is None or pat["quality"] > best["quality"]:
                best = pat
    return [best] if best else []


def pat_double(h, swh, swl, atr_h):
    out, n = [], len(h)
    if len(swh) >= 2:
        (i1, p1), (i2, p2) = swh[-2], swh[-1]
        diff = abs(p1 - p2) / max(p1, p2)
        if i2 >= n - 40 and i2 - i1 >= 8 and diff <= 0.015:
            neck = float(h["low"].iloc[i1:i2 + 1].min())
            depth = max(p1, p2) - neck
            if depth >= 2 * atr_h:
                q = 55 + 25 * (1 - diff / 0.015) + min(20, 4 * depth / atr_h)
                out.append(_mk(h, "Double Top", "SHORT", i1, neck, max(p1, p2) + 0.1 * atr_h, q, atr_h, neck - depth))
    if len(swl) >= 2:
        (i1, p1), (i2, p2) = swl[-2], swl[-1]
        diff = abs(p1 - p2) / max(p1, p2)
        if i2 >= n - 40 and i2 - i1 >= 8 and diff <= 0.015:
            neck = float(h["high"].iloc[i1:i2 + 1].max())
            depth = neck - min(p1, p2)
            if depth >= 2 * atr_h:
                q = 55 + 25 * (1 - diff / 0.015) + min(20, 4 * depth / atr_h)
                out.append(_mk(h, "Double Bottom", "LONG", i1, neck, min(p1, p2) - 0.1 * atr_h, q, atr_h, neck + depth))
    return out


def pat_head_shoulders(h, swh, swl, atr_h):
    out, n = [], len(h)
    if len(swh) >= 3:
        (a, pa), (b, pb), (c_, pc) = swh[-3:]
        if c_ >= n - 40 and pb > pa + atr_h and pb > pc + atr_h and abs(pa - pc) / pb <= 0.03:
            neck = (h["low"].iloc[a:b + 1].min() + h["low"].iloc[b:c_ + 1].min()) / 2
            q = 60 + 25 * (1 - abs(pa - pc) / pb / 0.03) + min(15, 3 * (pb - neck) / atr_h)
            out.append(_mk(h, "Head & Shoulders", "SHORT", a, neck, pc + 0.1 * atr_h, q, atr_h, neck - (pb - neck)))
    if len(swl) >= 3:
        (a, pa), (b, pb), (c_, pc) = swl[-3:]
        if c_ >= n - 40 and pb < pa - atr_h and pb < pc - atr_h and abs(pa - pc) / max(pa, pc) <= 0.03:
            neck = (h["high"].iloc[a:b + 1].max() + h["high"].iloc[b:c_ + 1].max()) / 2
            q = 60 + 25 * (1 - abs(pa - pc) / max(pa, pc) / 0.03) + min(15, 3 * (neck - pb) / atr_h)
            out.append(_mk(h, "Inverse Head & Shoulders", "LONG", a, neck, pc - 0.1 * atr_h, q, atr_h, neck + (neck - pb)))
    return out


def pat_vcp(h, swh, swl, atr_h):
    n = len(h)
    L = h.iloc[-1]
    if not (L["close"] > nz(L["ema50"], np.inf) and nz(L["ema50"]) > nz(L["ema200"], np.inf)):
        return []
    depths, lows = [], []
    for i, p in [x for x in swh if x[0] >= n - 150]:
        nxt = [(j, q) for j, q in swl if j > i]
        if nxt:
            depths.append((p - nxt[0][1]) / p)
            lows.append(nxt[0][1])
    if len(depths) < 3:
        return []
    d3 = depths[-3:]
    if not (d3[1] < 0.85 * d3[0] and d3[2] < 0.85 * d3[1] and d3[2] <= 0.06):
        return []
    pivot = swh[-1][1]
    q = 60 + 20 * (1 - d3[2] / 0.06) + min(20, 5 * len(depths))
    return [_mk(h, "VCP Contraction", "LONG", n - 150, pivot, swl[-1][1], q, atr_h, pivot + (pivot - min(lows[-3:])))]


def pat_nr7(h, d, atr_h, tf: Timeframe):
    done = session_complete(h.index[-1], tf) if tf.intraday else True
    pos = len(d) - 1 if done else len(d) - 2
    if pos < 7:
        return []
    rng = d["high"] - d["low"]
    if rng.iloc[pos] > rng.iloc[pos - 6:pos + 1].min():
        return []
    day = d.iloc[pos]
    up = nz(d["close"].iloc[pos]) >= nz(d["ema20"].iloc[pos], -np.inf) if "ema20" in d else True
    q = 55 + 20 * (1 - rng.iloc[pos] / rng.iloc[pos - 6:pos + 1].mean())
    if up:
        return [_mk(h, "NR7 Compression", "LONG", len(h) - 7, day["high"], day["low"], q, atr_h,
                    day["high"] + 2 * rng.iloc[pos])]
    return [_mk(h, "NR7 Compression", "SHORT", len(h) - 7, day["low"], day["high"], q, atr_h,
                day["low"] - 2 * rng.iloc[pos])]


def pat_squeeze(h, comp, atr_h):
    if not comp["in_compression"]:
        return []
    width = comp["hi"] - comp["lo"]
    q = 55 + 30 * (1 - comp["pctile"] / 0.10)
    up = nz(h["ema20"].iloc[-1]) >= nz(h["ema50"].iloc[-1])
    direction = comp["breakout"] or ("LONG" if up else "SHORT")
    name = "Breakout from Volatility Compression" if comp["breakout"] else "Volatility Compression"
    if direction == "LONG":
        return [_mk(h, name, "LONG", len(h) - 12, comp["hi"], comp["lo"], q, atr_h, comp["hi"] + 2 * width)]
    return [_mk(h, name, "SHORT", len(h) - 12, comp["lo"], comp["hi"], q, atr_h, comp["lo"] - 2 * width)]


def pat_channel(h, atr_h):
    if len(h) < 60:
        return []
    c = h["close"].iloc[-1]
    hi50, lo50 = h["high"].iloc[-51:-1].max(), h["low"].iloc[-51:-1].min()
    adx = nz(h["adx"].iloc[-1])
    out = []
    if hi50 - c <= 0.5 * atr_h or c > hi50:
        q = 50 + min(25, adx) + min(15, 10 * nz(h["rvol"].iloc[-1]) - 10)
        out.append(_mk(h, "50-bar Channel Breakout", "LONG", len(h) - 51, hi50,
                       h["low"].iloc[-11:-1].min(), q, atr_h, hi50 + (hi50 - lo50) * 0.5))
    if c - lo50 <= 0.5 * atr_h or c < lo50:
        q = 50 + min(25, adx) + min(15, 10 * nz(h["rvol"].iloc[-1]) - 10)
        out.append(_mk(h, "50-bar Channel Breakdown", "SHORT", len(h) - 51, lo50,
                       h["high"].iloc[-11:-1].max(), q, atr_h, lo50 - (hi50 - lo50) * 0.5))
    return out


def detect_patterns(h, d, swh, swl, atr_h, comp, tf: Timeframe) -> List[dict]:
    pats: List[dict] = []
    for fn in (lambda: pat_rectangle(h, atr_h), lambda: pat_triangle(h, swh, swl, atr_h),
               lambda: pat_flag(h, atr_h), lambda: pat_double(h, swh, swl, atr_h),
               lambda: pat_head_shoulders(h, swh, swl, atr_h), lambda: pat_vcp(h, swh, swl, atr_h),
               lambda: pat_nr7(h, d, atr_h, tf), lambda: pat_squeeze(h, comp, atr_h), lambda: pat_channel(h, atr_h)):
        try:
            pats.extend(fn())
        except Exception as e:
            log.debug("pattern error: %s", e)
    return pats


# =============================================================================
# 6. RELATIVE STRENGTH & MARKET REGIME
# =============================================================================
def rs_block(h, d, bench_p: Optional[pd.DataFrame], bench_d: Optional[pd.DataFrame]) -> dict:
    """RS over 1 primary bar and 1/5/20 days versus a benchmark (primary-TF and daily series)."""
    out = dict(rs_bar=np.nan, rs_1d=np.nan, rs_5d=np.nan, rs_20d=np.nan, rs_line_up=None)
    if bench_p is not None and len(bench_p) > 2:
        idx = h.index.intersection(bench_p.index)
        if len(idx) > 2:
            s1, b1 = h["close"].loc[idx], bench_p["close"].loc[idx]
            out["rs_bar"] = (s1.iloc[-1] / s1.iloc[-2] - 1) - (b1.iloc[-1] / b1.iloc[-2] - 1)
    if bench_d is None or len(bench_d) < 25:
        return out
    bd = bench_d["close"]
    sd = d["close"]
    idx = sd.index.intersection(bd.index)
    sd, bd = sd.loc[idx], bd.loc[idx]
    for k in (1, 5, 20):
        if len(sd) > k:
            out[f"rs_{k}d"] = (sd.iloc[-1] / sd.iloc[-1 - k] - 1) - (bd.iloc[-1] / bd.iloc[-1 - k] - 1)
    if len(sd) > 25:
        ratio = sd / bd
        out["rs_line_up"] = bool(ratio.iloc[-1] > ratio.ewm(span=20, adjust=False).mean().iloc[-1])
    return out


def market_regime(nifty_d: Optional[pd.DataFrame]) -> dict:
    """Broad-market regime from NIFTY DAILY bars (independent of the scan timeframe)."""
    if nifty_d is None or len(nifty_d) < 60:
        return dict(regime="UNKNOWN", bias="NEUTRAL", trend_score=0)
    d = add_indicators(nifty_d)
    L = d.iloc[-1]
    sc = 0
    sc += 1 if L["close"] > L["ema20"] else -1
    sc += 1 if L["ema20"] > L["ema50"] else -1
    if isnum(L["ema200"]):
        sc += 1 if L["ema50"] > L["ema200"] else -1
    sc += 1 if L["ema20"] > d["ema20"].iloc[-6] else -1
    if nz(L["adx"]) > 20:
        sc += 1 if L["pdi"] > L["mdi"] else -1
    atrp = d["atr_pct"].dropna()
    pctile = float((atrp.iloc[:-1] < atrp.iloc[-1]).mean()) if len(atrp) > 20 else 0.5
    high_vol = pctile >= 0.9 and atrp.iloc[-1] > 1.4 * atrp.median()
    if high_vol:
        reg = "HIGH_VOLATILITY"
    elif sc >= 4:
        reg = "STRONG_BULL"
    elif sc >= 2:
        reg = "BULL"
    elif sc <= -4:
        reg = "STRONG_BEAR"
    elif sc <= -2:
        reg = "BEAR"
    else:
        reg = "SIDEWAYS"
    return dict(regime=reg, bias="BULL" if sc > 0 else "BEAR" if sc < 0 else "NEUTRAL", trend_score=sc,
                nifty_close=r2(L["close"]), ema20=r2(L["ema20"]), ema50=r2(L["ema50"]), ema200=r2(L["ema200"]),
                adx=r2(L["adx"]), atr_pct=r2(L["atr_pct"]), atr_pct_pctile=r2(pctile))


def regime_adjust(side: str, reg: dict) -> float:
    r = reg.get("regime")
    if side == "LONG":
        adj = {"STRONG_BEAR": -10, "BEAR": -5, "HIGH_VOLATILITY": -3}.get(r, 0)
        if r == "HIGH_VOLATILITY" and reg.get("bias") == "BEAR":
            adj -= 2
    else:
        adj = {"STRONG_BULL": -10, "BULL": -5, "HIGH_VOLATILITY": -3}.get(r, 0)
        if r == "HIGH_VOLATILITY" and reg.get("bias") == "BULL":
            adj -= 2
    return adj


# =============================================================================
# 7. FEATURE ENGINE (per stock)
# =============================================================================
def compute_features(u: dict, fr: dict, bench: dict, sector_d, cfg: Config, tf: Timeframe) -> dict:
    """fr = build_frames(...): p (primary), mid, d (daily), w (weekly), htf1, htf2."""
    h, d, w, h4, t1, t2 = fr["p"], fr["d"], fr["w"], fr["mid"], fr["htf1"], fr["htf2"]
    L, P = h.iloc[-1], h.iloc[-2]
    price = float(L["close"])
    atr_h = nz(L["atr"], price * 0.006)
    atr_d = nz(d["atr"].iloc[-1], atr_h * 2.6)
    swh, swl = find_swings(h, cfg.swing_k)
    comp = compression_state(h)
    last20 = h.iloc[-20:]
    upv = last20.loc[last20["close"] > last20["open"], "volume"].sum()
    dnv = last20.loc[last20["close"] < last20["open"], "volume"].sum()
    rng = max(L["high"] - L["low"], 1e-9)
    dd = d if (not tf.intraday or session_complete(h.index[-1], tf) or len(d) < 3) else d.iloc[:-1]   # no partial day
    f = dict(
        symbol=u["symbol"], info=u, tf_label=tf.label, tf_names=fr["names"], mid_label=tf.mid_label,
        last_ts=h.index[-1], price=price, atr_h=atr_h, atr_d=atr_d,
        atr_pct_d=atr_d / price * 100, hv=nz(dd["logret"].tail(20).std() * math.sqrt(252)),
        turnover_cr=nz((dd["close"] * dd["volume"]).tail(20).mean() / 1e7),
        ema20=L["ema20"], ema50=L["ema50"], ema100=L["ema100"], ema200=L["ema200"],
        sma20=L["sma20"], sma50=L["sma50"],
        ema20_slope=nz((L["ema20"] - h["ema20"].iloc[-6]) / atr_h),
        ema50_slope=nz((L["ema50"] - h["ema50"].iloc[-6]) / atr_h),
        ext_atr=nz((price - L["ema20"]) / atr_h),
        rsi=nz(L["rsi"], 50), rsi_prev3=nz(h["rsi"].iloc[-4], 50),
        macd=nz(L["macd"]), macd_sig=nz(L["macd_sig"]), hist=nz(L["macd_hist"]), hist_prev=nz(P["macd_hist"]),
        adx=nz(L["adx"]), adx_prev=nz(h["adx"].iloc[-6]), pdi=nz(L["pdi"]), mdi=nz(L["mdi"]),
        rvol=nz(L["rvol"], 1), vol=float(L["volume"]), vol_ma20=nz(L["vol_ma20"]), vol_ma50=nz(L["vol_ma50"]),
        updown_ratio=float(upv / dnv) if dnv > 0 else 2.0,
        obv=nz(L["obv"]), obv_ema=nz(L["obv_ema"]), cmf=nz(L["cmf"]), chop=nz(L["chop"], 50),
        bbw=nz(L["bbw"]), bb_mid=nz(L["bb_mid"], price), bbw_expanding=comp["expanding"],
        last_open=float(L["open"]), last_high=float(L["high"]), last_low=float(L["low"]),
        close_pos=float((L["close"] - L["low"]) / rng), body_ratio=float(abs(L["close"] - L["open"]) / rng),
        comp=comp, swh=swh, swl=swl,
        d_close=t1["close"].iloc[-1], d_ema20=t1["ema20"].iloc[-1], d_ema50=t1["ema50"].iloc[-1], d_rsi=nz(t1["rsi"].iloc[-1], 50),
        w_close=t2["close"].iloc[-1], w_ema10=t2["ema10"].iloc[-1], w_ema20=t2["ema20"].iloc[-1],
        h4_close=h4["close"].iloc[-1], h4_ema20=h4["ema20"].iloc[-1], h4_hist=nz(h4["macd_hist"].iloc[-1]),
    )
    # v5.8: change vs the previous session's close (intraday: today's partial bar built from confirmed candles)
    f["day_chg"] = float(d["close"].iloc[-1] / d["close"].iloc[-2] - 1) if len(d) >= 2 and d["close"].iloc[-2] > 0 else np.nan
    f["levels"] = key_levels(h, d, w, tf)
    f["sr"] = sr_levels(swh, swl, price, 0.35 * atr_d)
    f["structure"] = price_structure(h, swh, swl, atr_h)
    f["patterns"] = detect_patterns(h, d, swh, swl, atr_h, comp, tf)
    f.update(rs_block(h, d, bench.get("p"), bench.get("d")))
    for k, v in rs_block(h, d, None, sector_d).items():
        f[f"sec_{k}"] = v
    f["vol"] = volatility_forecast(dd, price, atr_d, cfg.holding_days or tf.default_hold_days, cfg)
    f["rv_fc"] = f["vol"].get("ann_fc", np.nan) / 100          # forecast realised vol (annual, decimal)
    f["plans"] = {side: build_plan(f, side, cfg) for side in ("LONG", "SHORT")}
    f["tf_state"] = classify_tf(h), classify_tf(t1), classify_tf(t2)
    return f


def classify_tf(x: pd.DataFrame) -> str:
    L = x.iloc[-1]
    c, e20, e50 = L["close"], L["ema20"], L["ema50"]
    if not isnum(e50) and isnum(L["ema10"]) and isnum(e20):      # short series (e.g. monthly): use EMA10/EMA20
        e20, e50 = L["ema10"], L["ema20"]
    if not (isnum(e20) and isnum(e50)):
        return "Insufficient data"
    hist, r = nz(L["macd_hist"]), nz(L["rsi"], 50)
    sc = (int(c > e20) + int(e20 > e50) + int(hist > 0) + int(r > 55)
          - int(c < e20) - int(e20 < e50) - int(hist < 0) - int(r < 45))
    return {4: "Strong Bullish", 3: "Bullish", 2: "Bullish", -2: "Bearish", -3: "Bearish",
            -4: "Strong Bearish"}.get(int(sc), "Neutral")


# =============================================================================
# 8. TRADE PLAN (entry / stop / targets) — computed in "signed space"
# =============================================================================
def build_plan(f: dict, side: str, cfg: Config) -> dict:
    s = 1.0 if side == "LONG" else -1.0
    X = lambda v: s * float(v)  # noqa: E731  (signed space: 'up' = favourable)
    price, ah, ad = X(f["price"]), f["atr_h"], f["atr_d"]
    pats = [p for p in f["patterns"] if p["direction"] == side and p["status"] not in ("FAILED", "EXTENDED")]
    best = max(pats, key=lambda p: p["quality"] * STATUS_WEIGHT[p["status"]], default=None)
    if best and best["status"] in ("READY", "FORMING"):
        entry = X(best["breakout"]) + 0.1 * ah
        etype = f"{f['tf_label']} close beyond {best['name']} level"
        pending = True
    elif best and best["status"] == "TRIGGERED":
        entry, etype, pending = price, f"{best['name']} confirmed on last closed {f['tf_label']} candle", False
    else:
        extreme = X(f["last_high"] if side == "LONG" else f["last_low"])
        entry = max(extreme + 0.05 * ah, price)
        etype = f"Break of last confirmed {f['tf_label']} candle {'high' if side == 'LONG' else 'low'}"
        pending = True
    stops = []
    if best and isnum(best["invalidation"]):
        stops.append(X(best["invalidation"]) - 0.1 * ah)
    for _, p in reversed((f["swl"] if side == "LONG" else f["swh"])[-8:]):
        if X(p) < entry - 0.5 * ah:
            stops.append(X(p) - 0.2 * ah)
            break
    valid = [v for v in stops if v < entry - 0.5 * ah]
    stop = max(valid) if valid else entry - 1.5 * ah
    risk = float(np.clip(entry - stop, 1.0 * ah, 1.25 * ad))
    stop = entry - risk

    # ---- targets: structural objectives, R-multiples set minimum spacing, resistance clusters cap the path
    k = f["levels"]
    if side == "LONG":
        clusters = f["sr"]["resistance"]
        key_lv = [k["pdh"], k["pwh"], k["hi3m"], k["hi52"]]
    else:
        clusters = f["sr"]["support"]
        key_lv = [k["pdl"], k["pwl"], k["lo3m"], k["lo52"]]
    # v6.0: MAJOR obstacles (3+ touch clusters, previous-week / 3-month / 52-week extremes) cap every target;
    # MINOR ones (2-touch clusters, previous-day extreme) only cap T1, where partial profit is booked.
    major = {X(lv) for lv, n in clusters if n >= 3} | {X(v) for v in key_lv[1:] if isnum(v)}
    minor = {X(lv) for lv, n in clusters if n == 2} | ({X(key_lv[0])} if isnum(key_lv[0]) else set())
    obstacles = sorted(v for v in major | minor if v > entry + 0.25 * risk)
    major_obs = sorted(v for v in major if v > entry + 0.25 * risk)
    objectives = set(obstacles) | {X(lv) for lv, _ in clusters}
    for p_ in pats:
        if isnum(p_.get("target")):
            objectives.add(X(p_["target"]))
    objectives |= {entry + m * ad for m in (1.0, 1.5, 2.0, 2.5, 3.0, 4.0)}
    objectives = sorted(v for v in objectives if v > entry + 0.5 * risk)
    tg: List[float] = []
    capped_by: List[Optional[float]] = []
    prev = entry
    for mult in (1.0, 2.0, 3.0):
        want = max(entry + mult * risk, prev + 0.5 * ah)
        caps = obstacles if mult == 1.0 else major_obs
        block = next((o for o in caps if prev < o < want), None)
        if block is not None:
            t = block - 0.1 * ah          # book just before the obstacle
            capped_by.append(block)
        else:
            t = next((o for o in objectives if o >= want), want)
            capped_by.append(None)
        t = max(t, prev + 0.25 * ah)
        tg.append(t)
        prev = t
    H = cfg.holding_days
    vf = f.get("vol") or {}
    if cfg.vol_model != "legacy" and isnum(vf.get("em")) and vf["em"] > 0:
        em = vf["em"]                     # v5.6: price x forecast daily sigma x sqrt(H)
    else:                                 # v5.5 formula (ATR is ~1.3-1.6x sigma, so this overstates the move)
        em = ad * math.sqrt(H)
        if f["hv"] > 0:
            em = 0.5 * (em + f["price"] * f["hv"] * math.sqrt(H / 252))
    sig_d = vf.get("sigma_d", np.nan)
    back = lambda v: s * v  # noqa: E731
    setup = best["name"] if best else None
    if not setup:
        near_ema = abs(f["price"] - nz(f["ema20"], f["price"])) <= 0.5 * ah
        setup = ("Pullback to EMA20 in trend" if near_ema else "Trend continuation") if \
            (s * (f["ema20"] - f["ema50"]) > 0 if isnum(f["ema50"]) else False) else "No trend, no pattern"
        # v5.8: was "Momentum (no pattern)" - but this branch runs exactly when EMA20/EMA50 are NOT aligned
    return dict(side=side, entry=back(entry), stop=back(stop), t1=back(tg[0]), t2=back(tg[1]), t3=back(tg[2]),
                risk=risk, rr1=(tg[0] - entry) / risk, rr2=(tg[1] - entry) / risk, rr3=(tg[2] - entry) / risk,
                expected_move=em, p_t1=reach_prob(f["price"], back(tg[0]), sig_d, H),
                p_t2=reach_prob(f["price"], back(tg[1]), sig_d, H), p_stop=reach_prob(f["price"], back(stop), sig_d, H),
                realistic=(tg[0] - entry) <= 1.5 * em and (tg[1] - entry) <= 2.5 * em,
                # v5.5: capped at the configured holding period (H) so the realism check above, the
                # time exit, the event window and the expiry choice all use the same horizon
                hold_days=int(min(H, max(1, math.ceil((tg[1] - entry) / (0.5 * ad))))),
                capped_by=[back(c_) if c_ is not None else None for c_ in capped_by],
                t2_vs_expected=(tg[1] - entry) / em if em > 0 else np.nan, entry_type=etype, pending=pending, setup=setup, pattern=best,
                dist_to_entry_atr=(entry - price) / ad)


# =============================================================================
# 9. TECHNICAL SCORE (LONG / SHORT, 100 each — not normalised)
# =============================================================================
def rs_component(side: str, rs_pct, sec5, sec20) -> float:
    """Relative-strength points (max 15): cross-sectional percentile + outperforming the sector."""
    L = side == "LONG"
    s = 1 if L else -1
    pctl = nz(rs_pct, 50)
    rs = 12 * (pctl if L else 100 - pctl) / 100
    if isnum(sec5) and isnum(sec20):
        rs += 1.5 * (int(s * sec5 > 0) + int(s * sec20 > 0))
    else:
        rs += 1.5
    return float(min(15, rs))


def rs_percentile_frame(df: pd.DataFrame) -> pd.Series:
    """Weighted cross-sectional RS percentile (0-100) for the rows of ONE timestamp."""
    w = {"rs_bar": 0.1, "rs_1d": 0.2, "rs_5d": 0.3, "rs_20d": 0.4}
    ranks = df[list(w)].rank(pct=True) * 100
    num = sum(ranks[k].fillna(0) * wk for k, wk in w.items())
    den = sum(ranks[k].notna() * wk for k, wk in w.items())
    return (num / den.replace(0, np.nan)).fillna(50.0)


def score_side(f: dict, side: str, reg: dict) -> Tuple[float, dict]:
    L = side == "LONG"
    s = 1 if L else -1

    def gt(a, b) -> int:
        if not (isnum(a) and isnum(b)):
            return 0
        return int(a > b) if L else int(a < b)

    p = f["price"]
    k = f["levels"]
    st = f["structure"]
    c = {}
    # Trend structure (15)
    c["trend"] = float(3 * gt(p, f["ema20"]) + 3 * gt(f["ema20"], f["ema50"]) + 3 * gt(f["ema50"], f["ema200"]) +
                       2 * gt(p, f["ema200"]) + 2 * int(s * f["ema20_slope"] > 0) + 2 * int(s * f["ema50_slope"] > 0))
    if (L and st["hh"] and st["hl"]) or (not L and st["lh"] and st["ll"]):
        c["trend"] = min(15, c["trend"] + 1)
    # Momentum (10)
    rr = f["rsi"] if L else 100 - f["rsi"]
    m = 4 if 55 <= rr <= 72 else 2 if (50 <= rr < 55 or 72 < rr <= 80) else 1 if rr > 80 else 0
    m += 1 if s * (f["rsi"] - f["rsi_prev3"]) > 0 else 0
    m += 2 * gt(f["macd"], f["macd_sig"]) + 1 * (s * f["macd"] > 0)
    if s * (f["hist"] - f["hist_prev"]) > 0:
        m += 2 if s * f["hist"] > 0 else 1
    if (L and st["bear_div"]) or (not L and st["bull_div"]):
        m -= 3
    c["momentum"] = float(np.clip(m, 0, 10))
    # ADX / DMI (10)
    rising = f["adx"] > f["adx_prev"]
    a = 3 * gt(f["pdi"], f["mdi"])
    a += 4 if f["adx"] >= 25 else 3 if f["adx"] >= 20 else ((2 if rising else 1) if f["adx"] >= 15 else (1 if rising else 0))
    a += 2 if (rising and gt(f["pdi"], f["mdi"])) else 0
    a += 1 if (abs(f["pdi"] - f["mdi"]) > 5 and gt(f["pdi"], f["mdi"])) else 0
    c["adx_dmi"] = float(min(10, a))
    # Volume / RVOL (10)
    rv = f["rvol"]
    v = 4 if rv >= 2 else 3 if rv >= 1.5 else 2 if rv >= 1.1 else 1 if rv >= 0.8 else 0
    if s * (p - f["last_open"]) <= 0:
        v *= 0.5
    ud = f["updown_ratio"] if L else 1 / max(f["updown_ratio"], 1e-9)
    v += 3 if ud >= 1.3 else 1.5 if ud >= 1.0 else 0
    v += 2 * gt(f["obv"], f["obv_ema"]) + (1 if s * f["cmf"] > 0.05 else 0)
    c["volume"] = float(min(10, v))
    # Relative strength (15)
    c["relative_strength"] = rs_component(side, f.get("rs_pct"), f.get("sec_rs_5d"), f.get("sec_rs_20d"))
    # Breakout / breakdown quality (15)
    b = (4 * gt(p, k["h20"] if L else k["l20"]) + 3 * gt(p, k["h50"] if L else k["l50"]) +
         2 * gt(p, k["pdh"] if L else k["pdl"]) + 2 * gt(p, k["pwh"] if L else k["pwl"]))
    pos = f["close_pos"] if L else 1 - f["close_pos"]
    b += 2 if pos >= 0.7 else 1 if pos >= 0.5 else 0
    b += 1 if (f["body_ratio"] >= 0.5 and s * (p - f["last_open"]) > 0) else 0
    ext = s * f["ext_atr"]
    b -= 4 if ext > 3 else 2 if ext > 2.5 else 0
    if (L and p >= 0.97 * k["hi52"]) or (not L and p <= 1.03 * k["lo52"]):
        b += 1
    if (L and st["false_breakout"]) or (not L and st["failed_breakdown"]):
        b -= 5
    if (L and (st["failed_breakdown"] or st["retest_long"])) or (not L and (st["false_breakout"] or st["retest_short"])):
        b += 1
    c["breakout_quality"] = float(np.clip(b, 0, 15))
    # Pattern (10)
    pats = [x for x in f["patterns"] if x["direction"] == side]
    c["pattern"] = round(max([x["quality"] * STATUS_WEIGHT[x["status"]] for x in pats], default=0) / 10, 2)
    # Volatility structure (5)
    adp = f["atr_pct_d"]
    vs = 2 if 1 <= adp <= 4 else 1 if (0.7 <= adp < 1 or 4 < adp <= 5.5) else 0
    if f["comp"]["breakout"] == side:
        vs += 2
    elif f["comp"]["in_compression"]:
        vs += 1
    if f["bbw_expanding"] and s * (p - f["bb_mid"]) > 0:
        vs += 1
    if f["chop"] > 61.8:
        vs -= 1
    c["volatility"] = float(np.clip(vs, 0, 5))
    # Higher-timeframe confirmation (5)
    htf = gt(f["d_close"], f["d_ema20"]) + gt(f["d_ema20"], f["d_ema50"]) + 0.5 * ((f["d_rsi"] > 50) if L else (f["d_rsi"] < 50))
    htf += gt(f["w_close"], f["w_ema10"]) + 0.5 * gt(f["w_ema10"], f["w_ema20"])
    htf += 1 if (gt(f["h4_close"], f["h4_ema20"]) and s * f["h4_hist"] > 0) else 0
    c["htf"] = float(min(5, htf))
    # Risk / reward structure (5)
    r = f["plans"][side]["rr2"]
    c["risk_reward"] = 5.0 if r >= 3 else 3.5 if r >= 2 else 2.0 if r >= 1.5 else 0.0
    c["regime_adj"] = regime_adjust(side, reg)
    total = float(np.clip(sum(c.values()), 0, 100))
    return round(total, 1), {k_: round(float(v_), 2) for k_, v_ in c.items()}


def add_rs_percentiles(feats: List[dict]) -> None:
    if not feats:
        return
    df = pd.DataFrame([{k: f.get(k) for k in ("rs_bar", "rs_1d", "rs_5d", "rs_20d")} for f in feats], dtype=float)
    pct_ = rs_percentile_frame(df)                       # same function as the backtest
    for i, f in enumerate(feats):
        f["rs_pct"] = float(pct_.iloc[i])


# =============================================================================
# 10. OPTION MATHS (Black-Scholes, used to fill gaps & reprice targets)
# =============================================================================
def _ncdf(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def _npdf(x):
    return math.exp(-0.5 * x * x) / math.sqrt(2 * math.pi)


def bs_price(S, K, T, sig, r, call):
    if T <= 0 or sig <= 0:
        return max(0.0, S - K) if call else max(0.0, K - S)
    d1 = (math.log(S / K) + (r + 0.5 * sig * sig) * T) / (sig * math.sqrt(T))
    d2 = d1 - sig * math.sqrt(T)
    if call:
        return S * _ncdf(d1) - K * math.exp(-r * T) * _ncdf(d2)
    return K * math.exp(-r * T) * _ncdf(-d2) - S * _ncdf(-d1)


def bs_greeks(S, K, T, sig, r, call) -> dict:
    if T <= 0 or sig <= 0:
        return dict(delta=np.nan, gamma=np.nan, theta=np.nan, vega=np.nan)
    sq = math.sqrt(T)
    d1 = (math.log(S / K) + (r + 0.5 * sig * sig) * T) / (sig * sq)
    d2 = d1 - sig * sq
    gamma = _npdf(d1) / (S * sig * sq)
    vega = S * _npdf(d1) * sq / 100
    if call:
        delta = _ncdf(d1)
        theta = (-S * _npdf(d1) * sig / (2 * sq) - r * K * math.exp(-r * T) * _ncdf(d2)) / 365
    else:
        delta = _ncdf(d1) - 1
        theta = (-S * _npdf(d1) * sig / (2 * sq) + r * K * math.exp(-r * T) * _ncdf(-d2)) / 365
    return dict(delta=delta, gamma=gamma, theta=theta, vega=vega)


def implied_vol(price, S, K, T, r, call) -> float:
    intrinsic = max(0.0, S - K) if call else max(0.0, K - S)
    if price <= intrinsic + 1e-6 or T <= 0:
        return np.nan
    lo, hi = 0.01, 3.0
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if bs_price(S, K, T, mid, r, call) > price:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi)


# =============================================================================
# 11. DERIVATIVES — FUTURES, OPTION CHAIN, CONFIRMATION
# =============================================================================
def fetch_futures(ux: UpstoxClient, u: dict, now: pd.Timestamp) -> dict:
    out = dict(available=False)
    keys = [u["instrument_key"]] + u["fut_keys"][:2]
    q = ux.quotes([k for k in keys if k])
    sq = q.get(u["instrument_key"], {})
    out["spot"] = nz(sq.get("last_price"), np.nan)
    out["spot_ts"] = parse_upstox_ts(sq)
    if not u["fut_keys"]:
        return out
    fq = q.get(u["fut_keys"][0])
    if not fq:
        return out
    fut, oi = nz(fq.get("last_price"), np.nan), nz(fq.get("oi"), np.nan)
    chg = nz(fq.get("net_change"), np.nan)
    prev_close = fut - chg if isnum(chg) else nz((fq.get("ohlc") or {}).get("close"), np.nan)
    prev_oi = np.nan
    try:
        rows = ux.candles(u["fut_keys"][0], "days", 1, now.date() - timedelta(days=12), now.date(), 30)
        dfc = candles_to_df(rows)
        dfc = dfc[dfc.index.date < now.date()]
        if len(dfc):
            prev_oi = float(dfc["oi"].iloc[-1])
    except Exception as e:
        log.debug("futures daily candles failed: %s", e)
    doi = oi - prev_oi if isnum(prev_oi) else np.nan
    dpx = fut - prev_close if isnum(prev_close) else np.nan
    if isnum(doi) and isnum(dpx):
        buildup = ("Long buildup" if dpx > 0 and doi > 0 else "Short buildup" if dpx < 0 and doi > 0 else
                   "Short covering" if dpx > 0 and doi < 0 else "Long unwinding" if dpx < 0 and doi < 0 else "Flat")
    else:
        buildup = "Unknown"
    spot = out["spot"]
    dte = (u["fut_expiries"][0] - now.date()).days if u["fut_expiries"] else np.nan
    basis = fut - spot if isnum(spot) else np.nan
    roll = np.nan
    if len(u["fut_keys"]) > 1 and u["fut_keys"][1] in q:
        noi = nz(q[u["fut_keys"][1]].get("oi"), np.nan)
        if isnum(noi) and isnum(oi) and (noi + oi) > 0:
            roll = noi / (noi + oi)
    out.update(available=True, fut_key=u["fut_keys"][0], expiry=str(u["fut_expiries"][0]) if u["fut_expiries"] else None,
               price=fut, prev_close=prev_close, price_chg=dpx, price_chg_pct=dpx / prev_close if isnum(dpx) and prev_close else np.nan,
               volume=nz(fq.get("volume"), np.nan), oi=oi, prev_oi=prev_oi, chg_oi=doi,
               chg_oi_pct=doi / prev_oi if isnum(doi) and prev_oi else np.nan,
               basis=basis, basis_pct=basis / spot * 100 if isnum(basis) and spot else np.nan,
               annualised_basis_pct=(basis / spot) * 365 / max(dte, 1) * 100 if isnum(basis) and spot and isnum(dte) else np.nan,
               rollover=roll, dte=dte, buildup=buildup, ts=parse_upstox_ts(fq))
    return out


def parse_chain(data: list, cfg: Config, now: pd.Timestamp, expiry: date) -> Tuple[pd.DataFrame, float]:
    rows, spot = [], np.nan
    for it in data:
        K = nz(it.get("strike_price"), np.nan)
        spot = nz(it.get("underlying_spot_price"), spot)
        for typ, key in (("CE", "call_options"), ("PE", "put_options")):
            o = it.get(key) or {}
            md, g = o.get("market_data") or {}, o.get("option_greeks") or {}
            rows.append(dict(strike=K, type=typ, instrument_key=o.get("instrument_key"),
                             ltp=md.get("ltp"), bid=md.get("bid_price"), ask=md.get("ask_price"),
                             bid_qty=md.get("bid_qty"), ask_qty=md.get("ask_qty"), volume=md.get("volume"),
                             oi=md.get("oi"), prev_oi=md.get("prev_oi"), close=md.get("close_price"),
                             iv=g.get("iv"), delta=g.get("delta"), gamma=g.get("gamma"), theta=g.get("theta"),
                             vega=g.get("vega"), pop=g.get("pop")))
    df = pd.DataFrame(rows)
    if df.empty:
        return df, spot
    for c in df.columns:
        if c not in ("type", "instrument_key"):
            df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.dropna(subset=["strike"]).sort_values(["type", "strike"]).reset_index(drop=True)
    df["chg_oi"] = df["oi"] - df["prev_oi"]
    df["mid"] = np.where((df["bid"] > 0) & (df["ask"] > 0), (df["bid"] + df["ask"]) / 2, df["ltp"])
    df["spread"] = df["ask"] - df["bid"]
    df["spread_pct"] = np.where(df["mid"] > 0, df["spread"] / df["mid"] * 100, np.nan)
    T = max((expiry - now.date()).days, 0) / 365 + 0.25 / 365
    call = df["type"] == "CE"
    df["intrinsic"] = np.where(call, (spot - df["strike"]).clip(lower=0), (df["strike"] - spot).clip(lower=0))
    df["extrinsic"] = (df["mid"] - df["intrinsic"]).clip(lower=0)
    df["dist_pct"] = (df["strike"] / spot - 1) * 100
    atm = df.loc[(df["strike"] - spot).abs().idxmin(), "strike"] if isnum(spot) else np.nan
    df["moneyness"] = np.where(df["strike"] == atm, "ATM",
                               np.where((call & (df["strike"] < spot)) | (~call & (df["strike"] > spot)), "ITM", "OTM"))
    # Fill missing IV / greeks with Black-Scholes
    for i, r in df.iterrows():
        prem = r["mid"] if isnum(r["mid"]) and r["mid"] > 0 else r["ltp"]
        if not isnum(prem) or prem <= 0 or not isnum(spot):
            continue
        iv = r["iv"] / 100 if isnum(r["iv"]) and r["iv"] > 0 else implied_vol(prem, spot, r["strike"], T, cfg.risk_free, r["type"] == "CE")
        if not isnum(iv):
            continue
        if not (isnum(r["iv"]) and r["iv"] > 0):
            df.at[i, "iv"] = iv * 100
        if not isnum(r["delta"]) or r["delta"] == 0:
            g = bs_greeks(spot, r["strike"], T, iv, cfg.risk_free, r["type"] == "CE")
            for k, v in g.items():
                df.at[i, k] = v
    return df, spot


def chain_analytics(ch: pd.DataFrame, spot: float) -> dict:
    ce, pe = ch[ch["type"] == "CE"].set_index("strike"), ch[ch["type"] == "PE"].set_index("strike")
    a: Dict[str, Any] = {}

    def top(s, above=None):
        s = s.dropna()
        if above is True:
            s = s[s.index >= spot]
        elif above is False:
            s = s[s.index <= spot]
        return (float(s.idxmax()), float(s.max())) if len(s) and s.max() > 0 else (np.nan, np.nan)

    a["call_max_oi"] = top(ce["oi"])
    a["call_max_add"] = top(ce["chg_oi"])
    a["call_max_unwind"] = top(-ce["chg_oi"])
    a["put_max_oi"] = top(pe["oi"])
    a["put_max_add"] = top(pe["chg_oi"])
    a["put_max_unwind"] = top(-pe["chg_oi"])
    a["call_wall"] = top(ce["oi"], above=True)[0]
    a["put_wall"] = top(pe["oi"], above=False)[0]
    a["resistances"] = [float(k) for k in ce["oi"][ce.index >= spot].nlargest(3).index]
    a["supports"] = [float(k) for k in pe["oi"][pe.index <= spot].nlargest(3).index]
    coi, poi = nz(ce["oi"].sum()), nz(pe["oi"].sum())
    cv, pv = nz(ce["volume"].sum()), nz(pe["volume"].sum())
    cc, pc = nz(ce["chg_oi"].sum()), nz(pe["chg_oi"].sum())
    a["pcr_oi"] = poi / coi if coi else np.nan
    a["pcr_vol"] = pv / cv if cv else np.nan
    a["pcr_chg_oi"] = pc / cc if cc > 0 else np.nan
    a["call_chg_oi_total"], a["put_chg_oi_total"] = cc, pc
    strikes = sorted(set(ch["strike"]))
    ceo, peo = ce["oi"].reindex(strikes).fillna(0).values, pe["oi"].reindex(strikes).fillna(0).values
    ks = np.array(strikes)
    pain = [float((ceo * np.clip(x - ks, 0, None)).sum() + (peo * np.clip(ks - x, 0, None)).sum()) for x in ks]
    a["max_pain"] = float(ks[int(np.argmin(pain))]) if len(ks) else np.nan
    atm = float(ks[np.abs(ks - spot).argmin()]) if len(ks) else np.nan
    a["atm"] = atm
    ivs = [ce["iv"].get(atm, np.nan), pe["iv"].get(atm, np.nan)]
    ivs = [x for x in ivs if isnum(x) and x > 0]
    a["atm_iv"] = float(np.mean(ivs)) if ivs else np.nan
    otm_c = ce[(ce.index >= spot * 1.04) & (ce["iv"] > 0)]["iv"]
    otm_p = pe[(pe.index <= spot * 0.96) & (pe["iv"] > 0)]["iv"]
    a["iv_skew"] = float(otm_p.iloc[-1] - otm_c.iloc[0]) if len(otm_c) and len(otm_p) else np.nan
    spikes = []
    for side_df, t in ((ce, "CE"), (pe, "PE")):
        iv = side_df["iv"][side_df["iv"] > 0]
        med = iv.rolling(5, center=True, min_periods=3).median()
        for k in iv.index[(iv > 1.3 * med)]:
            spikes.append(f"{t} {k:g}")
    a["iv_spikes"] = spikes
    return a


def derivative_confirmation(side, fut, ca, plan, f) -> dict:
    L = side == "LONG"
    notes = []
    fut_pts = 2.5
    if fut.get("available") and fut.get("buildup") not in (None, "Unknown", "Flat"):
        bu = fut["buildup"]
        table = ({"Long buildup": 5, "Short covering": 4, "Long unwinding": 1, "Short buildup": 0} if L else
                 {"Short buildup": 5, "Long unwinding": 4, "Short covering": 1, "Long buildup": 0})
        fut_pts = table[bu]
        notes.append(f"Futures: {bu} (price {pct(fut.get('price_chg_pct'))}, OI {pct(fut.get('chg_oi_pct'))})")
        if L and nz(fut.get("basis_pct")) < -0.5:
            fut_pts -= 0.5
            notes.append("Futures at unusual discount to spot")
    else:
        notes.append("Futures positioning unavailable")
    oi = 5.0
    ca_, pa_ = ca["call_chg_oi_total"], ca["put_chg_oi_total"]
    if L:
        if pa_ > ca_ and pa_ > 0:
            oi += 2; notes.append("Put writing exceeds call writing")
        elif ca_ > 1.5 * max(pa_, 0) and ca_ > 0:
            oi -= 2; notes.append("Call writing dominates (overhead supply)")
        pcr = ca["pcr_oi"]
        if isnum(pcr):
            oi += 1 if pcr > 1.0 else -1 if pcr < 0.6 else 0
        cw, pw = ca["call_wall"], ca["put_wall"]
        if isnum(cw):
            if plan["entry"] < cw < plan["t1"]:
                oi -= 2; notes.append(f"Call wall {cw:g} sits before T1")
            elif cw >= plan["t2"]:
                oi += 1; notes.append(f"Call wall {cw:g} beyond T2")
        if isnum(pw) and pw >= plan["stop"]:
            oi += 1; notes.append(f"Put support {pw:g} above stop")
        if isnum(pw) and any(abs(pw - s_) / pw < 0.01 for s_, _ in f["sr"]["support"]):
            oi += 1; notes.append("Option support aligns with technical support")
    else:
        if ca_ > pa_ and ca_ > 0:
            oi += 2; notes.append("Call writing exceeds put writing")
        elif pa_ > 1.5 * max(ca_, 0) and pa_ > 0:
            oi -= 2; notes.append("Put writing dominates (support below)")
        pcr = ca["pcr_oi"]
        if isnum(pcr):
            oi += 1 if pcr < 0.8 else -1 if pcr > 1.4 else 0
        cw, pw = ca["call_wall"], ca["put_wall"]
        if isnum(pw):
            if plan["t1"] < pw < plan["entry"]:
                oi -= 2; notes.append(f"Put wall {pw:g} sits before T1")
            elif pw <= plan["t2"]:
                oi += 1; notes.append(f"Put wall {pw:g} beyond T2")
        if isnum(cw) and cw <= plan["stop"]:
            oi += 1; notes.append(f"Call resistance {cw:g} below stop")
        if isnum(cw) and any(abs(cw - r_) / cw < 0.01 for r_, _ in f["sr"]["resistance"]):
            oi += 1; notes.append("Option resistance aligns with technical resistance")
    oi = float(np.clip(oi, 0, 10))
    fut_pts = float(np.clip(fut_pts, 0, 5))
    ratio = (oi + fut_pts) / 15
    label = "CONFIRMS" if ratio >= 0.65 else "CONFLICTS" if ratio <= 0.4 else "NEUTRAL"
    if fut.get("available") and fut_pts == 0 and oi <= 4:
        label = "CONFLICTS"
    return dict(oi_pts=oi, fut_pts=fut_pts, score=round(ratio * 100, 1), label=label, notes=notes)


# =============================================================================
# 12. EXPIRY + STRIKE SELECTION
# =============================================================================
def expiry_metrics(ch, spot, lot, dte, need_dte, cfg) -> dict:
    ks = np.array(sorted(set(ch["strike"])))
    if not len(ks) or not isnum(spot):
        return dict(score=-1)
    near = ks[np.argsort(np.abs(ks - spot))[:4]]
    z = ch[ch["strike"].isin(near)]
    vol_lots = nz(z["volume"].sum()) / lot
    spread = nz(z["spread_pct"].median(), 99)
    atm = z.iloc[(z["strike"] - spot).abs().argsort()[:2]]
    theta_pct = nz((atm["theta"].abs() / atm["mid"].replace(0, np.nan) * 100).mean(), 99)
    liq_ok = spread <= cfg.max_spread_pct and vol_lots >= cfg.min_opt_volume_lots
    time_fit = min(1.0, dte / max(need_dte, 1))
    score = 50 * time_fit + 40 * min(1, math.log1p(vol_lots) / math.log1p(2000)) + 10 * (1 - min(theta_pct / 6, 1))
    if dte < cfg.min_dte:
        score -= 30
    return dict(score=round(score, 1), liq_ok=liq_ok, vol_lots=vol_lots, spread=spread, theta_pct=theta_pct, dte=dte)


def option_plan(row, side, spot, plan, dte, atr_d, cfg, triggered) -> dict:
    call = row["type"] == "CE"
    K = row["strike"]
    iv = nz(row["iv"]) / 100
    T = max(dte, 0) / 365 + 0.25 / 365
    mid = row["mid"] if isnum(row["mid"]) and row["mid"] > 0 else row["ltp"]
    if iv <= 0 or not isnum(mid):
        return {}
    offset = mid - bs_price(spot, K, T, iv, cfg.risk_free, call)

    def px(S, days, ivx=iv):
        T2 = max(T - days * 1.4 / 365, 0.25 / 365)
        intrinsic = max(0.0, S - K) if call else max(0.0, K - S)
        return max(bs_price(S, K, T2, ivx, cfg.risk_free, call) + offset, intrinsic, 0.05)

    # v6.0: fractional sessions (each leg was rounded UP to whole days, charging extra theta)
    d_entry = 0.0 if triggered else min(3.0, abs(plan["entry"] - spot) / (0.5 * atr_d))
    ask = row["ask"] if isnum(row["ask"]) and row["ask"] > 0 else mid
    entry = ask if triggered else px(plan["entry"], d_entry) + 0.5 * nz(row["spread"])
    days = [d_entry + max(0.5, abs(plan[t] - plan["entry"]) / (0.5 * atr_d)) for t in ("t1", "t2", "t3")]
    t1, t2, t3 = (px(plan[t], dd) for t, dd in zip(("t1", "t2", "t3"), days))
    stop = px(plan["stop"], d_entry + max(0.5, abs(plan["entry"] - plan["stop"]) / (0.5 * atr_d)))
    t2_iv_crush = px(plan["t2"], days[1], max(iv - 0.03, 0.01))
    rr = (t2 - entry) / (entry - stop) if entry > stop else np.nan
    return dict(entry=entry, stop=stop, t1=t1, t2=t2, t3=t3, rr=rr, days=days, t2_iv_minus3=t2_iv_crush,
                breakeven=(K + entry) if call else (K - entry))


def evaluate_strikes(ch, side, spot, lot, plan, f, dconf, tech, dte, cfg, triggered, dirconf,
                     now: Optional[pd.Timestamp] = None, ivs: Optional[dict] = None, strong: bool = False) -> List[dict]:
    typ = "CE" if side == "LONG" else "PE"
    c = ch[ch["type"] == typ].sort_values("strike").reset_index(drop=True)
    if c.empty:
        return []
    atm_i = int((c["strike"] - spot).abs().idxmin())
    rng = range(atm_i - 3, atm_i + 3) if typ == "CE" else range(atm_i - 2, atm_i + 4)
    idxs = [i for i in rng if 0 <= i < len(c)]
    extra = c.index[(c["delta"].abs() >= 0.55) & (c["delta"].abs() <= 0.70)].tolist()
    idxs = sorted(set(idxs + extra))
    if len(idxs) > 8:                                 # keep the 8 nearest the preferred 0.60 delta
        idxs = sorted(sorted(idxs, key=lambda i: abs(abs(nz(c.loc[i, "delta"], 0.5)) - 0.60))[:8])
    early = now is not None and is_market_open(now) and now.time() < dtime(9, 45)   # first 30 min: volume still building
    closed = now is not None and not is_market_open(now)     # v6.0: after hours bid/ask are cleared - judge on OI + LTP
    max_vol = max(nz(c["volume"].max()), 1)
    hv = f["hv"] if (cfg.vol_model == "legacy" or not isnum(f.get("rv_fc")) or f["rv_fc"] <= 0) else f["rv_fc"]
    hv = max(hv, 1e-6)                 # v5.6: IV is compared with the FORECAST vol over the hold
    out = []
    for i in idxs:
        r = c.loc[i]
        reasons = []
        vol_l, oi_l = nz(r["volume"]) / lot, nz(r["oi"]) / lot
        live_quote = nz(r["bid"]) > 0 and nz(r["ask"]) > 0
        if not live_quote and not closed:
            reasons.append("missing bid/ask")
        if nz(r["ltp"]) <= 0 or (nz(r["volume"]) == 0 and not early and not closed):
            reasons.append("no trades today (stale LTP)")
        if live_quote and nz(r["spread_pct"], 99) > cfg.max_spread_pct:
            reasons.append(f"spread {nz(r['spread_pct'], 99):.1f}% > {cfg.max_spread_pct}%")
        if vol_l < cfg.min_opt_volume_lots and not early and not closed:
            reasons.append(f"volume {vol_l:.0f} lots < {cfg.min_opt_volume_lots:.0f}")
        if oi_l < cfg.min_opt_oi_lots:
            reasons.append(f"OI {oi_l:.0f} lots < {cfg.min_opt_oi_lots:.0f}")
        if live_quote and (nz(r["bid_qty"]) < lot or nz(r["ask_qty"]) < lot):
            reasons.append("less than 1 lot on bid/ask")
        dlt = abs(nz(r["delta"]))
        iv = nz(r["iv"])
        theta_pct = abs(nz(r["theta"])) / r["mid"] * 100 if nz(r["mid"]) > 0 else 99
        op = option_plan(r, side, spot, plan, dte, f["atr_d"], cfg, triggered)
        # --- score (100)
        sc = {}
        sc["underlying"] = 20 * tech / 100
        sc["direction"] = dirconf
        sc["delta"] = 10 if 0.55 <= dlt <= 0.70 else 7 if (0.45 <= dlt < 0.55 or 0.70 < dlt <= 0.80) else \
            5 if 0.80 < dlt <= 0.90 else 3 if 0.35 <= dlt < 0.45 else 0
        sc["liquidity"] = 15 * (0.5 * min(1, math.log1p(vol_l) / math.log1p(500)) + 0.5 * min(1, math.log1p(oi_l) / math.log1p(2000)))
        sp = nz(r["spread_pct"], 99) if live_quote else 2.0
        sc["bid_ask"] = 10 if sp <= 0.5 else 8 if sp <= 1 else 5 if sp <= 2 else 3 if sp <= 3 else 0
        sc["oi_structure"] = dconf["oi_pts"]
        sc["volume"] = 5 * nz(r["volume"]) / max_vol
        sc["futures"] = dconf["fut_pts"]
        ivhv = iv / 100 / hv if iv > 0 else np.nan
        vedge = vol_edge(hv, iv)                       # v5.7 CHECK 2: (forecast vol - IV) / IV
        ivq = (0 if not isnum(vedge) else 5 if vedge >= 0.10 else 4 if vedge >= 0 else 2.5 if vedge >= -0.15
               else 1 if vedge >= cfg.min_vol_edge else 0)
        atm_iv = nz(c.loc[atm_i, "iv"])
        if atm_iv > 0 and iv > 1.15 * atm_iv:
            ivq -= 1
        sc["iv"] = max(0, ivq)
        sc["theta"] = 5 if theta_pct <= 1 else 3.5 if theta_pct <= 2 else 2 if theta_pct <= 3 else 1 if theta_pct <= 5 else 0
        em_exp = spot * iv / 100 * math.sqrt(max(dte, 1) / 365) if iv > 0 else f["atr_d"] * math.sqrt(max(dte, 1))
        if op:
            be = op["breakeven"]
            s = 1 if side == "LONG" else -1
            need = s * (be - spot)
            if s * (plan["t1"] - be) >= 0:
                sc["expected_move"] = 5
            elif s * (plan["t2"] - be) >= 0:
                sc["expected_move"] = 3.5
            else:
                sc["expected_move"] = max(0, 2 - need / max(em_exp, 1e-9))
            if need > max(s * (plan["t3"] - spot), em_exp):
                reasons.append("breakeven needs an unrealistic move")
            if isnum(op["rr"]) and op["rr"] < cfg.min_option_rr - 1e-6:
                reasons.append(f"option R:R {op['rr']:.2f} < {cfg.min_option_rr}")
        else:
            sc["expected_move"] = 0
            reasons.append("cannot model option (no IV)")
        if isnum(ivhv) and ivhv > cfg.max_iv_hv_ratio:
            reasons.append(f"IV/HV {ivhv:.2f} excessive (IV-crush risk)")
        overridden = False
        if isnum(vedge) and vedge < cfg.min_vol_edge:                         # v5.7 CHECK 2 gate
            if strong:
                overridden = True
            else:
                reasons.append(f"vol edge {vedge * 100:+.1f}% < {cfg.min_vol_edge * 100:+.1f}% "
                               f"(IV {iv:.1f}% vs forecast {hv * 100:.1f}%)")
        if ivs and ivs.get("applied") and ivs["ivp"] >= cfg.max_ivp:          # v5.7 CHECK 1 gate
            if strong:
                overridden = True
            else:
                reasons.append(f"IV percentile {ivs['ivp']:.0f} >= {cfg.max_ivp:g} (premium expensive vs its own history)")
        total = round(sum(sc.values()), 1)
        out.append(dict(strike=r["strike"], type=typ, moneyness=r["moneyness"], instrument_key=r["instrument_key"],
                        ltp=r["ltp"], bid=r["bid"], ask=r["ask"], bid_qty=r["bid_qty"], ask_qty=r["ask_qty"],
                        spread_pct=r["spread_pct"], volume=r["volume"], vol_lots=vol_l, oi=r["oi"], oi_lots=oi_l,
                        chg_oi=r["chg_oi"], iv=iv, iv_hv=ivhv, delta=r["delta"], gamma=r["gamma"], theta=r["theta"],
                        theta_pct=theta_pct, vega=r["vega"], intrinsic=r["intrinsic"], extrinsic=r["extrinsic"],
                        vol_edge=vedge, fc_vol=hv * 100, edge_limit=cfg.min_vol_edge, vol_override=overridden,
                        score=total, components={k: round(v, 2) for k, v in sc.items()}, gate_fail=reasons,
                        passed=not reasons, plan=op))
    return out


# =============================================================================
# 12b. OPTION-BUYER CHECKS (v5.7)
#      1) IV PERCENTILE   - is the option expensive compared with this stock's own IV history?
#      2) VOLATILITY EDGE - is the forecast realised volatility above or below the option's IV?
#      3) FRACTIONAL KELLY - how many lots, from the backtest win rate and win/loss size
#      + daily option-chain snapshots (your own history for future option backtests)
# =============================================================================
_IV_LOCKS: Dict[str, threading.Lock] = {}
_IV_LOCKS_GUARD = threading.Lock()


def _iv_lock(sym: str) -> threading.Lock:
    with _IV_LOCKS_GUARD:
        return _IV_LOCKS.setdefault(sym, threading.Lock())


def iv_history_path(cfg: Config, sym: str) -> str:
    return os.path.join(cfg.cache_dir, "iv_history", f"{re.sub(r'[^A-Za-z0-9_-]', '_', sym)}.csv")


def update_iv_history(cfg: Config, sym: str, today: date, atm_iv: float, dte: int, expiry: Optional[date]) -> pd.DataFrame:
    """One ATM-IV row per stock per day (a later run the same day replaces that day's row)."""
    path = iv_history_path(cfg, sym)
    cols = ["date", "atm_iv", "dte", "expiry"]
    with _iv_lock(sym):
        try:
            hist = pd.read_csv(path) if os.path.exists(path) else pd.DataFrame(columns=cols)
        except Exception:
            hist = pd.DataFrame(columns=cols)
        if isnum(atm_iv) and atm_iv > 0:
            hist = hist[hist["date"].astype(str) != str(today)]
            row = pd.DataFrame([dict(date=str(today), atm_iv=round(float(atm_iv), 3), dte=dte,
                                     expiry=str(expiry) if expiry else "")])
            hist = row if hist.empty else pd.concat([hist, row], ignore_index=True)
            try:
                os.makedirs(os.path.dirname(path), exist_ok=True)
                hist.sort_values("date").tail(800).to_csv(path, index=False)
            except Exception as e:
                log.debug("IV history not saved for %s: %s", sym, e)
    return hist


def iv_stats(cfg: Config, sym: str, today: date, atm_iv: float, dte: int, expiry: Optional[date]) -> dict:
    """CHECK 1 - IV percentile = % of the past (up to 252) daily ATM-IV readings BELOW today's ATM IV.
    IV rank = where today's IV sits between the lowest and highest reading (0 = low, 100 = high)."""
    hist = update_iv_history(cfg, sym, today, atm_iv, dte, expiry)
    past = pd.to_numeric(hist[hist["date"].astype(str) != str(today)]["atm_iv"], errors="coerce").dropna().tail(252)
    first = str(hist["date"].astype(str).min()) if len(hist) else None
    d = dict(atm_iv=atm_iv if isnum(atm_iv) else np.nan, n_days=int(len(past)), need=cfg.ivp_min_days,
             limit=cfg.max_ivp, file=iv_history_path(cfg, sym), since=first, dte=dte,
             expiry=str(expiry) if expiry else None, ivp=np.nan, ivr=np.nan, lo=np.nan, hi=np.nan, applied=False)
    if not isnum(atm_iv) or atm_iv <= 0:
        d["status"], d["detail"] = "NO DATA", "ATM IV could not be read from the option chain"
    elif len(past) < cfg.ivp_min_days:
        d["status"] = "NOT APPLIED"
        d["detail"] = (f"building history: {len(past)}/{cfg.ivp_min_days} days saved "
                       f"(run daily, or use --collect-iv once a day)")
    else:
        lo, hi = min(float(past.min()), float(atm_iv)), max(float(past.max()), float(atm_iv))   # range includes today
        d.update(ivp=float((past < atm_iv).mean() * 100), ivr=float((atm_iv - lo) / (hi - lo) * 100) if hi > lo else 50.0,
                 lo=lo, hi=hi, applied=True)
        d["status"] = "PASS" if d["ivp"] < cfg.max_ivp else "BLOCK"
        d["detail"] = (f"ATM IV {atm_iv:.1f}% is above {d['ivp']:.0f}% of the last {len(past)} days "
                       f"(range {lo:.1f}-{hi:.1f}%, IV rank {d['ivr']:.0f})")
    return d


def save_chain_snapshot(cfg: Config, sym: str, expiry: date, ch: pd.DataFrame, spot: float, now: pd.Timestamp) -> Optional[str]:
    """Saves the parsed option chain: cache/chain_snapshots/YYYY-MM-DD/SYMBOL_EXPIRY_HHMM.csv.gz"""
    if not cfg.chain_snapshots or ch is None or ch.empty:
        return None
    try:
        folder = os.path.join(cfg.cache_dir, "chain_snapshots", f"{now:%Y-%m-%d}")
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, f"{sym}_{expiry:%Y%m%d}_{now:%H%M}.csv.gz")
        out = ch.copy()
        out.insert(0, "spot", spot)
        out.insert(0, "snapshot_time", str(now))
        out.to_csv(path, index=False, compression="gzip")
        return path
    except Exception as e:
        log.debug("chain snapshot not saved for %s: %s", sym, e)
        return None


def vol_edge(fc_vol: float, iv_pct: float) -> float:
    """CHECK 2 - (forecast realised vol - IV) / IV.  +10% = the option is priced 10% BELOW the move you
    expect (cheap for a buyer); -25% = priced 33% above it (expensive)."""
    if not (isnum(fc_vol) and isnum(iv_pct)) or fc_vol <= 0 or iv_pct <= 0:
        return np.nan
    return (fc_vol - iv_pct / 100) / (iv_pct / 100)


def is_vol_reason(x: str) -> bool:
    return "vol edge" in x or "IV percentile" in x


def kelly_size(cfg: Config, setup: str, best: Optional[dict], lot: int) -> dict:
    """CHECK 3 - fractional Kelly.  Full Kelly f* = p - (1 - p) / b, with p = backtest win rate and
    b = average win / average loss (in R).  Risk per trade = kelly_fraction x f*, capped at max_risk_pct.
    Lots = risk budget / (option entry premium - option stop premium) / lot size, rounded DOWN."""
    out = dict(capital=cfg.capital, kelly_fraction=cfg.kelly_fraction, max_risk_pct=cfg.max_risk_pct, lot=lot,
               source=None, n=0, p=np.nan, b=np.nan, full_kelly=np.nan, risk_pct=np.nan, budget=np.nan,
               risk_per_lot=np.nan, lots=0, capital_at_risk=0.0, premium_outlay=0.0, note="")
    cal = cfg.calibration if (cfg.calibration and cfg.calibration.get("applied")) else None
    stats = None
    st_setup = cfg.setup_stats.get(setup) if cal else None
    if st_setup and nz(st_setup.get("n")) >= cfg.kelly_min_trades:
        stats, out["source"] = st_setup, f"backtest of setup '{setup}'"
    elif cal and nz((cal.get("oos_calibrated") or {}).get("n")) >= cfg.kelly_min_trades:
        stats, out["source"] = cal["oos_calibrated"], "backtest: all walk-forward (unseen-data) trades"
    if stats:
        p = nz(stats.get("win_rate"), np.nan) / 100
        aw, al = stats.get("avg_win_r"), stats.get("avg_loss_r")
        if isnum(aw) and isnum(al) and al < 0:
            b = aw / abs(al)
        else:                                            # older calibration files: b from profit factor
            pf = stats.get("profit_factor")
            pf = 10.0 if (pf is None or (isinstance(pf, float) and math.isinf(pf))) else pf
            b = pf * (1 - p) / p if isnum(pf) and 0 < p < 1 else np.nan
        full = p - (1 - p) / b if isnum(b) and b > 0 and isnum(p) else np.nan
        out.update(n=int(nz(stats.get("n"))), p=p, b=b, full_kelly=full)
        if isnum(full) and full > 0:
            out["risk_pct"] = float(min(cfg.kelly_fraction * full * 100, cfg.max_risk_pct))
            out["status"] = "APPLIED"
            if cfg.kelly_fraction * full * 100 > cfg.max_risk_pct:
                out["note"] = f"capped at the {cfg.max_risk_pct:g}% maximum"
        else:
            out["risk_pct"], out["status"] = 0.0, "NO EDGE"
            out["note"] = "backtest win rate x payoff gives no positive edge - Kelly size is zero"
    else:
        out["risk_pct"], out["status"] = cfg.fallback_risk_pct, "FALLBACK"
        out["source"] = ("no validated backtest calibration" if not cal else
                         f"fewer than {cfg.kelly_min_trades} backtest trades") + f" - fixed {cfg.fallback_risk_pct:g}% risk"
    out["budget"] = cfg.capital * out["risk_pct"] / 100
    op = (best or {}).get("plan") or {}
    if op and isnum(op.get("entry")) and isnum(op.get("stop")) and op["entry"] > op["stop"]:
        per_lot = (op["entry"] - op["stop"]) * lot
        lots = int(out["budget"] // per_lot) if per_lot > 0 else 0
        one_pct = per_lot / cfg.capital * 100 if cfg.capital > 0 else np.nan          # v5.8
        out.update(one_lot_risk_pct=one_pct, one_lot_premium=op["entry"] * lot,
                   capital_for_1_lot=(per_lot / (out["risk_pct"] / 100)) if out["risk_pct"] > 0 else np.nan)
        if lots == 0 and out["risk_pct"] > 0:
            if cfg.min_one_lot and isnum(one_pct) and one_pct <= cfg.max_risk_pct + 1e-9:
                lots = 1
                out["note"] = (f"--min-one-lot: 1 lot risks Rs {per_lot:,.0f} = {one_pct:.2f}% of capital - above the "
                               f"{out['risk_pct']:g}% budget but within the {cfg.max_risk_pct:g}% maximum")
            else:
                out["note"] = (f"1 lot risks Rs {per_lot:,.0f} ({one_pct:.2f}% of capital), more than the "
                               f"Rs {out['budget']:,.0f} budget - 0 lots. You would need capital of about "
                               f"Rs {out['capital_for_1_lot']:,.0f} at {out['risk_pct']:g}% risk"
                               + (f", or --min-one-lot (allowed while 1 lot <= --max-risk {cfg.max_risk_pct:g}%)"
                                  if one_pct <= cfg.max_risk_pct else
                                  f"; 1 lot is also above the {cfg.max_risk_pct:g}% maximum"))
        out.update(risk_per_lot=per_lot, lots=lots, capital_at_risk=lots * per_lot,
                   premium_outlay=lots * op["entry"] * lot)
    elif best is None:
        if out["status"] != "NO EDGE":
            out["status"] = "NOT SIZED"
        out["note"] = out["note"] or "no option strike passed the checks - nothing to size (0 lots)"
    return out


def _ref_strike(der: dict) -> Optional[dict]:
    """The strike the checks are reported on: the selected one, else the best-scoring one."""
    if not der:
        return None
    if der.get("best"):
        return der["best"]
    strikes = der.get("strikes") or []
    return max(strikes, key=lambda s: s["score"]) if strikes else None


def buyer_checks(r: dict) -> dict:
    """Collects the three checks for one candidate (used by every report and by report.json)."""
    der = r.get("der") or {}
    f = r["f"]
    ivs = dict(der.get("ivstats") or {})
    if ivs and ivs.get("status") == "BLOCK" and der.get("vol_override"):
        ivs["status"] = "OVERRIDDEN"
    ref = _ref_strike(der)
    v = f.get("vol") or {}
    e = dict(status="NO DATA", strike=None, iv=np.nan, fc_vol=np.nan, edge=np.nan, limit=None, points=np.nan,
             model=v.get("model"), horizon=v.get("horizon"), detail="no option strikes evaluated")
    if ref:
        e.update(strike=f"{ref['strike']:g} {ref['type']}", iv=ref.get("iv"), fc_vol=ref.get("fc_vol"),
                 edge=ref.get("vol_edge"), points=(ref.get("components") or {}).get("iv"))
        e["limit"] = ref.get("edge_limit")
        if not isnum(e["edge"]):
            e["status"], e["detail"] = "NO DATA", "strike has no IV"
        else:
            failed = any("vol edge" in x for x in ref.get("gate_fail", []))
            e["status"] = "BLOCK" if failed else ("OVERRIDDEN" if ref.get("vol_override") else "PASS")
            e["detail"] = (f"forecast vol {e['fc_vol']:.1f}% vs IV {e['iv']:.1f}% -> edge {e['edge'] * 100:+.1f}% "
                           f"(limit {e['limit'] * 100:+.1f}%)")
    k = (r.get("final") or {}).get("sizing") or {}
    return dict(ivp=ivs, edge=e, kelly=k, strong=der.get("strong_signal"), override_rule=der.get("override_rule"))


def _fmt_pct0(x, signed=False):
    if not isnum(x):
        return "-"
    return f"{x:+.0f}%" if signed else f"{x:.0f}%"


def buyer_checks_lines(r: dict, md: bool = False) -> List[str]:
    """Detailed, plain-language call-out of the three checks for ONE candidate."""
    bc = buyer_checks(r)
    i, e, k = bc["ivp"], bc["edge"], bc["kelly"]
    b = (lambda s: f"**{s}**") if md else (lambda s: s)
    L = []
    # 1) IV percentile
    L.append(f"{b('1) IV PERCENTILE')}   status: {b(i.get('status', 'NO DATA'))}")
    if i:
        L.append(f"     today's ATM IV        : {fmt(i.get('atm_iv'), 1)}%   (expiry {i.get('expiry')}, {i.get('dte')} DTE)")
        L.append(f"     IV percentile / rank  : {_fmt_pct0(i.get('ivp'))} / {fmt(i.get('ivr'), 0)}"
                 f"   (blocks buying at >= {i.get('limit'):g})")
        L.append(f"     history used          : {i.get('n_days')} days (needs {i.get('need')}), "
                 f"range {fmt(i.get('lo'), 1)}-{fmt(i.get('hi'), 1)}%, since {i.get('since')}")
        L.append(f"     data file             : {i.get('file')}")
        L.append(f"     -> {i.get('detail')}")
    else:
        L.append("     -> not checked (no option chain for this stock)")
    # 2) volatility edge
    L.append(f"{b('2) VOLATILITY EDGE')}   status: {b(e['status'])}")
    L.append(f"     strike checked        : {e['strike'] or '-'}")
    L.append(f"     forecast realised vol : {fmt(e['fc_vol'], 1)}%  ({e['model']} model, next {e['horizon']} sessions)")
    L.append(f"     option IV             : {fmt(e['iv'], 1)}%")
    L.append(f"     edge = (fcst - IV)/IV : {fmt(e['edge'] * 100 if isnum(e['edge']) else np.nan, 1)}%"
             f"   (blocks below {_fmt_pct0(e['limit'] * 100 if isnum(e['limit']) else np.nan, True)}; "
             f"strike score points {fmt(e['points'], 1)}/5)")
    L.append(f"     -> {e['detail']}")
    if bc.get("override_rule"):
        L.append(f"     override rule         : {bc['override_rule']}  ->  "
                 f"{'ACTIVE (strong signal)' if bc.get('strong') else 'not active'}")
    # 3) Kelly
    L.append(f"{b('3) POSITION SIZE (fractional Kelly)')}   status: {b(k.get('status', '-'))}")
    if k:
        L.append(f"     stats source          : {k.get('source')}" + (f"  ({k['n']} trades)" if k.get("n") else ""))
        if isnum(k.get("p")):
            L.append(f"     win rate p / payoff b : {k['p'] * 100:.1f}% / {fmt(k.get('b'), 2)} (avg win / avg loss, in R)")
            L.append(f"     full Kelly f*         : {fmt(k.get('full_kelly', np.nan) * 100 if isnum(k.get('full_kelly')) else np.nan, 2)}%"
                     f"   x fraction {k['kelly_fraction']:g}  (max {k['max_risk_pct']:g}%)")
        L.append(f"     risk per trade        : {fmt(k.get('risk_pct'), 2)}% of Rs {k['capital']:,.0f} = Rs {nz(k.get('budget')):,.0f}")
        L.append(f"     risk per lot          : Rs {nz(k.get('risk_per_lot')):,.0f}  (option entry - stop premium) x lot {k['lot']}")
        if isnum(k.get("one_lot_risk_pct")):                                         # v5.8
            L.append(f"     1 lot risks           : {k['one_lot_risk_pct']:.2f}% of capital  (premium for 1 lot "
                     f"Rs {nz(k.get('one_lot_premium')):,.0f}; capital needed for 1 lot at {fmt(k.get('risk_pct'), 2)}% "
                     f"risk: Rs {nz(k.get('capital_for_1_lot')):,.0f})")
        L.append(f"     LOTS TO BUY           : {k.get('lots', 0)}   (capital at risk Rs {nz(k.get('capital_at_risk')):,.0f}, "
                 f"premium outlay Rs {nz(k.get('premium_outlay')):,.0f})")
        if k.get("note"):
            L.append(f"     -> {k['note']}")
    return L


def buyer_checks_row(r: dict) -> dict:
    """One flat row per candidate for the summary table / buyer_checks.csv."""
    bc = buyer_checks(r)
    i, e, k = bc["ivp"], bc["edge"], bc["kelly"]
    return dict(symbol=r["f"]["symbol"], side=r["side"], state=r["final"]["state"],
                atm_iv=r2(i.get("atm_iv")), iv_percentile=r2(i.get("ivp"), 1), iv_rank=r2(i.get("ivr"), 1),
                iv_history_days=i.get("n_days"), ivp_status=i.get("status", "NO DATA"),
                edge_strike=e["strike"], strike_iv=r2(e["iv"]), forecast_vol=r2(e["fc_vol"]),
                vol_edge_pct=r2(e["edge"] * 100 if isnum(e["edge"]) else np.nan, 1), edge_status=e["status"],
                kelly_status=k.get("status"), kelly_source=k.get("source"), win_rate=r2(nz(k.get("p"), np.nan) * 100, 1),
                payoff_b=r2(k.get("b")), full_kelly_pct=r2(nz(k.get("full_kelly"), np.nan) * 100),
                risk_pct=r2(k.get("risk_pct")), risk_per_lot=r2(k.get("risk_per_lot"), 0),
                one_lot_risk_pct=r2(k.get("one_lot_risk_pct")), capital_for_1_lot=r2(k.get("capital_for_1_lot"), 0),
                lots=k.get("lots", 0),
                capital_at_risk=r2(k.get("capital_at_risk"), 0), note=k.get("note"))


def buyer_table_text(ranked: List[dict], st: "Style") -> List[str]:
    rows, cols = [], []
    colr = {"PASS": "green", "APPLIED": "green", "BLOCK": "red", "NO EDGE": "red", "OVERRIDDEN": "yellow",
            "FALLBACK": "yellow", "NOT APPLIED": "yellow", "NO DATA": "dim", "NOT SIZED": "dim"}
    for r in ranked:
        x = buyer_checks_row(r)
        rows.append([x["symbol"], _num(x["atm_iv"], 1), _fmt_pct0(x["iv_percentile"]), str(x["iv_history_days"] or 0),
                     x["ivp_status"], _num(x["forecast_vol"], 1), _fmt_pct0(x["vol_edge_pct"], True), x["edge_status"],
                     _fmt_pct0(x["win_rate"]), _num(x["risk_pct"], 2), _num(x["one_lot_risk_pct"], 2),
                     str(x["lots"]), x["kelly_status"] or "-"])
        cols.append([None, None, None, None, colr.get(x["ivp_status"]), None, None, colr.get(x["edge_status"]),
                     None, None, None, "bold", colr.get(x["kelly_status"])])
    return _table(["Stock", "ATM IV%", "IVP", "Days", "IVP check", "Fcst vol%", "Edge", "Edge check",
                   "Win%", "Risk%", "1-lot%", "Lots", "Kelly"], rows, "lrrrlrrlrrrrl", cols, st)


_STATUS_BG = {"PASS": "#16a34a", "APPLIED": "#16a34a", "BLOCK": "#dc2626", "NO EDGE": "#dc2626",
              "OVERRIDDEN": "#d97706", "FALLBACK": "#d97706", "NOT APPLIED": "#d97706",
              "NO DATA": "#6b7280", "NOT SIZED": "#6b7280"}


def buyer_checks_html(r: dict) -> str:
    """Theme-aware HTML (light + dark) of the same lines the console prints."""
    e = html.escape
    boxes, cur = [], None
    for line in buyer_checks_lines(r):
        m = re.match(r"^(\d\) .+?)\s+status: (.+)$", line)
        if m:
            cur = dict(title=m.group(1), status=m.group(2).strip(), rows=[], notes=[])
            boxes.append(cur)
        elif cur is not None:
            t = line.strip()
            if t.startswith("->"):
                cur["notes"].append(t[2:].strip())
            elif " : " in t:
                k, v = t.split(" : ", 1)
                cur["rows"].append((k.strip(), v.strip()))
    out = []
    for b in boxes:
        bg = _STATUS_BG.get(b["status"].split()[0] if b["status"] not in _STATUS_BG else b["status"], "#6b7280")
        rows = "".join(f"<tr><td class=mute style='white-space:nowrap;width:1%'>{e(k)}</td><td>{e(v)}</td></tr>"
                       for k, v in b["rows"])
        notes = "".join(f"<p style='margin:6px 0 0'>&rarr; {e(n)}</p>" for n in b["notes"])
        out.append(f"<div style='border:1px solid var(--line);border-left:4px solid {bg};border-radius:8px;"
                   f"padding:10px 14px;margin:8px 0;background:var(--card);color:var(--ink)'>"
                   f"<div style='display:flex;justify-content:space-between;align-items:center;gap:8px'>"
                   f"<b>{e(b['title'])}</b><span class=badge style='background:{bg}'>{e(b['status'])}</span></div>"
                   f"<div class=tbl><table style='font-size:13px'>{rows}</table></div>{notes}</div>")
    return "".join(out)


# =============================================================================
# 13. DERIVATIVES STAGE PER CANDIDATE
# =============================================================================
def analyse_candidate(cand: dict, ux: UpstoxClient, cfg: Config, now: pd.Timestamp) -> dict:
    f, side = cand["f"], cand["side"]
    u, plan = f["info"], f["plans"][side]
    res = dict(gates={}, reasons=[], deriv=None, fut=None, chain=None, expiry=None, strikes=[], best=None,
               stale=False, stamps={})
    lot = max(u["lot_size"], 1)
    try:
        fut = fetch_futures(ux, u, now)
    except UpstoxAuthError:
        raise
    except Exception as e:
        log.warning("%s futures fetch failed: %s", u["symbol"], e)
        fut = dict(available=False, spot=np.nan)
    res["fut"] = fut
    spot = fut.get("spot") if isnum(fut.get("spot")) else f["price"]
    res["stamps"]["spot"] = fut.get("spot_ts")
    res["stamps"]["futures"] = fut.get("ts")
    today = now.date()
    exit_by, safe = safe_expiries(u, plan, today, cfg)          # stock options are PHYSICALLY settled
    need_dte = (exit_by - today).days + 2
    res["exit_by"] = exit_by
    if not safe:
        res["expiry_blocked"] = True
        res["reasons"].append(f"no expiry leaves {cfg.settle_buffer_days} sessions before physical settlement "
                              f"after the planned exit ({exit_by:%d-%b})")
        return res
    square_off = dict(safe)
    exps = [e for e, _ in safe][: cfg.max_expiries]
    evals = []
    for e in exps:
        try:
            data = ux.option_chain(u["instrument_key"], e)
            ch, cspot = parse_chain(data, cfg, now, e)
        except UpstoxAuthError:
            raise
        except Exception as ex:
            log.warning("%s option chain %s failed: %s", u["symbol"], e, ex)
            continue
        if ch.empty:
            continue
        save_chain_snapshot(cfg, u["symbol"], e, ch, cspot if isnum(cspot) else spot, now)     # v5.7
        dte = (e - now.date()).days
        m = expiry_metrics(ch, cspot if isnum(cspot) else spot, lot, dte, need_dte, cfg)
        evals.append((m["score"] + (15 if m.get("liq_ok") else 0), e, ch, cspot, m))
    res["stamps"]["chain"] = now
    if not evals:
        res["reasons"].append("option chain unavailable")
        return res
    evals.sort(key=lambda x: -x[0])
    _, exp, ch, cspot, em = evals[0]
    spot = cspot if isnum(cspot) else spot
    res.update(expiry=exp, square_off_by=square_off[exp], expiry_eval=[dict(expiry=str(x[1]), **{k: r2(v) for k, v in x[4].items()}) for x in evals],
               chain=ch, spot=spot)
    # staleness: during market hours derivatives must be fresh
    if is_market_open(now):
        cands_ts = [t_ for t_ in (fut.get("ts"), fut.get("spot_ts")) if t_ is not None]
        ts = max(cands_ts) if cands_ts else None      # v6.0: freshest stamp - thin futures no longer mark a stock STALE
        if ts is None or (now - ts) > pd.Timedelta(minutes=cfg.stale_minutes):
            res["stale"] = True
    ca = chain_analytics(ch, spot)
    res["ca"] = ca
    dconf = derivative_confirmation(side, fut, ca, plan, f)
    res["deriv"] = dconf
    reg_ok = (side == "LONG" and cand["regime"]["bias"] != "BEAR") or (side == "SHORT" and cand["regime"]["bias"] != "BULL")
    comps = cand["components"]
    dirconf = 10 * min(1.0, 0.5 * comps["trend"] / 15 + 0.3 * comps["htf"] / 5 + 0.2 * (1.0 if reg_ok else 0.4))
    triggered = not plan["pending"]
    dte = (exp - now.date()).days
    ivs = iv_stats(cfg, u["symbol"], today, ca.get("atm_iv"), dte, exp)             # v5.7 CHECK 1
    strong = bool(cand["score"] >= cfg.strong_signal_score and dconf["label"] == "CONFIRMS")
    res.update(ivstats=ivs, strong_signal=strong, vol_override=strong,
               override_rule=f"score >= {cfg.strong_signal_score:g} AND derivatives CONFIRM "
                             f"(this stock: score {cand['score']:.1f}, derivatives {dconf['label']})")
    res["strikes"] = evaluate_strikes(ch, side, spot, lot, plan, f, dconf, cand["score"], dte, cfg, triggered, dirconf,
                                      now, ivs, strong)
    passed = [s for s in res["strikes"] if s["passed"]]
    res["best"] = max(passed, key=lambda s: s["score"]) if passed else None
    return res


# =============================================================================
# 14. GATES, STATES, FINAL RANKING
# =============================================================================
def finalize(cand: dict, der: Optional[dict], cfg: Config) -> dict:
    f, side = cand["f"], cand["side"]
    plan = f["plans"][side]
    g: Dict[str, bool] = {}
    why: List[str] = []
    g["data_quality"] = cand["dq"]["ok"]
    g["fno_eligible"] = f["info"]["fno_eligible"]
    tags: List[Tuple[str, str]] = []          # (key, plain-English reason) for the clear report
    g["underlying_liquidity"] = f["turnover_cr"] >= cfg.min_turnover_cr
    if not g["underlying_liquidity"]:
        why.append(f"underlying turnover Rs {f['turnover_cr']:.0f} cr < {cfg.min_turnover_cr:.0f} cr")
        tags.append(("illiquid", f"Stock trades too little (Rs {f['turnover_cr']:.0f} cr/day)"))
    st = f["structure"]
    sv = []
    if side == "LONG" and st["false_breakout"]:
        sv.append("false-breakout characteristics")
    if side == "SHORT" and st["failed_breakdown"]:
        sv.append("failed-breakdown characteristics")
    if plan["dist_to_entry_atr"] > 1.0:
        sv.append("entry trigger > 1 daily ATR away")
    g["setup_validity"] = not sv
    why += sv
    for x in sv:
        if "false-breakout" in x:
            tags.append(("failed", "Breakout failed recently (price fell back)"))
        elif "failed-breakdown" in x:
            tags.append(("failed", "Breakdown failed recently (price bounced back)"))
        else:
            tags.append(("far", "Entry price is still far away"))
    g["realistic_move"] = plan["realistic"]
    if not plan["realistic"]:
        why.append("targets need more than the expected move (T1 > 1.5x or T2 > 2.5x)")
        tags.append(("unrealistic", "Target is too far for the holding period"))
    g["risk_reward"] = plan["rr2"] >= cfg.min_rr - 1e-6
    if not g["risk_reward"]:
        why.append(f"underlying R:R to T2 {plan['rr2']:.2f} < {cfg.min_rr}")
        block = next((c_ for c_ in (plan.get("capped_by") or []) if c_ is not None), None)
        lvl = "resistance" if side == "LONG" else "support"
        extra = f" - {lvl} at {block:,.2f} is in the way" if block is not None else ""
        tags.append(("rr", f"Reward too small: R:R 1:{plan['rr2']:.2f}, need 1:{cfg.min_rr:g}{extra}"))
    wait = []
    if der is None:
        wait.append("DERIVATIVE DATA UNAVAILABLE — TRADE NOT CONFIRMED")
        tags.append(("nodata", {
            "auth_failed": "Futures/option data not checked (Upstox token rejected - get a fresh one)",
            "error": "Futures/option data could not be downloaded",
        }.get(cand.get("der_status"), "Futures/option data not checked (no Upstox token)")))
    else:
        strikes = der.get("strikes") or []
        g["option_liquidity"] = any(not any(("volume" in x or "OI" in x or "stale" in x or "lot on" in x) for x in s["gate_fail"]) for s in strikes)
        g["bid_ask_quality"] = any(not any(("spread" in x or "bid/ask" in x) for x in s["gate_fail"]) for s in strikes)
        if not strikes:
            why.append("; ".join(der.get("reasons") or ["no option strikes evaluated"]))
            g["option_liquidity"] = False
            if der.get("expiry_blocked"):
                g["settlement_safe"] = False
                tags.append(("expiry", f"No safe expiry: trade would still be open within {cfg.settle_buffer_days} "
                                       "sessions of expiry (physical settlement)"))
            else:
                tags.append(("nochain", "Option chain not available"))
        elif der.get("best") is None:
            fails = sorted({x for s in strikes for x in s["gate_fail"]})
            why.append("no strike passes option gates: " + "; ".join(fails[:4]))
            if any(s["gate_fail"] and all(is_vol_reason(x) for x in s["gate_fail"]) for s in strikes):
                g["option_value"] = False                   # v5.7: tradeable strikes exist, but premium too rich
                tags.append(("ivrich", "Options too expensive vs forecast move / IV history (checks 1-2)"))
            else:
                g["option_liquidity"] = False
            plain = []
            for x in fails:
                t = ("Option bid/ask spread too wide" if ("spread" in x or "bid/ask" in x) else
                     "Options too thinly traded" if ("volume" in x or "OI" in x or "stale" in x or "lot on" in x) else
                     "Option IV too expensive (IV percentile / vol edge)" if is_vol_reason(x) else
                     "Option IV too high (premium may collapse)" if "IV/HV" in x else
                     "Option needs too big a move to profit" if "breakeven" in x else
                     "Option reward too small after time decay" if "option R:R" in x else
                     "Option could not be priced")
                if t not in plain:
                    plain.append(t)
            tags += [("options", t) for t in plain[:3]]
        if der.get("stale"):
            wait.append("DERIVATIVE DATA STALE — TRADE NOT CONFIRMED")
            tags.append(("stale", "Option/futures data is out of date"))
        if der.get("deriv") and der["deriv"]["label"] == "CONFLICTS":
            wait.append("derivatives positioning conflicts with technical direction")
            tags.append(("conflict", "Futures/options positioning disagrees with the chart"))
    setup = plan["setup"]
    if setup in cfg.blocked_setups:
        st_ = cfg.setup_stats.get(setup, {})
        g["backtest_edge"] = False
        why.append(f"setup '{setup}' lost money in the backtest")
        tags.append(("edge", f"'{setup}' lost money in backtest ({st_.get('n', '?')} trades, "
                             f"{st_.get('avg_r', 0):+.2f}R each)"))
    sizing = kelly_size(cfg, setup, der.get("best") if der else None, max(int(f["info"]["lot_size"]), 1))   # v5.7 CHECK 3
    if sizing["status"] == "NO EDGE":
        wait.append("Kelly position size is zero (backtest shows no positive edge for this setup)")
        tags.append(("kelly", "Backtest win rate x payoff gives no edge - Kelly size 0 lots"))
    if f.get("old_data"):                                   # v5.8: never confirm a trade on yesterday's candles
        wait.append(f"price data is from {f['last_ts']:%d-%b %H:%M} - today's candles could not be downloaded")
        tags.append(("olddata", "Scored on old candles - today's data did not download (re-run)"))
    ext = (1 if side == "LONG" else -1) * f["ext_atr"]
    if ext > 3.5:
        wait.append(f"price over-extended from EMA20 (>3.5 x {f['tf_label']} ATR) — wait for pullback")
        tags.append(("stretched", "Price has run too far - wait for a " + ("pullback" if side == "LONG" else "bounce")))
    if not all(g.values()):
        state = "REJECTED"
    elif wait:
        state = "WAIT"
    elif not plan["pending"]:
        state = "TRIGGERED"
    elif plan["dist_to_entry_atr"] <= 0.6:
        state = "READY"
    else:
        state = "WAIT"
        wait.append("trigger level not yet close")
        tags.append(("far", "Entry price not reached yet"))
    best = der.get("best") if der else None
    dscore = der["deriv"]["score"] if der and der.get("deriv") else 50.0
    rs_dir = f["rs_pct"] if side == "LONG" else 100 - f["rs_pct"]
    final = 0.45 * cand["score"] + 0.10 * rs_dir + 0.15 * dscore + 0.30 * (best["score"] if best else 0)
    edge = cfg.setup_stats.get(setup)
    if edge and edge.get("n", 0) >= 20:                   # measured edge nudges the ranking (max +/-5)
        final += 10 * float(np.clip(edge["avg_r"], -0.5, 0.5))
    return dict(state=state, gates=g, reject_reasons=why, wait_reasons=wait, tags=tags, final_score=round(final, 1),
                edge=edge, sizing=sizing)


# =============================================================================
# 15. REPORT
# =============================================================================
def opt_name(sym, exp, strike, typ):
    return f"{sym} {exp:%d-%b-%Y}".upper() + f" {strike:g} {typ}"


def build_report(ctx: dict) -> str:
    L: List[str] = []
    A = L.append
    reg, now = ctx["regime"], ctx["now"]
    ranked = ctx["ranked"]
    top = next((r for r in ranked if r["final"]["state"] in ("TRIGGERED", "READY")), None)
    A(f"# SMART STOCKALPHA+ — {ctx['tf'].key} — {now:%d-%b-%Y %H:%M} IST\n")
    A(f"**Market Regime (NIFTY):** {reg.get('regime')} (trend score {reg.get('trend_score')}, "
      f"daily ATR% pctile {reg.get('atr_pct_pctile')})  \n"
      f"**Universe scanned:** {ctx['n_universe']}  |  **Passed data gate:** {ctx['n_ok']}  |  "
      f"**Directional (non-neutral):** {ctx['n_dir']}  |  **Deep-analysed:** {len(ranked)}\n")
    if not ctx["derivs_enabled"]:
        A(f"> **Derivatives stage skipped** — {ctx.get('deriv_problem') or 'no Upstox access token.'} "
          "All candidates are capped at WAIT.\n")
    for n_ in ctx.get("notes", []):
        A(f"> {n_}  ")
    if ctx.get("skipped"):
        A("\n## SKIPPED — NOT TRADEABLE NOW\n")
        for s_ in ctx["skipped"]:
            A(f"- **{s_['symbol']} ({s_['side']}, score {s_['score']:.1f})**: {s_['reason']}")
    if top is None:
        A("# NO HIGH-QUALITY F&O TRADE FOUND\n")
        A("No candidate passed every hard gate with a confirmed state. Best watch-list names are below.\n")
    else:
        L.extend(top_block(top))
    A("\n## TOP STOCK COMPARISON\n")
    A("| Rank | Stock | Side | Tech Score | RS pct | Setup | Derivative Confirmation | Best Strike | Strike Score | State | Final |")
    A("|---:|---|---|---:|---:|---|---|---|---:|---|---:|")
    for i, r in enumerate(ranked[:max(5, len(ranked))], 1):
        f, der = r["f"], r.get("der")
        best = der.get("best") if der else None
        bs = opt_name(f["symbol"], der["expiry"], best["strike"], best["type"]) if best else "—"
        dl = der["deriv"]["label"] if der and der.get("deriv") else "N/A"
        rsd = f["rs_pct"] if r["side"] == "LONG" else 100 - f["rs_pct"]
        A(f"| {i} | {f['symbol']} | {r['side']} | {r['score']:.1f} | {rsd:.0f} | {f['plans'][r['side']]['setup']} | "
          f"{dl} | {bs} | {fmt(best['score'], 1) if best else '—'} | {r['final']['state']} | {r['final']['final_score']:.1f} |")
    if ranked:
        A("\n## OPTION-BUYER CHECKS — ALL CANDIDATES (v5.7)\n")
        A("| Stock | Side | State | ATM IV % | IV pctile | IV days | IVP check | Strike | Fcst vol % | Vol edge | Edge check | "
          "Win % | b | Full Kelly % | Risk % | 1-lot risk % | Lots | Kelly |")
        A("|---|---|---|---:|---:|---:|---|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---|")
        for r in ranked:
            x = buyer_checks_row(r)
            A(f"| {x['symbol']} | {x['side']} | {x['state']} | {fmt(x['atm_iv'], 1)} | {fmt(x['iv_percentile'], 0)} | "
              f"{x['iv_history_days'] or 0} | {x['ivp_status']} | {x['edge_strike'] or '—'} | {fmt(x['forecast_vol'], 1)} | "
              f"{fmt(x['vol_edge_pct'], 0)}% | {x['edge_status']} | {fmt(x['win_rate'], 0)} | {fmt(x['payoff_b'])} | "
              f"{fmt(x['full_kelly_pct'])} | {fmt(x['risk_pct'])} | {fmt(x['one_lot_risk_pct'])} | {x['lots']} | {x['kelly_status']} |")
        for r in ranked:
            A(f"\n### {r['f']['symbol']} ({r['side']}, {r['final']['state']})\n")
            A("```\n" + "\n".join(buyer_checks_lines(r)) + "\n```")
    L.extend(leaders_md(ctx.get("leaders", [])))
    rej = [r for r in ranked if r["final"]["state"] in ("REJECTED", "WAIT")]
    if rej:
        A("\n## REJECTIONS / WAIT REASONS\n")
        for r in rej:
            msgs = r["final"]["reject_reasons"] + r["final"]["wait_reasons"]
            A(f"- **{r['f']['symbol']} ({r['side']}, {r['final']['state']})**: " + "; ".join(msgs))
    A("\n## DATA TIMESTAMPS\n")
    st = ctx["stamps"]
    A(f"**Historical Data Through:** {st.get('hist')}  \n**Latest Confirmed Candle ({ctx['tf'].label}):** {st.get('candle')}  \n"
      f"**Spot Price Timestamp:** {st.get('spot')}  \n**Futures Data Timestamp:** {st.get('futures')}  \n"
      f"**Option Chain Timestamp:** {st.get('chain')}")
    if top and top.get("der", {}).get("stale"):
        A("\n**DERIVATIVE DATA STALE — TRADE NOT CONFIRMED**")
    if not is_market_open(now):
        A("\n_Market is closed: live quantities (volume, bid/ask, ΔOI) reflect the last session._")
    A("\n---\n_Model output for research only — not investment advice. Option estimates assume the underlying "
      "reaches each level within the estimated sessions with IV unchanged; real premiums will differ._")
    return "\n".join(L)


def top_block(r: dict) -> List[str]:
    f, side, der = r["f"], r["side"], r["der"]
    p = f["plans"][side]
    best, fut, dc = der["best"], der["fut"], der["deriv"]
    op = best["plan"]
    exp = der["expiry"]
    conf = "HIGH" if r["final"]["final_score"] >= 70 else "MEDIUM" if r["final"]["final_score"] >= 58 else "LOW"
    L = ["## TOP OPPORTUNITY\n",
         f"**Stock:** {f['symbol']}  \n**Direction:** {side}  \n**Spot Price:** {fmt(der.get('spot'))}  \n"
         f"**Technical Score:** {r['score']:.1f}/100  \n**Derivative Confirmation:** {dc['label']} ({dc['score']:.0f}/100)  \n"
         f"**Setup:** {p['setup']}  \n**Market Regime:** {r['regime']['regime']}  \n**Confidence:** {conf}  \n"
         f"**State:** {r['final']['state']}\n",
         "### UNDERLYING TRADE\n",
         f"**Entry:** {fmt(p['entry'])} ({p['entry_type']})  \n**Stop Loss:** {fmt(p['stop'])}  \n"
         f"**T1:** {fmt(p['t1'])}  \n**T2:** {fmt(p['t2'])}  \n**T3:** {fmt(p['t3'])}  \n"
         f"**Risk/Reward:** 1:{p['rr1']:.2f} / 1:{p['rr2']:.2f} / 1:{p['rr3']:.2f}  \n"
         f"**Expected Holding Period:** ~{p['hold_days']} sessions (est.)  \n" + vol_report_md(f, p),
         "## SELECTED OPTION\n",
         f"**Option:** `{opt_name(f['symbol'], exp, best['strike'], best['type'])}`\n",
         f"**Expiry:** {exp:%d-%b-%Y} ({(exp - now_ist().date()).days} DTE)  \n**Strike:** {best['strike']:g}  \n"
         f"**Type:** {best['type']}  \n**Option LTP:** {fmt(best['ltp'])}  \n**Bid:** {fmt(best['bid'])}  \n"
         f"**Ask:** {fmt(best['ask'])}  \n**Spread %:** {fmt(best['spread_pct'])}  \n"
         f"**Volume:** {fmt(best['volume'], 0)} ({best['vol_lots']:.0f} lots)  \n**OI:** {fmt(best['oi'], 0)} ({best['oi_lots']:.0f} lots)  \n"
         f"**Change OI:** {fmt(best['chg_oi'], 0)}  \n**IV:** {fmt(best['iv'])}%  \n**Delta:** {fmt(best['delta'], 3)}  \n"
         f"**Gamma:** {fmt(best['gamma'], 5)}  \n**Theta:** {fmt(best['theta'])}  \n**Vega:** {fmt(best['vega'])}  \n"
         f"**Option Score:** {best['score']:.1f}/100\n",
         "### OPTION TRADE PLAN\n",
         f"**Entry Premium:** {fmt(op['entry'])}  \n**Stop Premium:** {fmt(op['stop'])}  \n"
         f"**T1 Premium:** {fmt(op['t1'])}  \n**T2 Premium:** {fmt(op['t2'])} (if IV −3 pts: {fmt(op['t2_iv_minus3'])})  \n"
         f"**T3 Premium:** {fmt(op['t3'])}  \n**Option R:R (to T2):** 1:{fmt(op['rr'])}  \n"
         f"**Underlying Entry:** {fmt(p['entry'])}  \n**Underlying Invalidation:** {fmt(p['stop'])}\n",
         "### OPTION-BUYER CHECKS (v5.7)\n", "```\n" + "\n".join(buyer_checks_lines(r)) + "\n```\n",
         "### HOW TO EXIT\n", "\n".join(f"- {x}" for x in r.get("exit_plan", [])) + "\n",
         "_Premium levels are Black-Scholes reprices at the underlying levels after the estimated sessions "
         "(theta included, IV held constant). They move with IV and timing._\n",
         "## WHY THIS STOCK?\n"]
    L += [f"- {x}" for x in why_stock(r)]
    L.append("\n## WHY THIS STRIKE?\n")
    L += [f"- {x}" for x in why_strike(best, der["strikes"])]
    L.append("\n## STRIKE COMPARISON\n")
    L.append("| Strike | Type | Moneyness | LTP | Delta | IV | OI (lots) | Vol (lots) | Spread % | Theta | Score | Decision |")
    L.append("|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|")
    for s in sorted(der["strikes"], key=lambda x: x["strike"]):
        dec = "SELECTED" if s is best else ("Rejected: " + s["gate_fail"][0] if s["gate_fail"] else "Lower score")
        L.append(f"| {s['strike']:g} | {s['type']} | {s['moneyness']} | {fmt(s['ltp'])} | {fmt(s['delta'], 2)} | "
                 f"{fmt(s['iv'], 1)} | {s['oi_lots']:.0f} | {s['vol_lots']:.0f} | {fmt(s['spread_pct'])} | "
                 f"{fmt(s['theta'])} | {s['score']:.1f} | {dec} |")
    ca = der.get("ca") or {}
    L.append("\n## DERIVATIVES SNAPSHOT\n")
    if fut.get("available"):
        L.append(f"Futures {fmt(fut['price'])} | OI {fmt(fut['oi'], 0)} (Δ {fmt(fut['chg_oi'], 0)}) | "
                 f"basis {fmt(fut['basis_pct'])}% | {fut['buildup']} | rollover {pct(fut.get('rollover'), 1)}  ")
    L.append(f"PCR OI {fmt(ca.get('pcr_oi'))} | PCR Vol {fmt(ca.get('pcr_vol'))} | PCR ΔOI {fmt(ca.get('pcr_chg_oi'))} | "
             f"Max Pain {fmt(ca.get('max_pain'), 0)} | ATM IV {fmt(ca.get('atm_iv'), 1)}% | Skew {fmt(ca.get('iv_skew'), 1)}  ")
    L.append(f"Call wall {fmt(ca.get('call_wall'), 0)} | Put wall {fmt(ca.get('put_wall'), 0)} | "
             f"Option resistances {ca.get('resistances')} | Option supports {ca.get('supports')}")
    L += [f"- {n}" for n in dc["notes"]]
    return L


def why_stock(r) -> List[str]:
    f, side, c = r["f"], r["side"], r["components"]
    out = []
    if c["trend"] >= 11:
        lbl = f["structure"]["label"]
        lbl = "" if lbl == "Mixed" else f"{lbl}; "
        out.append(f"Strong {f['tf_label']} trend structure ({lbl}{' / '.join(f['tf_names'])}: "
                   f"{' / '.join(f['tf_state'])})")
    rsd = f["rs_pct"] if side == "LONG" else 100 - f["rs_pct"]
    if rsd >= 70:
        out.append(f"Relative strength in the {rsd:.0f}th percentile of F&O stocks "
                   f"(20D vs NIFTY {pct(f['rs_20d'])}, vs sector {pct(f.get('sec_rs_20d'))})")
    pat = f["plans"][side]["pattern"]
    if pat:
        out.append(f"{pat['name']} — {pat['status']} (quality {pat['quality']:.0f}, volume confirmed: {pat['volume_confirmed']})")
    if c["volume"] >= 6:
        out.append(f"Volume participation: RVOL {f['rvol']:.2f}, up/down volume ratio {f['updown_ratio']:.2f}")
    if c["htf"] >= 3.5:
        out.append(f"{f['tf_names'][1]} and {f['tf_names'][2]} structure confirm the {f['tf_label']} direction")
    if c["adx_dmi"] >= 7:
        out.append(f"Directional strength: ADX {f['adx']:.1f}, +DI {f['pdi']:.1f} / −DI {f['mdi']:.1f}")
    dc = (r.get("der") or {}).get("deriv")
    if dc and dc["label"] == "CONFIRMS":
        out.append("Derivatives confirm: " + "; ".join(dc["notes"][:2]))
    return out[:5] or ["Composite score leader among gate survivors"]


def why_strike(best, strikes) -> List[str]:
    out = [f"Delta {abs(nz(best['delta'])):.2f} gives solid directional participation",
           f"Spread {fmt(best['spread_pct'])}% with {best['vol_lots']:.0f} lots traded and {best['oi_lots']:.0f} lots OI"]
    if isnum(best["iv_hv"]):
        out.append(f"IV {best['iv']:.1f}% vs forecast realised {best['iv'] / best['iv_hv']:.1f}% (IV/HV {best['iv_hv']:.2f}, "
                   f"vol edge {nz(best.get('vol_edge')) * 100:+.1f}%)")
    out.append(f"Theta {fmt(best['theta'])}/day = {best['theta_pct']:.2f}% of premium")
    if best["plan"]:
        out.append(f"Breakeven at expiry {fmt(best['plan']['breakeven'])}; modelled option R:R 1:{fmt(best['plan']['rr'])}")
    others = [s for s in strikes if s is not best and s.get("passed")]   # v5.7: only strikes that passed
    if others:
        out.append(f"Highest score of the {len(others) + 1} strikes that passed every check ({best['score']:.1f} vs next "
                   f"{max(s['score'] for s in others):.1f})")
    return out



# =============================================================================
# 15b. CLEAR REPORT  (console dashboard + report.txt + report.html)
# =============================================================================
REGIME_WORDS = {
    "STRONG_BULL": ("Strong uptrend", "Buy-call (long) setups are favoured"),
    "BULL": ("Uptrend", "Buy-call (long) setups are favoured"),
    "SIDEWAYS": ("Sideways / range-bound", "Neither side is favoured - be selective"),
    "BEAR": ("Downtrend", "Buy-put (short) setups are favoured"),
    "STRONG_BEAR": ("Strong downtrend", "Buy-put (short) setups are favoured; longs are penalised"),
    "HIGH_VOLATILITY": ("Very volatile", "Both sides penalised - use smaller size"),
    "UNKNOWN": ("Unknown (NIFTY data missing)", "Regime filter not applied"),
}
STATE_WORDS = {
    "TRIGGERED": "Entry condition met - trade is live",
    "READY": "All checks passed - waiting for the entry price",
    "WAIT": "Good chart setup, but something still needs to confirm",
    "REJECTED": "Failed a safety check - do not trade",
}
MAIN_REASON = {
    "nodata": "futures/option data was not checked (add your Upstox token)",
    "stale": "option data was out of date",
    "conflict": "futures/options positioning disagreed with the charts",
    "stretched": "prices have already run too far - wait for a pullback/bounce",
    "rr": "the reward was too small for the risk",
    "options": "the option contracts failed liquidity/pricing checks",
    "far": "entry prices have not been reached yet",
    "failed": "recent breakouts/breakdowns failed",
    "unrealistic": "targets are too far for the holding period",
    "illiquid": "the stocks trade too little",
    "nochain": "option chains were unavailable",
    "edge": "their setups lost money in the backtest",
    "expiry": "no option expiry left enough time before physical settlement",
    "ivrich": "options were too expensive vs the forecast move / their IV history",
    "kelly": "the backtest showed no positive edge (Kelly size 0)",
    "olddata": "today's candles did not download, so the scan used old data (re-run)",
}


def side_words(side: str) -> str:
    return "BUY CALL (bullish)" if side == "LONG" else "BUY PUT (bearish)"


def build_view(ctx: dict) -> dict:
    """Collects everything the clear report needs into one plain dictionary."""
    ranked, reg = ctx["ranked"], ctx["regime"]
    top = next((r for r in ranked if r["final"]["state"] in ("TRIGGERED", "READY")), None)
    rows = []
    for i, r in enumerate(ranked, 1):
        f, side = r["f"], r["side"]
        p, der = f["plans"][side], r.get("der")
        best = der.get("best") if der else None
        rows.append(dict(
            rank=i, symbol=f["symbol"], side=side, price=f["price"], score=r["score"],
            rs=f["rs_pct"] if side == "LONG" else 100 - f["rs_pct"], setup=p["setup"],
            entry=p["entry"], stop=p["stop"], t1=p["t1"], t2=p["t2"], rr=p["rr2"],
            option=opt_name(f["symbol"], der["expiry"], best["strike"], best["type"]) if best else None,
            option_short=f"{best['strike']:g} {best['type']} ({der['expiry']:%d-%b})" if best else None,
            state=r["final"]["state"], tags=[t for _, t in r["final"].get("tags", [])],
            edge=r["final"].get("edge"),
            keys=[k for k, _ in r["final"].get("tags", [])]))
    if top:
        f = top["f"]
        verdict = ("TRADE FOUND", f"{f['symbol']}  ->  {side_words(top['side'])}  ({top['final']['state']})")
        sub = STATE_WORDS[top["final"]["state"]]
    elif not ranked and ctx.get("skipped"):
        verdict = ("NO TRADE TODAY", "Every stock that passed the chart filters is untradeable right now.")
        sub = "They are in the F&O ban period or have results/events inside the holding window (see SKIPPED)."
    elif not ranked:
        verdict = ("NO TRADE TODAY", "No stock reached the minimum technical score.")
        sub = "The market has no clean setups right now - that is a valid result."
    else:
        keys = [k for row in rows for k in dict.fromkeys(row["keys"])]
        main = max(set(keys), key=keys.count) if keys else None
        verdict = ("NO TRADE TODAY", f"None of the {len(rows)} shortlisted stocks passed every check.")
        sub = f"Main reason: {MAIN_REASON.get(main, 'see the reasons below')}." if main else ""
    words = REGIME_WORDS.get(reg.get("regime", "UNKNOWN"), REGIME_WORDS["UNKNOWN"])
    cfg_ = ctx.get("cfg")
    cal = cfg_.calibration if cfg_ else None
    if cal and cal.get("applied"):
        rules = (f"calibrated by backtest ({pd.Timestamp(cal['generated']):%d-%b-%Y}): min score {cfg_.min_tech_score:g}, "
                 f"exit: {EXIT_WORDS[cfg_.exit_scheme]}"
                 + (f", blocked: {', '.join(cfg_.blocked_setups)}" if cfg_.blocked_setups else ""))
    elif cal:
        rules = "defaults (saved backtest calibration was not validated / too old)"
    else:
        rules = f"defaults - run  --backtest  on {ctx['tf'].key} to measure and calibrate"
    return dict(now=ctx["now"], tf=ctx["tf"], plan=ctx["plan"], rules=rules, verdict=verdict, sub=sub, regime=reg.get("regime"), regime_words=words,
                funnel=(ctx["n_universe"], ctx["n_ok"], ctx["n_dir"], len(ranked)),
                derivs=ctx["derivs_enabled"], rows=rows, top=top, stamps=ctx["stamps"], ranked=ranked,
                skipped=ctx.get("skipped", []), notes=ctx.get("notes", []),
                deriv_problem=ctx.get("deriv_problem"), leaders=ctx.get("leaders", []),
                paper_rows=ctx.get("paper_rows", []), paper_note=ctx.get("paper_note"))


class Style:
    CODES = {"bold": "1", "dim": "2", "red": "31", "green": "32", "yellow": "33", "blue": "34",
             "magenta": "35", "cyan": "36"}
    STATE = {"TRIGGERED": "green", "READY": "cyan", "WAIT": "yellow", "REJECTED": "red"}

    def __init__(self, on: bool):
        self.on = on

    def __call__(self, text: str, *styles: str) -> str:
        if not self.on or not styles:
            return text
        return "\033[" + ";".join(self.CODES[x] for x in styles) + "m" + text + "\033[0m"


def _num(x, n=2):
    return "-" if not isnum(x) else f"{float(x):,.{n}f}"


def _table(headers: List[str], rows: List[List[str]], align: str, colors=None, st: Style = None) -> List[str]:
    """Plain aligned text table. colors[i][j] = style name applied AFTER padding."""
    widths = [max(len(h), *(len(r[j]) for r in rows)) if rows else len(h) for j, h in enumerate(headers)]

    def pad(text, j):
        return text.rjust(widths[j]) if align[j] == "r" else text.ljust(widths[j])

    out = ["  " + "  ".join(pad(h, j) for j, h in enumerate(headers))]
    out.append("  " + "  ".join("-" * w for w in widths))
    for i, r in enumerate(rows):
        cells = []
        for j, c in enumerate(r):
            cell = pad(c, j)
            if st and colors and colors[i][j]:
                cell = st(cell, *colors[i][j].split("+"))
            cells.append(cell)
        out.append("  " + "  ".join(cells))
    return out


def render_text(v: dict, st: Style) -> str:
    W = 100
    L: List[str] = []
    A = L.append
    A(st("=" * W, "bold"))
    A(st(f"  SMART STOCKALPHA+   |   F&O scan   |   timeframe {v['tf'].key}   |   {v['now']:%d-%b-%Y %H:%M} IST", "bold"))
    A(st("=" * W, "bold"))
    A("")
    head, line = v["verdict"]
    A("  RESULT : " + st(head, "bold", "green" if head == "TRADE FOUND" else "yellow"))
    A("           " + st(line, "bold"))
    if v["sub"]:
        A("           " + v["sub"])
    A("")
    rw = v["regime_words"]
    rc = "green" if "BULL" in str(v["regime"]) else "red" if "BEAR" in str(v["regime"]) else "yellow"
    A("  MARKET : NIFTY is in a " + st(rw[0].upper(), "bold", rc))
    A("           " + rw[1])
    n = v["funnel"]
    A(f"  SCAN   : {n[0]} stocks  ->  {n[1]} with clean data  ->  {n[2]} with a clear direction  ->  {n[3]} shortlisted")
    pl = v["plan"]
    A(f"  DATA   : {pl['bars']} x {v['tf'].label} candles per stock (~{pl['days']} days)"
      + (f" + {pl['context_bars']} daily candles for 52-week levels & daily/weekly trend" if v["tf"].intraday else ""))
    A(f"  RULES  : {v['rules']}")
    if not v["derivs"]:
        A("  NOTE   : " + st(v.get("deriv_problem") or "No Upstox token - futures/option checks were skipped.", "yellow"))
    for n_ in v.get("notes", []):
        warn = "could NOT" in n_ or "not meaningful" in n_ or "older" in n_
        A("  CHECK  : " + (st(n_, "yellow") if warn else n_))
    A("")
    if v["top"]:
        L.extend(render_top_text(v["top"], st, W))
    A(st("-" * W, "dim"))
    A(st("  WATCHLIST", "bold") + "   (best first  |  Score = chart quality out of 100  |  "
      "Rel.Str = rank vs all F&O stocks for that side, 100 = best)")
    A(st("-" * W, "dim"))
    if not v["rows"]:
        A("  (empty)")
    else:
        hdr = ["#", "Stock", "Action", "Score", "Rel.Str", "Setup", "Price", "Entry", "Stop", "Target", "R:R",
               "Backtest", "Status"]
        rows, cols = [], []
        for r in v["rows"]:
            act = "BUY CALL" if r["side"] == "LONG" else "BUY PUT"
            rows.append([str(r["rank"]), r["symbol"], act, f"{r['score']:.0f}", f"{r['rs']:.0f}",
                         r["setup"][:36], _num(r["price"]), _num(r["entry"]), _num(r["stop"]), _num(r["t2"]),
                         f"1:{r['rr']:.1f}", _edge_txt(r["edge"]), r["state"]])
            cols.append([None, "bold", "green" if r["side"] == "LONG" else "red", None, None, None, None, None,
                         None, None, None if r["rr"] >= 1.995 else "red", _edge_col(r["edge"]),
                         Style.STATE[r["state"]] + "+bold"])
        L.extend(_table(hdr, rows, "rllrrlrrrrrrl", cols, st))
        A("")
        A(st("  WHY NOT TRADED YET", "bold"))
        for r in v["rows"]:
            if r["state"] in ("TRIGGERED", "READY"):
                continue
            tags = r["tags"] or ["Lower overall score"]
            A(f"  {r['rank']:>2}. " + st(f"{r['symbol']:<12}", "bold") + " " + tags[0])
            for t in tags[1:]:
                A(" " * 19 + t)
        if v.get("ranked"):
            A("")
            A(st("  OPTION-BUYER CHECKS - ALL CANDIDATES", "bold") + "   (IVP = IV percentile vs own history | "
              "Edge = (forecast vol - IV)/IV | Lots = fractional Kelly)")
            L.extend(buyer_table_text(v["ranked"], st))
            A("    Details for every stock: report_detailed.md / buyer_checks.csv")
        if any(r["option"] and r["state"] != "REJECTED" for r in v["rows"]):
            A("")
            A(st("  BEST OPTION PER STOCK", "bold"))
            for r in v["rows"]:
                if r["option"] and r["state"] != "REJECTED":
                    A(f"  {r['rank']:>2}. {r['symbol']:<12} {r['option']}")
    L.extend(leaders_text(v.get("leaders", []), st))
    L.extend(paper_text(v.get("paper_rows", []), st, v.get("paper_note")))
    if v.get("skipped"):
        A("")
        A(st("  SKIPPED - NOT TRADEABLE NOW", "bold") + "   (good charts, but blocked by ban list / upcoming events / no safe option expiry)")
        for s_ in v["skipped"]:
            act = "BUY CALL" if s_["side"] == "LONG" else "BUY PUT"
            sym_ = f"{s_['symbol']:<12}"
            A(f"      {st(sym_, 'bold')} {act:<9} score {s_['score']:.0f}   {s_['reason']}")
    A("")
    A(st("-" * W, "dim"))
    A(st("  STATUS GUIDE", "bold"))
    for k in ("TRIGGERED", "READY", "WAIT", "REJECTED"):
        A("  " + st(f"{k:<11}", Style.STATE[k], "bold") + STATE_WORDS[k])
    A("  Entry/Stop/Target are UNDERLYING (stock) prices. Target = T2. R:R = reward / risk to T2 (minimum 1:2).")
    A("  Backtest = how this setup did historically on this timeframe: win rate and average result per trade in R.")
    s_ = v["stamps"]
    A("")
    A(st("  DATA TIME", "bold") + f"   Price data up to: {_ts(s_.get('candle') or s_.get('hist'))} (last closed candle)   |   "
      f"Option chain: {_ts(s_.get('chain'))}")
    A(st("  Research tool only - not investment advice. Option prices are estimates.", "dim"))
    A(st("=" * W, "bold"))
    return "\n".join(L)


def _edge_txt(e) -> str:
    if not e or not e.get("n"):
        return "-"
    return f"{nz(e['win_rate']):.0f}% {nz(e['avg_r']):+.2f}R"


def _edge_col(e):
    if not e or not e.get("n"):
        return None
    return "green" if nz(e["avg_r"]) > 0 else "red"


def _ts(x) -> str:
    if x in (None, "None", ""):
        return "not fetched"
    try:
        return f"{pd.Timestamp(x):%d-%b %H:%M}"
    except Exception:
        return str(x)


def render_top_text(r: dict, st: Style, W: int) -> List[str]:
    f, side, der = r["f"], r["side"], r["der"]
    p, best = f["plans"][side], der["best"]
    op, exp = best["plan"], der["expiry"]
    col = "green" if side == "LONG" else "red"
    L = [st("#" * W, col), st(f"  BEST TRADE:  {f['symbol']}   ->   {side_words(side)}", "bold", col) +
         "      Status: " + st(r["final"]["state"], "bold", Style.STATE[r["final"]["state"]]),
         st("#" * W, col), ""]
    A = L.append
    A(st("  WHAT TO BUY", "bold"))
    A(f"    {st(opt_name(f['symbol'], exp, best['strike'], best['type']), 'bold')}   "
      f"(expiry in {(exp - now_ist().date()).days} days, lot size {f['info']['lot_size']})")
    A(f"    Option price {_num(best['ltp'])}   bid {_num(best['bid'])} / ask {_num(best['ask'])}   "
      f"spread {_num(best['spread_pct'])}%   option score {best['score']:.0f}/100")
    A("")
    A(st("  OPTION PLAN (premium)", "bold"))
    L.extend(_table(["Buy at", "Stop loss", "Target 1", "Target 2", "Target 3", "R:R"],
                    [[_num(op["entry"]), _num(op["stop"]), _num(op["t1"]), _num(op["t2"]), _num(op["t3"]),
                      f"1:{_num(op['rr'])}"]], "rrrrrr", [["bold", "red", "green", "green", "green", None]], st))
    A(f"    Money per lot: risk ~ Rs {(op['entry'] - op['stop']) * f['info']['lot_size']:,.0f}   |   "
      f"gain at T2 ~ Rs {(op['t2'] - op['entry']) * f['info']['lot_size']:,.0f}")
    A("")
    A(st("  STOCK LEVELS (exit the option if the stock hits the stop)", "bold"))
    L.extend(_table(["Stock now", "Entry", "Stop loss", "Target 1", "Target 2", "Target 3", "R:R", "Hold"],
                    [[_num(der.get("spot")), _num(p["entry"]), _num(p["stop"]), _num(p["t1"]), _num(p["t2"]),
                      _num(p["t3"]), f"1:{p['rr2']:.1f}", f"~{p['hold_days']} days"]],
                    "rrrrrrrr", [[None, "bold", "red", "green", "green", "green", None, None]], st))
    A(f"    Entry rule: {p['entry_type']}")
    if vol_report_text(f, p):
        A(vol_report_text(f, p))
    A("")
    A(st("  OPTION-BUYER CHECKS (v5.7)", "bold") + "   - verify the data each check used")
    L.extend("    " + x for x in buyer_checks_lines(r))
    k_ = (r["final"].get("sizing") or {})
    A("    " + st(f">> SIZE: buy {k_.get('lots', 0)} lot(s) - risking Rs {nz(k_.get('capital_at_risk')):,.0f}", "bold"))
    A("")
    A(st("  HOW TO EXIT", "bold"))
    L.extend("    - " + x for x in r.get("exit_plan", []))
    ed = r["final"].get("edge")
    if ed and ed.get("n"):
        A(f"    Backtest of '{p['setup']}': {ed['n']} trades, {nz(ed['win_rate']):.0f}% winners, "
          f"{nz(ed['avg_r']):+.2f}R average")
    A("")
    A(st("  WHY THIS STOCK", "bold"))
    L.extend("    - " + x for x in why_stock(r))
    A("")
    A(st("  WHY THIS STRIKE", "bold"))
    L.extend("    - " + x for x in why_strike(best, der["strikes"]))
    A("")
    A(st("  STRIKES COMPARED", "bold"))
    rows, cols = [], []
    for s_ in sorted(der["strikes"], key=lambda x: x["strike"]):
        pick = s_ is best
        dec = "<< SELECTED" if pick else (s_["gate_fail"][0] if s_["gate_fail"] else "lower score")
        rows.append([f"{s_['strike']:g} {s_['type']}", s_["moneyness"], _num(s_["ltp"]), _num(s_["delta"]),
                     _num(s_["iv"], 1), f"{s_['oi_lots']:.0f}", f"{s_['vol_lots']:.0f}", _num(s_["spread_pct"]),
                     _num(s_["theta"]), f"{s_['score']:.0f}", dec[:38]])
        cols.append(["bold" if pick else None] + [None] * 9 + ["green+bold" if pick else "dim"])
    L.extend(_table(["Strike", "Type", "Price", "Delta", "IV%", "OI lots", "Vol lots", "Spread%", "Theta",
                     "Score", "Decision"], rows, "rlrrrrrrrrl", cols, st))
    ca, fut, dc = der.get("ca") or {}, der.get("fut") or {}, der["deriv"]
    A("")
    A(st("  FUTURES & OPTIONS POSITIONING", "bold") + f"   ->  {dc['label']}")
    if fut.get("available"):
        A(f"    Futures: {fut['buildup']}  (price {pct(fut.get('price_chg_pct'))}, OI {pct(fut.get('chg_oi_pct'))})")
    A(f"    Put/Call ratio (OI) {_num(ca.get('pcr_oi'))}   |   Biggest call OI (resistance) {_num(ca.get('call_wall'), 0)}"
      f"   |   Biggest put OI (support) {_num(ca.get('put_wall'), 0)}   |   Max pain {_num(ca.get('max_pain'), 0)}")
    L.extend("    - " + n for n in dc["notes"] if not n.startswith("Futures:"))
    A("")
    return L


def render_top_html(r: dict) -> str:
    e = html.escape
    f, side, der = r["f"], r["side"], r["der"]
    p, best = f["plans"][side], der["best"]
    op, exp, lot = best["plan"], der["expiry"], f["info"]["lot_size"]
    col = "#16a34a" if side == "LONG" else "#dc2626"
    badge = {"TRIGGERED": "#16a34a", "READY": "#0891b2", "WAIT": "#d97706", "REJECTED": "#dc2626"}
    st_ = r["final"]["state"]

    def cells(vals, cls):
        return "".join(f"<td class='n {c}'>{e(v_)}</td>" for v_, c in zip(vals, cls))

    strikes = []
    for s_ in sorted(der["strikes"], key=lambda x: x["strike"]):
        pick = s_ is best
        dec = "SELECTED" if pick else (s_["gate_fail"][0] if s_["gate_fail"] else "lower score")
        strikes.append(
            f"<tr class='{'pick' if pick else ''}'><td class=nw><b>{s_['strike']:g} {s_['type']}</b></td><td>{s_['moneyness']}</td>"
            f"<td class=n>{_num(s_['ltp'])}</td><td class=n>{_num(s_['delta'])}</td><td class=n>{_num(s_['iv'], 1)}</td>"
            f"<td class=n>{s_['oi_lots']:.0f}</td><td class=n>{s_['vol_lots']:.0f}</td><td class=n>{_num(s_['spread_pct'])}</td>"
            f"<td class=n>{_num(s_['theta'])}</td><td class=n><b>{s_['score']:.0f}</b></td>"
            f"<td class='{'up' if pick else 'why'}'>{e(dec)}</td></tr>")
    ca, fut, dc = der.get("ca") or {}, der.get("fut") or {}, der["deriv"]
    fut_line = (f"<p><b>Futures:</b> {e(fut['buildup'])} (price {e(pct(fut.get('price_chg_pct')))}, "
                f"OI {e(pct(fut.get('chg_oi_pct')))})</p>") if fut.get("available") else ""
    return f"""
<div class=card style="border:2px solid {col}">
 <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px">
  <div><div class=k>Best trade</div><div style="font-size:26px;font-weight:800">{e(f['symbol'])}
   <span style="color:{col}">&rarr; {e(side_words(side))}</span></div></div>
  <span class=badge style="background:{badge[st_]};font-size:14px;padding:4px 12px">{st_}</span>
 </div>
 <div class=buy>Buy <b>{e(opt_name(f['symbol'], exp, best['strike'], best['type']))}</b>
  <span class=mute>&nbsp;&middot; expiry in {(exp - now_ist().date()).days} days &middot; lot size {lot}
  &middot; option score {best['score']:.0f}/100</span>
  &nbsp;<span class=badge style="background:{'#16a34a' if (r['final'].get('sizing') or {}).get('lots', 0) > 0 else '#d97706'}">
  SIZE: {(r['final'].get('sizing') or {}).get('lots', 0)} lot(s) - see check 3</span></div>
 <div>
  <div><h2>Option plan (premium)</h2><div class=tbl><table>
   <tr><th class=n>Buy at</th><th class=n>Stop loss</th><th class=n>Target 1</th><th class=n>Target 2</th><th class=n>Target 3</th><th class=n>R:R</th></tr>
   <tr>{cells([_num(op['entry']), _num(op['stop']), _num(op['t1']), _num(op['t2']), _num(op['t3']), '1:' + _num(op['rr'])],
              ['big', 'dn', 'up', 'up', 'up', ''])}</tr></table></div>
   <p class=mute>Per lot: risk about Rs {(op['entry'] - op['stop']) * lot:,.0f} &middot; gain at Target 2 about
   Rs {(op['t2'] - op['entry']) * lot:,.0f}. Bid {_num(best['bid'])} / Ask {_num(best['ask'])}, spread {_num(best['spread_pct'])}%.</p></div>
  <div><h2>Stock levels (exit if the stock hits the stop)</h2><div class=tbl><table>
   <tr><th class=n>Stock now</th><th class=n>Entry</th><th class=n>Stop</th><th class=n>T1</th><th class=n>T2</th><th class=n>T3</th><th class=n>R:R</th><th class=n>Hold</th></tr>
   <tr>{cells([_num(der.get('spot')), _num(p['entry']), _num(p['stop']), _num(p['t1']), _num(p['t2']), _num(p['t3']),
               f"1:{p['rr2']:.1f}", f"~{p['hold_days']} days"], ['', 'big', 'dn', 'up', 'up', 'up', '', ''])}</tr></table></div>
   <p class=mute>Entry rule: {e(p['entry_type'])}</p></div>
 </div>
 <h2>Option-buyer checks (v5.7)</h2>{buyer_checks_html(r)}
 <h2>How to exit</h2><ul class=dots>{''.join(f'<li>{e(x)}</li>' for x in r.get('exit_plan', []))}</ul>
 {_edge_html(r)}
 <div class=grid2>
  <div><h2>Why this stock</h2><ul class=dots>{''.join(f'<li>{e(x)}</li>' for x in why_stock(r))}</ul></div>
  <div><h2>Why this strike</h2><ul class=dots>{''.join(f'<li>{e(x)}</li>' for x in why_strike(best, der['strikes']))}</ul></div>
 </div>
 <h2>Strikes compared</h2><div class=tbl><table>
  <tr><th>Strike</th><th>Type</th><th class=n>Price</th><th class=n>Delta</th><th class=n>IV%</th><th class=n>OI lots</th>
  <th class=n>Vol lots</th><th class=n>Spread%</th><th class=n>Theta</th><th class=n>Score</th><th>Decision</th></tr>
  {''.join(strikes)}</table></div>
 <h2>Futures &amp; options positioning &rarr; {e(dc['label'])}</h2>{fut_line}
 <p>Put/Call ratio (OI) <b>{_num(ca.get('pcr_oi'))}</b> &middot; Biggest call OI (resistance) <b>{_num(ca.get('call_wall'), 0)}</b>
  &middot; Biggest put OI (support) <b>{_num(ca.get('put_wall'), 0)}</b> &middot; Max pain <b>{_num(ca.get('max_pain'), 0)}</b></p>
 <ul class=dots>{''.join(f'<li>{e(n)}</li>' for n in dc['notes'] if not n.startswith('Futures:'))}</ul>
</div>"""


def _edge_html(r: dict) -> str:
    ed = r["final"].get("edge")
    if not ed or not ed.get("n"):
        return ""
    p = r["f"]["plans"][r["side"]]
    return (f"<p class=mute>Backtest of '{html.escape(p['setup'])}': {ed['n']} trades, "
            f"{nz(ed['win_rate']):.0f}% winners, {nz(ed['avg_r']):+.2f}R average per trade.</p>")


def render_html(v: dict) -> str:
    e = html.escape
    badge = {"TRIGGERED": "#16a34a", "READY": "#0891b2", "WAIT": "#d97706", "REJECTED": "#dc2626"}
    head, line = v["verdict"]
    rw = v["regime_words"]
    n = v["funnel"]
    rows_html = []
    for r in v["rows"]:
        act = "BUY CALL" if r["side"] == "LONG" else "BUY PUT"
        reasons = " &middot; ".join(e(t) for t in r["tags"])
        rows_html.append(
            f"<tr><td>{r['rank']}</td><td><b>{e(r['symbol'])}</b></td>"
            f"<td class='nw {'up' if r['side'] == 'LONG' else 'dn'}'>{act}</td><td class=n>{r['score']:.0f}</td>"
            f"<td class=n>{r['rs']:.0f}</td><td>{e(r['setup'])}</td><td class=n>{_num(r['price'])}</td>"
            f"<td class=n><b>{_num(r['entry'])}</b></td><td class='n dn'>{_num(r['stop'])}</td>"
            f"<td class='n up'>{_num(r['t2'])}</td><td class='n{'' if r['rr'] >= 1.995 else ' dn'}'>1:{r['rr']:.1f}</td>"
            f"<td class=nw>{e(r['option_short'] or '-')}</td>"
            f"<td class='nw {('up' if nz((r['edge'] or {}).get('avg_r')) > 0 else 'dn') if r['edge'] else ''}'>{e(_edge_txt(r['edge']))}</td>"
            f"<td><span class=badge style='background:{badge[r['state']]}'>{r['state']}</span></td></tr>"
            + (f"<tr class=sub><td></td><td colspan=13 class=why>&#8627; {reasons}</td></tr>" if r["tags"] else ""))
    top_html = ""
    if v["top"]:
        top_html = render_top_html(v["top"])
    guide = "".join(f"<li><span class=badge style='background:{badge[k]}'>{k}</span> {e(STATE_WORDS[k])}</li>"
                    for k in STATE_WORDS)
    note = "" if v["derivs"] else (f"<p class=warn>{e(v.get('deriv_problem') or 'No Upstox token: futures and option checks were skipped.')}</p>")
    note += "".join(f"<p class={'warn' if ('could NOT' in n_ or 'not meaningful' in n_ or 'older' in n_) else 'mute'}>"
                    f"{e(n_)}</p>" for n_ in v.get("notes", []))
    skipped_html = ""
    if v.get("skipped"):
        skipped_html = ("<div class=card><h1>Skipped &mdash; not tradeable now</h1><div class=tbl><table>"
                        "<tr><th>Stock</th><th>Action</th><th class=n>Score</th><th>Reason</th></tr>"
                        + "".join(f"<tr><td><b>{e(s_['symbol'])}</b></td><td class=nw>"
                                  f"{'BUY CALL' if s_['side'] == 'LONG' else 'BUY PUT'}</td>"
                                  f"<td class=n>{s_['score']:.0f}</td><td class=why>{e(s_['reason'])}</td></tr>"
                                  for s_ in v["skipped"])
                        + "</table></div></div>")
    s_ = v["stamps"]
    return f"""<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>StockAlpha+ {v['now']:%d-%b-%Y %H:%M}</title>
<style>
:root{{--bg:#f6f7f9;--card:#fff;--ink:#111827;--mute:#6b7280;--line:#e5e7eb}}
@media (prefers-color-scheme:dark){{:root{{--bg:#0f1115;--card:#171a21;--ink:#e5e7eb;--mute:#9ca3af;--line:#2a2f3a}}}}
body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,Segoe UI,Roboto,sans-serif}}
.wrap{{max-width:1300px;margin:auto;padding:24px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:18px 22px;margin-bottom:18px}}
h1{{font-size:20px;margin:0 0 4px}} .mute{{color:var(--mute)}}
.verdict{{font-size:26px;font-weight:800;color:{'#16a34a' if head == 'TRADE FOUND' else '#d97706'}}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px}}
.k{{font-size:12px;text-transform:uppercase;color:var(--mute)}} .v{{font-size:18px;font-weight:700}}
.tbl{{overflow-x:auto}} table{{border-collapse:collapse;width:100%;font-size:14px}}
th,td{{padding:8px 10px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}}
th{{font-size:12px;text-transform:uppercase;color:var(--mute)}} .n{{text-align:right;white-space:nowrap}}
.nw{{white-space:nowrap}} .up{{color:#16a34a;font-weight:600}} .dn{{color:#dc2626;font-weight:600}} .why{{font-size:13px;color:var(--mute)}}
tr:has(+ tr.sub) td{{border-bottom:none}} tr.sub td{{padding-top:0}}
.badge{{color:#fff;padding:2px 8px;border-radius:999px;font-size:12px;font-weight:700}}
.warn{{background:#fef3c7;color:#92400e;padding:10px 14px;border-radius:8px}}
pre{{white-space:pre;overflow-x:auto;font:13px/1.45 ui-monospace,Consolas,monospace;margin:0}}
ul{{list-style:none;padding:0}} li{{margin:6px 0}}
h2{{font-size:14px;text-transform:uppercase;letter-spacing:.03em;color:var(--mute);margin:18px 0 6px}}
.buy{{font-size:18px;margin:12px 0 4px}} .big{{font-size:17px;font-weight:800}}
.grid2{{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:18px}}
ul.dots{{list-style:disc;padding-left:20px}} tr.pick td{{background:rgba(22,163,74,.10)}}
</style></head><body><div class=wrap>
<div class=card><h1>SMART STOCKALPHA+ &mdash; F&amp;O scan &mdash; {e(v['tf'].key)}</h1><div class=mute>{v['now']:%d-%b-%Y %H:%M} IST
&middot; {v['plan']['bars']} &times; {e(v['tf'].label)} candles per stock (~{v['plan']['days']} days)</div>
<div class=mute>Rules: {e(v['rules'])}</div></div>
<div class=card><div class=verdict>{e(head)}</div><div><b>{e(line)}</b></div><div class=mute>{e(v['sub'])}</div>{note}</div>
<div class="card grid">
<div><div class=k>Market (NIFTY)</div><div class=v>{e(rw[0])}</div><div class=mute>{e(rw[1])}</div></div>
<div><div class=k>Stocks scanned</div><div class=v>{n[0]}</div><div class=mute>{n[1]} clean data</div></div>
<div><div class=k>With a clear direction</div><div class=v>{n[2]}</div></div>
<div><div class=k>Shortlisted</div><div class=v>{n[3]}</div></div></div>
{top_html}
<div class=card><h1>Watchlist</h1><p class=mute>The line under each stock says what is stopping the trade. Entry / Stop / Target are stock prices (Target = T2). Score = chart quality /100.
Rel.Str = rank among all F&amp;O stocks for that side (100 = best).</p>
<div class=tbl><table><tr><th>#</th><th>Stock</th><th>Action</th><th class=n>Score</th><th class=n>Rel.Str</th><th>Setup</th>
<th class=n>Price</th><th class=n>Entry</th><th class=n>Stop</th><th class=n>Target</th><th class=n>R:R</th><th>Best option</th><th>Backtest</th>
<th>Status</th></tr>{''.join(rows_html)}</table></div></div>
{leaders_html(v.get("leaders", []))}
{paper_html(v.get("paper_rows", []), v.get("paper_note"))}
{skipped_html}
<div class=card><h1>Status guide</h1><ul>{guide}</ul>
<p class=mute>Price data up to {e(_ts(s_.get('candle') or s_.get('hist')))} &middot; Option chain {e(_ts(s_.get('chain')))}</p>
<p class=mute>Research tool only &mdash; not investment advice. Option premiums are model estimates.</p></div>
</div></body></html>"""


# =============================================================================
# 17. BACKTEST, CALIBRATION & EXIT MANAGEMENT
# =============================================================================
DEFAULT_TEST_DAYS = {"15min": 90, "30min": 150, "1hour": 365, "1day": 1095}
SCORE_THRESHOLDS = (50, 55, 60, 65, 70, 75, 80)
EXIT_SCHEMES = ("fixed_t2", "partial_trail")
EXIT_WORDS = {"fixed_t2": "Exit everything at T2 (or stop / time exit)",
              "partial_trail": "Book 50% at T1, stop to entry, trail the rest to T3"}
_PLAN_FIELDS = ("entry", "stop", "t1", "t2", "t3", "rr2", "pending", "realistic", "dist", "setup", "hold", "status")


def _bt_worker(job: dict) -> List[dict]:
    """Runs in its own PROCESS. Replays one stock bar by bar using ONLY data available at each bar
    (same window length and same functions as the live scan)."""
    u, prim, dctx = job["u"], job["prim"], job["dctx"]
    bench_p, nifty_d, sector_d = job["bench_p"], job["nifty_d"], job["sector_d"]
    cfg, tf, regimes, W = job["cfg"], job["tf"], job["regimes"], job["window"]
    idx = prim.index
    start = max(W - 1, int(idx.searchsorted(job["test_start"])))
    out = []
    unknown = dict(regime="UNKNOWN", bias="NEUTRAL")
    for i in range(start, len(prim) - 1, max(1, cfg.bt_step)):
        t = idx[i]
        day = t.normalize()
        try:
            win = prim.iloc[i - W + 1:i + 1]
            bp = bench_p.iloc[:bench_p.index.searchsorted(t, side="right")] if bench_p is not None else None
            if tf.intraday:
                bp = bp.iloc[-W:] if bp is not None else None
                bd = build_daily(bp, nifty_d, tf) if bp is not None and len(bp) else None
                sd = sector_d[sector_d.index < day] if sector_d is not None else None
            else:
                bd = bp
                sd = sector_d[sector_d.index <= t] if sector_d is not None else None
            f = compute_features(u, build_frames(win, dctx, tf), dict(p=bp, d=bd), sd, cfg, tf)
        except Exception:
            continue
        reg = regimes.get(day, unknown)
        f["rs_pct"] = 50.0
        rec = dict(symbol=u["symbol"], ts=t, i=i, regime=reg["regime"], turnover=f["turnover_cr"], ext=f["ext_atr"],
                   fb=f["structure"]["false_breakout"], fbd=f["structure"]["failed_breakdown"],
                   rs_bar=f["rs_bar"], rs_1d=f["rs_1d"], rs_5d=f["rs_5d"], rs_20d=f["rs_20d"],
                   sec5=f.get("sec_rs_5d"), sec20=f.get("sec_rs_20d"))
        for side in ("LONG", "SHORT"):
            sc, comp = score_side(f, side, reg)
            base = sc - comp["relative_strength"]
            rec[f"{side}_base"] = base
            rec[f"{side}_comp"] = {**{k: v for k, v in comp.items() if k != "relative_strength"},
                                   **vol_info(f, side)}
            if base + 15 >= SCORE_THRESHOLDS[0]:            # could qualify after RS is added -> keep the plan
                p_ = f["plans"][side]
                rec[f"{side}_plan"] = (p_["entry"], p_["stop"], p_["t1"], p_["t2"], p_["t3"], p_["rr2"], p_["pending"],
                                       p_["realistic"], p_["dist_to_entry_atr"], p_["setup"], p_["hold_days"],
                                       p_["pattern"]["status"] if p_["pattern"] else "NONE")
            else:
                rec[f"{side}_plan"] = None
        out.append(rec)
    return out


def simulate_trade(px: dict, i: int, side: str, pl: dict, scheme: str, cfg: Config, bars_per_day: int) -> Optional[dict]:
    """Simulates one trade on the bars AFTER the signal bar i. Conservative rules:
    entry at next bar open (or when a pending trigger trades, at the trigger / gap-open price),
    stop checked before targets inside a bar, gaps through the stop fill at the open, costs deducted."""
    o, h, l, c, atr = px["o"], px["h"], px["l"], px["c"], px["atr"]
    n = len(c)
    s = 1.0 if side == "LONG" else -1.0
    j = i + 1
    if j >= n:
        return None
    if pl["pending"]:
        fj = None
        for k in range(j, min(n, j + cfg.bt_fill_bars)):
            if s > 0 and h[k] >= pl["entry"]:
                fill, fj = max(pl["entry"], o[k]), k
                break
            if s < 0 and l[k] <= pl["entry"]:
                fill, fj = min(pl["entry"], o[k]), k
                break
        if fj is None:
            return dict(filled=False)
    else:
        fill, fj = o[j], j
    stop = pl["stop"]
    risk = s * (fill - stop)
    if risk <= 0:
        return dict(filled=False)                   # opened beyond the stop: no trade
    cost_r = cfg.bt_cost_pct / 100 * fill / risk
    max_hold = max(3, int(math.ceil(pl["hold"] * bars_per_day * 1.5)))
    remaining, realized, cur, hit_t1 = 1.0, 0.0, stop, False
    best_close, mfe, mae, reason, k = fill, 0.0, 0.0, "time", fj
    last = min(n, fj + max_hold)
    for k in range(fj, last):
        adverse, favour = (l[k], h[k]) if s > 0 else (h[k], l[k])
        mfe = max(mfe, s * (favour - fill) / risk)
        mae = min(mae, s * (adverse - fill) / risk)
        if s * (adverse - cur) <= 0:                                  # stop / breakeven / trail hit
            px_exit = o[k] if (k > fj and s * (o[k] - cur) < 0) else cur
            realized += remaining * s * (px_exit - fill) / risk
            remaining = 0.0
            reason = "stop" if not hit_t1 else ("breakeven" if abs(cur - fill) < 1e-9 else "trail")
            break
        if scheme == "fixed_t2":
            if s * (favour - pl["t2"]) >= 0:
                realized += remaining * s * (pl["t2"] - fill) / risk
                remaining, reason = 0.0, "T2"
                break
        else:
            if not hit_t1 and s * (favour - pl["t1"]) >= 0:
                realized += 0.5 * s * (pl["t1"] - fill) / risk
                remaining, hit_t1 = 0.5, True
                if s * (fill - cur) > 0:
                    cur = fill                                      # stop to breakeven
            if hit_t1 and s * (favour - pl["t3"]) >= 0:
                realized += remaining * s * (pl["t3"] - fill) / risk
                remaining, reason = 0.0, "T3"
                break
            if hit_t1:                                              # trail from the best CLOSE (next bar onward)
                best_close = max(best_close, c[k]) if s > 0 else min(best_close, c[k])
                trail = best_close - s * cfg.trail_atr_mult * nz(atr[k], risk)
                if s * (trail - cur) > 0:
                    cur = trail
    if remaining > 0:
        realized += remaining * s * (c[k] - fill) / risk
    return dict(filled=True, r=realized - cost_r, gross_r=realized, reason=reason, bars=k - fj + 1, exit_i=k,
                fill=fill, risk=risk, mfe=mfe, mae=mae)


def trade_stats(r: pd.Series, bars: Optional[pd.Series] = None) -> dict:
    r = pd.Series(r, dtype=float).dropna()
    if r.empty:
        return dict(n=0, win_rate=np.nan, avg_r=np.nan, total_r=0.0, profit_factor=np.nan, max_dd_r=np.nan, avg_bars=np.nan,
                    avg_win_r=np.nan, avg_loss_r=np.nan)
    wins, losses = r[r > 0].sum(), -r[r < 0].sum()
    eq = r.cumsum().values
    return dict(n=int(len(r)), win_rate=float((r > 0).mean() * 100), avg_r=float(r.mean()), total_r=float(r.sum()),
                profit_factor=float(wins / losses) if losses > 0 else np.inf,
                max_dd_r=float((np.maximum.accumulate(eq) - eq).max()),
                avg_bars=float(bars.mean()) if bars is not None and len(bars) else np.nan,
                avg_win_r=float(r[r > 0].mean()) if (r > 0).any() else np.nan,      # v5.7: Kelly payoff inputs
                avg_loss_r=float(r[r < 0].mean()) if (r < 0).any() else np.nan)


def build_signals(records: List[dict], cfg: Config) -> pd.DataFrame:
    """Adds cross-sectional RS, final scores, direction and the live gates to raw bar evaluations."""
    df = pd.DataFrame(records)
    if df.empty:
        return df
    pct = pd.Series(50.0, index=df.index)
    for _, g in df.groupby("ts"):
        pct.loc[g.index] = rs_percentile_frame(g)
    df["rs_pct"] = pct
    for side in ("LONG", "SHORT"):
        rsc = [rs_component(side, p_, a, b) for p_, a, b in zip(df["rs_pct"], df["sec5"], df["sec20"])]
        df[f"{side}_rsc"] = rsc
        df[f"{side}_score"] = (df[f"{side}_base"] + rsc).clip(0, 100)
    ls, ss = df["LONG_score"], df["SHORT_score"]
    df["side"] = np.where((ls - ss >= cfg.direction_margin) & (ls >= cfg.min_direction_score), "LONG",
                          np.where((ss - ls >= cfg.direction_margin) & (ss >= cfg.min_direction_score), "SHORT", "NEUTRAL"))
    df = df[df["side"] != "NEUTRAL"].copy()
    df["score"] = np.where(df["side"] == "LONG", df["LONG_score"], df["SHORT_score"])
    recs = df.to_dict("records")
    df["plan"] = [r[f"{sd}_plan"] for sd, r in zip(df["side"], recs)]
    comps = [r[f"{sd}_comp"] or {} for sd, r in zip(df["side"], recs)]
    for k in (comps[0].keys() if comps else []):
        df[f"c_{k}"] = [c_.get(k, np.nan) for c_ in comps]
    df["c_relative_strength"] = np.where(df["side"] == "LONG", df["LONG_rsc"], df["SHORT_rsc"])
    df = df[df["plan"].notna() & (df["score"] >= SCORE_THRESHOLDS[0]) & (df["turnover"] >= cfg.min_turnover_cr)].copy()
    if df.empty:
        return df
    for k, name in enumerate(_PLAN_FIELDS):
        df[name] = [pl[k] for pl in df["plan"]]
    sgn = np.where(df["side"] == "LONG", 1, -1)
    ok = ~((df["side"] == "LONG") & df["fb"]) & ~((df["side"] == "SHORT") & df["fbd"])      # setup validity
    ok &= df["dist"] <= 1.0
    ok &= df["realistic"].astype(bool) & (df["rr2"] >= cfg.min_rr - 1e-6)
    ok &= sgn * df["ext"] <= 3.5                                                          # live: WAIT if stretched
    ok &= ~(df["pending"].astype(bool) & (df["dist"] > 0.6))                               # live: WAIT if trigger far
    df = df[ok].copy()
    df["rank"] = df.groupby("ts")["score"].rank(ascending=False, method="first")
    return df.sort_values(["symbol", "ts"])


def simulate_set(sig: pd.DataFrame, prices: Dict[str, dict], threshold: float, scheme: str, cfg: Config,
                 tf: Timeframe, top_n: Optional[int] = None, memo: Optional[dict] = None) -> pd.DataFrame:
    """One position at a time per stock: signals that fire while a trade is open are skipped."""
    memo = {} if memo is None else memo
    sel = sig[sig["score"] >= threshold]
    if top_n:
        sel = sel[sel["rank"] <= top_n]
    rows = []
    for sym, g in sel.groupby("symbol", sort=False):
        busy = -1
        px = prices[sym]
        for r in g.itertuples(index=False):
            if r.i <= busy:
                continue
            key = (sym, r.i, r.side, scheme)
            if key not in memo:
                pl = dict(entry=r.entry, stop=r.stop, t1=r.t1, t2=r.t2, t3=r.t3, pending=bool(r.pending), hold=r.hold)
                memo[key] = simulate_trade(px, r.i, r.side, pl, scheme, cfg, tf.bars_per_day)
            res = memo[key]
            if not res or not res.get("filled"):
                continue
            busy = res["exit_i"]
            rows.append(dict(symbol=sym, entry_ts=r.ts, side=r.side, score=r.score, setup=r.setup, status=r.status,
                             regime=r.regime, pending=bool(r.pending), rank=r.rank, rr_plan=r.rr2,
                             **{k: v for k, v in r._asdict().items() if k.startswith("c_")}, **res))
    return pd.DataFrame(rows).sort_values("entry_ts") if rows else pd.DataFrame()


WF_FOLDS = (0.5, 0.6, 0.7, 0.8, 0.9)        # walk-forward test slices start at these fractions of the period


def bootstrap_mean(r, n: int = 2000, seed: int = 7) -> Tuple[float, Tuple[float, float]]:
    """P(mean > 0) and the 90% interval of the mean, by resampling trades."""
    r = np.asarray(pd.Series(r, dtype=float).dropna())
    if len(r) < 5:
        return np.nan, (np.nan, np.nan)
    means = np.random.default_rng(seed).choice(r, size=(n, len(r)), replace=True).mean(axis=1)
    return float((means > 0).mean()), (float(np.percentile(means, 5)), float(np.percentile(means, 95)))


def bootstrap_days(trades: pd.DataFrame, n: int = 2000, seed: int = 7) -> Tuple[float, Tuple[float, float]]:
    """v5.9: P(mean R > 0) resampling whole trading days (block bootstrap). Trades on the same day share the
    same market move, so resampling single trades overstates confidence."""
    if trades is None or trades.empty or "r" not in trades or "entry_ts" not in trades:
        return np.nan, (np.nan, np.nan)
    t = trades.dropna(subset=["r"])
    day = pd.to_datetime(t["entry_ts"]).dt.normalize()
    g = t.groupby(day)["r"]
    sums, cnt = g.sum().values, g.size().values
    if len(sums) < 5:
        return np.nan, (np.nan, np.nan)
    pick = np.random.default_rng(seed).integers(0, len(sums), size=(n, len(sums)))
    means = sums[pick].sum(axis=1) / cnt[pick].sum(axis=1)
    return float((means > 0).mean()), (float(np.percentile(means, 5)), float(np.percentile(means, 95)))


def component_diagnostics(trades: pd.DataFrame) -> List[dict]:
    """Which score components separated winners from losers (rank correlation with R)."""
    out = []
    if trades.empty or len(trades) < 15:
        return out
    for col in [c for c in trades.columns if c.startswith("c_")]:
        x = pd.to_numeric(trades[col], errors="coerce")
        if x.nunique() < 3:
            continue
        rho = x.rank().corr(trades["r"].rank())
        med = x.median()
        hi, lo = trades["r"][x > med], trades["r"][x <= med]
        verdict = ("helps" if rho > 0.05 and hi.mean() > lo.mean() else
                   "hurts" if rho < -0.05 and hi.mean() < lo.mean() else "no clear effect")
        out.append(dict(component=col[2:], corr=float(rho) if isnum(rho) else np.nan,
                        avg_r_high=float(hi.mean()) if len(hi) else np.nan,
                        avg_r_low=float(lo.mean()) if len(lo) else np.nan, verdict=verdict))
    return sorted(out, key=lambda d: -nz(d["corr"], -9))


def calibrate(sig, prices, cfg, tf, start_ts, end_ts) -> Tuple[dict, dict]:
    """Walk-forward: for each test slice the rules are learned ONLY on data before it, then applied to it.
    The out-of-sample trades of all slices decide whether the final rules (learned on everything) are used."""
    memo: dict = {}
    grid = {(sc, th): simulate_set(sig, prices, th, sc, cfg, tf, memo=memo) for sc in EXIT_SCHEMES for th in SCORE_THRESHOLDS}
    base_th = 55.0

    def win(tr, lo, hi):
        return tr if tr.empty else tr[(tr["entry_ts"] >= lo) & (tr["entry_ts"] < hi)]

    def rcol(tr):
        return tr["r"] if not tr.empty else pd.Series([], dtype=float)

    def learn(lo, hi):
        st_ = {sc: trade_stats(rcol(win(grid[(sc, base_th)], lo, hi))) for sc in EXIT_SCHEMES}
        scheme = max(EXIT_SCHEMES, key=lambda sc: (st_[sc]["n"] >= 20, nz(st_[sc]["avg_r"], -9)))
        n_ref = len(win(grid[(scheme, SCORE_THRESHOLDS[0])], lo, hi))
        best_th, best_val = base_th, -9.0
        for th in SCORE_THRESHOLDS:
            s_ = trade_stats(rcol(win(grid[(scheme, th)], lo, hi)))
            if s_["n"] >= max(20, 0.15 * n_ref) and nz(s_["avg_r"], -9) > best_val:
                best_th, best_val = th, s_["avg_r"]
        t_ = win(grid[(scheme, best_th)], lo, hi)
        blocked = [] if t_.empty else [n for n, g in t_.groupby("setup") if len(g) >= 20 and g["r"].mean() < 0]
        return scheme, float(best_th), blocked, best_val

    end_x = end_ts + pd.Timedelta(seconds=1)
    bounds = [start_ts + (end_ts - start_ts) * fr for fr in WF_FOLDS] + [end_x]
    oos_parts, base_parts, folds = [], [], []
    for k in range(len(WF_FOLDS)):
        lo, hi = bounds[k], bounds[k + 1]
        sc, th, bl, _ = learn(start_ts, lo)
        t_ = win(grid[(sc, th)], lo, hi)
        if not t_.empty:
            t_ = t_[~t_["setup"].isin(bl)]
        b_ = win(grid[("fixed_t2", base_th)], lo, hi)
        oos_parts.append(t_)
        base_parts.append(b_)
        folds.append(dict(test_from=str(lo), scheme=sc, min_score=th, blocked=bl,
                          n=len(t_), avg_r=trade_stats(rcol(t_))["avg_r"], default_n=len(b_),
                          default_avg_r=trade_stats(rcol(b_))["avg_r"]))
    oos = pd.concat([p for p in oos_parts if not p.empty]) if any(not p.empty for p in oos_parts) else pd.DataFrame()
    base_oos = pd.concat([p for p in base_parts if not p.empty]) if any(not p.empty for p in base_parts) else pd.DataFrame()
    cal_st, base_st = trade_stats(rcol(oos)), trade_stats(rcol(base_oos))
    # v5.9: resample whole trading DAYS (trades on one day are correlated), not single trades
    p_pos, ci = bootstrap_days(oos) if not oos.empty else (np.nan, (np.nan, np.nan))
    test_span_days = (end_ts - start_ts).days

    scheme, best_th, blocked, best_val = learn(start_ts, end_x)          # final rules: all data
    chosen = grid[(scheme, best_th)]
    tables: dict = {"scheme": {}, "threshold": {}, "setup": {}, "side": {}, "regime": {}, "topn": {}}
    for sc in EXIT_SCHEMES:
        tr = grid[(sc, base_th)]
        tables["scheme"][sc] = trade_stats(rcol(tr), tr["bars"] if not tr.empty else None)
    for th in SCORE_THRESHOLDS:
        tr = grid[(scheme, th)]
        tables["threshold"][th] = trade_stats(rcol(tr), tr["bars"] if not tr.empty else None)
    setup_stats = {}
    if not chosen.empty:
        setup_stats = {n: trade_stats(g["r"], g["bars"]) for n, g in chosen.groupby("setup")}
        for col in ("side", "regime"):
            tables[col] = {k: trade_stats(g["r"], g["bars"]) for k, g in chosen.groupby(col)}
    tables["setup"] = setup_stats
    top = simulate_set(sig, prices, best_th, scheme, cfg, tf, top_n=cfg.top_n, memo=memo)
    tables["topn"] = trade_stats(rcol(top), top["bars"] if not top.empty else None)
    diag = component_diagnostics(chosen)
    validated = bool(cal_st["n"] >= 15 and nz(cal_st["avg_r"], -9) > 0
                     and nz(cal_st["avg_r"], -9) >= nz(base_st["avg_r"], -9) and nz(p_pos, 0) >= 0.8
                     and test_span_days >= cfg.min_validate_days)            # v5.9: no short-window validation
    cal = dict(timeframe=tf.key, generated=str(now_ist()), split=str(bounds[0]), exit_scheme=scheme,
               min_score=best_th, blocked_setups=blocked, setup_stats=setup_stats, validated=validated,
               oos_calibrated=cal_st, oos_default=base_st, in_sample_best_avg_r=best_val,
               p_positive=p_pos, ci90=list(ci), folds=folds, component_diag=diag, test_span_days=test_span_days,
               min_validate_days=cfg.min_validate_days,
               cost_pct=cfg.bt_cost_pct, trail_atr_mult=cfg.trail_atr_mult)
    tables["all_trades"] = chosen
    tables["all_by_scheme"] = {sc: grid[(sc, SCORE_THRESHOLDS[0])] for sc in EXIT_SCHEMES}
    return cal, tables


def _stats_table(title: str, rows: Dict[Any, dict], st: "Style", key_title="") -> List[str]:
    L = ["", st(f"  {title}", "bold")]
    body, cols = [], []
    for k, v in rows.items():
        if not v or v.get("n", 0) == 0:
            continue
        body.append([str(k), f"{v['n']}", f"{v['win_rate']:.0f}%", f"{v['avg_r']:+.2f}", f"{v['total_r']:+.1f}",
                     "inf" if v["profit_factor"] == np.inf else f"{v['profit_factor']:.2f}",
                     f"{v['max_dd_r']:.1f}", f"{nz(v.get('avg_bars'), 0):.0f}"])
        cols.append([None, None, None, "green+bold" if v["avg_r"] > 0 else "red+bold", None, None, None, None])
    if not body:
        return L + ["  (no trades)"]
    return L + _table([key_title or "Group", "Trades", "Win%", "Avg R", "Total R", "Profit f.", "Max DD R", "Bars"],
                      body, "lrrrrrrr", cols, st)


def render_backtest(meta: dict, cal: dict, tables: dict, st: "Style") -> str:
    W = 100
    L = [st("=" * W, "bold"),
         st(f"  BACKTEST  |  timeframe {meta['tf'].key}  |  {meta['n_stocks']} stocks  |  "
            f"{meta['start']:%d-%b-%Y} -> {meta['end']:%d-%b-%Y}", "bold"),
         st("=" * W, "bold"),
         "  R = the amount risked on a trade. +0.30R average means each trade made 30% of its risk on average.",
         f"  Costs/slippage deducted: {cal['cost_pct']:.2f}% of price per round trip.  Evaluations: "
         f"{meta['evals']:,}  |  qualifying signals: {meta['signals']:,}",
         "  Option P&L is not simulated (Upstox has no historical option chains); results are for the stock move"
         " that drives the option."]
    L += _stats_table("1) EXIT METHOD  (score >= 55, all signals)", {EXIT_WORDS[k]: v for k, v in tables["scheme"].items()}, st, "Exit method")
    L += _stats_table(f"2) MINIMUM SCORE  (exit: {cal['exit_scheme']})", {f">= {k}": v for k, v in tables["threshold"].items()}, st, "Score")
    rule = f"(score >= {cal['min_score']:g}, exit: {cal['exit_scheme']})"
    L += _stats_table(f"3) BY SETUP {rule}", dict(sorted(tables["setup"].items(), key=lambda kv: -nz(kv[1]["avg_r"], -9))), st, "Setup")
    L += _stats_table(f"4) BY SIDE {rule}", tables["side"], st, "Side")
    L += _stats_table(f"5) BY MARKET REGIME {rule}", tables["regime"], st, "Regime")
    L += _stats_table(f"6) ONLY THE TOP {meta['top_n']} STOCKS PER BAR (what the live scan shortlists)",
                      {f"score >= {cal['min_score']:g}": tables["topn"]}, st, "Rule")
    oc, od = cal["oos_calibrated"], cal["oos_default"]
    L += ["", st("  7) WALK-FORWARD CHECK  (rules re-learned before every slice, then tested on the unseen slice)", "bold")]
    frows = []
    for fo in cal.get("folds", []):
        frows.append([f"{pd.Timestamp(fo['test_from']):%d-%b-%Y}", fo["scheme"], f"{fo['min_score']:g}",
                      str(len(fo["blocked"])), f"{fo['n']}", f"{nz(fo['avg_r'], np.nan):+.2f}" if isnum(fo["avg_r"]) else "-",
                      f"{fo['default_n']}", f"{fo['default_avg_r']:+.2f}" if isnum(fo["default_avg_r"]) else "-"])
    if frows:
        L += _table(["Test from", "Exit", "Min score", "Blocked", "Trades", "Avg R", "Default trades", "Default avg R"],
                    frows, "llrrrrrr", None, st)
    L += ["", "  All unseen slices together:"]
    L += _table(["Rules", "Trades", "Win%", "Avg R", "Total R"],
                [["Current defaults", f"{od['n']}", f"{nz(od['win_rate']):.0f}%", f"{nz(od['avg_r']):+.2f}", f"{od['total_r']:+.1f}"],
                 ["Walk-forward rules", f"{oc['n']}", f"{nz(oc['win_rate']):.0f}%", f"{nz(oc['avg_r']):+.2f}", f"{oc['total_r']:+.1f}"]],
                "lrrrr", None, st)
    ci = cal.get("ci90") or [np.nan, np.nan]
    if isnum(cal.get("p_positive")):
        L.append(f"  Bootstrap: {cal['p_positive']:.0%} chance the true average R is above zero "
                 f"(90% range {nz(ci[0]):+.2f} to {nz(ci[1]):+.2f} R; whole days resampled). Needs >= 80% to validate.")
    if isnum(cal.get("test_span_days")) and cal["test_span_days"] < cal.get("min_validate_days", 180):
        L.append(f"  Test period is only {cal['test_span_days']} days - at least {cal.get('min_validate_days', 180)} "
                 f"are needed to validate (use --test-days 365).")
    L += [f"  Final rules (learned on the whole period): exit = {EXIT_WORDS[cal['exit_scheme']]}, "
          f"min score {cal['min_score']:g}, blocked: {', '.join(cal['blocked_setups']) or 'none'}"]
    if cal["validated"]:
        L.append("  " + st("VALIDATED", "bold", "green") + " - live scans on this timeframe will use these rules.")
    else:
        L.append("  " + st("NOT VALIDATED", "bold", "yellow") + " - not enough evidence that the learned rules beat the "
                 "defaults on unseen data. Live scans keep the defaults.")
    diag = cal.get("component_diag") or []
    if diag:
        L += ["", st("  8) WHICH PARTS OF THE SCORE PREDICTED RESULTS  (rank correlation with trade R)", "bold")]
        drows, dcols = [], []
        for d_ in diag:
            drows.append([d_["component"], f"{nz(d_['corr']):+.2f}", f"{nz(d_['avg_r_high']):+.2f}",
                          f"{nz(d_['avg_r_low']):+.2f}", d_["verdict"]])
            dcols.append([None, None, None, None, "green" if d_["verdict"] == "helps" else
                          "red" if d_["verdict"] == "hurts" else "dim"])
        L += _table(["Component", "Corr", "Avg R if high", "Avg R if low", "Verdict"], drows, "lrrrl", dcols, st)
        L.append("  Components that consistently 'hurt' across timeframes are candidates for a lower weight.")
        L.append("  info_* rows are NOT in the score: info_vol_regime = GARCH vol vs its long-run level, "
                 "info_vol_annual = forecast vol, info_p_t2 = chance of touching T2 in the hold.")
    L.append(st("=" * W, "bold"))
    return "\n".join(L)


def run_backtest(cfg: Config) -> dict:
    now = now_ist()
    tf = parse_timeframe(cfg.timeframe)
    cfg.holding_days = cfg.holding_days or tf.default_hold_days
    plan = data_plan(tf, cfg.bar_safety, cfg.bars, None)
    test_days = cfg.test_days or DEFAULT_TEST_DAYS[tf.key]
    prim_days = plan["days"] + test_days
    ctx_days = plan["context_days"] + test_days
    nifty_days = max(plan["nifty_days"], plan["days"]) + test_days
    run_dir = os.path.join(cfg.out_dir, f"backtest_{tf.key}_{now:%Y%m%d_%H%M}")
    os.makedirs(run_dir, exist_ok=True)
    workers = max(1, int(cfg.workers))
    print(f"\n  BACKTEST {tf.key}: {test_days} test days + {plan['days']} warm-up days per stock, "
          f"window {plan['bars']} bars, {workers} processes\n")
    ux = UpstoxClient(cfg.upstox_token, cfg.upstox_rps, cfg.upstox_rpm, cfg.upstox_r30m)
    prov = OhlcvProvider(cfg, ux)
    universe = build_universe(cfg)

    def val(raw, days, mb, is_index=False, t=tf):
        df, dq = validate_ohlcv(raw, cfg, now, t, mb, days, is_index=is_index)
        return df if dq["ok"] or (df is not None and len(df) >= mb) else None

    try:
        nifty_p = val(prov.bars("NIFTY50", NIFTY_UPSTOX_KEY, tf, prim_days if tf.intraday else nifty_days)[0],
                      prim_days, 30, True)
        nifty_d = nifty_p if not tf.intraday else val(prov.bars("NIFTY50", NIFTY_UPSTOX_KEY, DAILY_TF, nifty_days)[0],
                                                       nifty_days, 60, True, DAILY_TF)
    except UpstoxAuthError as e:
        raise SystemExit(f"Upstox refused the request ({e}). Use a fresh token.")
    test_start = pd.Timestamp(now.date() - timedelta(days=test_days), tz=IST)
    regimes = {}
    if nifty_d is not None:
        for day in pd.date_range(test_start.normalize(), now.normalize(), freq="B"):
            regimes[day] = market_regime(nifty_d[nifty_d.index < day])
    sectors: Dict[str, Optional[pd.DataFrame]] = {}
    for u in universe:
        k = u.get("sector_key")
        if k and k not in sectors:
            try:
                sectors[k] = val(prov.bars(f"SECTOR_{u['sector']}", k, DAILY_TF, ctx_days)[0], ctx_days, 60, True, DAILY_TF)
            except Exception:
                sectors[k] = None

    def fetch(u):
        try:
            prim = val(prov.bars(u["symbol"], u["instrument_key"], tf, prim_days)[0], prim_days, plan["min_bars"])
            dctx = None
            if tf.intraday and prim is not None:
                dctx = val(prov.bars(u["symbol"], u["instrument_key"], DAILY_TF, ctx_days)[0], ctx_days, 60, False, DAILY_TF)
            return u, prim, dctx
        except Exception as e:
            log.info("%s skipped: %s", u["symbol"], e)
            return u, None, None

    with ThreadPoolExecutor(max_workers=workers) as ex:
        data = [x for x in ex.map(fetch, universe) if x[1] is not None and len(x[1]) > plan["bars"]]
    log.info("Backtesting %d stocks (downloads done)", len(data))
    jobs = [dict(u=u, prim=prim, dctx=dctx, bench_p=nifty_p, nifty_d=nifty_d, sector_d=sectors.get(u.get("sector_key")),
                 cfg=cfg, tf=tf, regimes=regimes, window=plan["bars"], test_start=test_start) for u, prim, dctx in data]
    records: List[dict] = []
    t0 = time.monotonic()
    with ProcessPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(_bt_worker, j): j["u"]["symbol"] for j in jobs}
        for k, fut in enumerate(as_completed(futs), 1):
            try:
                records.extend(fut.result())
            except Exception as e:
                log.warning("%s backtest failed: %s", futs[fut], e)
            el = time.monotonic() - t0
            log.info("[%d/%d] %-12s done  (%.0fs elapsed, ~%.0fs left)", k, len(jobs), futs[fut], el,
                     el / k * (len(jobs) - k))
    prices = {}
    for u, prim, _ in data:
        prices[u["symbol"]] = dict(o=prim["open"].values, h=prim["high"].values, l=prim["low"].values,
                                   c=prim["close"].values, atr=rma(true_range(prim), 14).values)
    sig = build_signals(records, cfg)
    if sig.empty:
        raise SystemExit("No qualifying signals in the test period - try a longer --test-days.")
    end_ts = max(r["ts"] for r in records)
    cal, tables = calibrate(sig, prices, cfg, tf, test_start, end_ts)
    meta = dict(tf=tf, n_stocks=len(data), start=test_start, end=end_ts, evals=len(records), signals=len(sig), top_n=cfg.top_n)
    text = render_backtest(meta, cal, tables, Style(False))
    use_color = cfg.color and sys.stdout.isatty() and os.getenv("NO_COLOR") is None
    if use_color and os.name == "nt":
        os.system("")
    print("\n" + render_backtest(meta, cal, tables, Style(use_color)) + "\n")
    with open(os.path.join(run_dir, "backtest_report.txt"), "w", encoding="utf-8") as fh:
        fh.write(text)
    tables["all_trades"].to_csv(os.path.join(run_dir, "backtest_trades.csv"), index=False)
    for sc, tr in tables["all_by_scheme"].items():
        if not tr.empty:
            tr.to_csv(os.path.join(run_dir, f"trades_all_signals_{sc}.csv"), index=False)

    def _js(o):
        if isinstance(o, float) and (math.isnan(o) or math.isinf(o)):
            return None
        return str(o)
    cal_json = json.dumps(cal, indent=2, default=_js)
    for folder in (run_dir, cfg.cache_dir):
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, f"calibration_{tf.key}.json"), "w", encoding="utf-8") as fh:
            fh.write(cal_json)
    print(f"  Report & trades : {os.path.abspath(run_dir)}")
    print(f"  Calibration     : {os.path.abspath(os.path.join(cfg.cache_dir, f'calibration_{tf.key}.json'))}"
          f"  ({'applied to live scans' if cal['validated'] else 'saved, NOT applied'})\n")
    return dict(cal=cal, tables=tables, meta=meta)


def load_calibration(cfg: Config, tf: Timeframe) -> None:
    """Applies a VALIDATED, recent calibration from a previous --backtest run to this live scan."""
    path = os.path.join(cfg.cache_dir, f"calibration_{tf.key}.json")
    if not cfg.use_calibration or not os.path.exists(path):
        return
    try:
        with open(path, encoding="utf-8") as fh:
            cal = json.load(fh)
    except Exception as e:
        log.warning("calibration file unreadable (%s)", e)
        return
    age = (now_ist() - pd.Timestamp(cal["generated"])).days
    cal["age_days"] = age
    cal["applied"] = bool(cal.get("validated")) and age <= 120
    cfg.calibration = cal
    if not cal["applied"]:
        log.info("Calibration found but not applied (%s)", "not validated" if not cal.get("validated") else f"{age} days old")
        return
    if not cfg.min_score_from_user:
        cfg.min_tech_score = float(cal["min_score"])
    cfg.exit_scheme = cal["exit_scheme"]
    cfg.blocked_setups = tuple(cal.get("blocked_setups") or ())
    cfg.setup_stats = {k: {kk: (np.nan if vv is None else vv) for kk, vv in v.items()}
                       for k, v in (cal.get("setup_stats") or {}).items()}
    log.info("Calibration applied: min score %g, exit '%s', %d blocked setup(s)",
             cfg.min_tech_score, cfg.exit_scheme, len(cfg.blocked_setups))


def exit_plan_lines(cfg: Config, tf_label: str, hold_days: int, square_off_by: Optional[date] = None) -> List[str]:
    tail = ([f"Square off the option by {square_off_by:%d-%b-%Y} at the latest - stock options are physically "
             f"settled, so never carry them into the last {cfg.settle_buffer_days} sessions"] if square_off_by else [])
    if cfg.exit_scheme == "partial_trail":
        return tail + ["Book 50% at T1 and move the stop to your entry price",
                f"Trail the rest: exit when price moves {cfg.trail_atr_mult:g} x ATR ({tf_label}) against the best close",
                f"Exit the remainder at T3, or after ~{math.ceil(hold_days * 1.5)} sessions if nothing is hit"]
    return tail + ["Exit the whole position at T2 or at the stop",
            f"Time exit after ~{math.ceil(hold_days * 1.5)} sessions if neither is hit"]


# =============================================================================
# 15b. PAPER TEST: SHORT PULLBACK  (v5.9 - information only, NOT part of the normal picks)
# =============================================================================
SPB = dict(min_drop=0.02, min_rel=0.005, min_crvol=1.0, zone_atr=0.5, stop_atr=0.2, first_bar=2, last_bar=20)
SPB_EVIDENCE = ("backtest 15m, 0.10% cost: train Nov-25..Aug-26 +0.21R/trade (706 trades), unseen Sep..Nov-26 "
                "+0.17R (208 trades); turns NEGATIVE at 0.20% cost and swings month to month -> paper trade only")
PAPER_JOURNAL = "paper_journal_short_pullback.csv"


def _intraday_frame(d: pd.DataFrame) -> pd.DataFrame:
    """Per-bar intraday measures on 15m candles (same maths as the research backtest)."""
    day = d.index.normalize()
    g = d.groupby(day)
    o = pd.DataFrame(index=d.index)
    o["bar"] = g.cumcount().values
    o["pc"] = g["close"].last().shift(1).reindex(day).values
    o["day_chg"] = d["close"] / o["pc"] - 1
    tp = (d["high"] + d["low"] + d["close"]) / 3
    o["vwap"] = (tp * d["volume"]).groupby(day).cumsum() / d["volume"].groupby(day).cumsum().replace(0, np.nan)
    o["atr"] = rma(true_range(d), 14)
    first2 = d[o["bar"] < 2]
    o["or_lo"] = first2.groupby(first2.index.normalize())["low"].min().reindex(day).values
    o["lo_sofar"] = g["low"].cummin().values
    cv = d["volume"].groupby(day).cumsum()
    piv = pd.DataFrame({"day": day, "bar": o["bar"].values, "cv": cv.values}).pivot(index="day", columns="bar", values="cv")
    ref = piv.shift(1).rolling(20, min_periods=10).mean()
    lookup = ref.stack()
    o["crvol"] = cv.values / lookup.reindex(list(zip(day, o["bar"].values))).values
    return o


def short_pullback_signal(sym: str, d: pd.DataFrame, bench_p: Optional[pd.DataFrame], now: pd.Timestamp) -> Optional[dict]:
    """First SHORT-PULLBACK signal of TODAY on confirmed 15m candles, or None."""
    if d is None or len(d) < 300:
        return None
    today = now.normalize()
    if d.index[-1].normalize() != today:
        return None
    o = _intraday_frame(d[["open", "high", "low", "close", "volume"]].astype(float))
    if bench_p is not None and len(bench_p) > 30:
        nb = bench_p["close"]
        npc = nb.groupby(nb.index.normalize()).last().shift(1)
        n_chg = (nb / npc.reindex(nb.index.normalize()).values - 1).reindex(o.index)
    else:
        return None
    rel = o["day_chg"] - n_chg
    t = o.index.normalize() == today
    x, dd, rl = o[t], d[t], rel[t]
    if x.empty:
        return None
    mom = ((x["day_chg"] <= -SPB["min_drop"]) & (rl <= -SPB["min_rel"]) & (x["crvol"] >= SPB["min_crvol"])
           & (dd["close"] < x["vwap"]) & (x["lo_sofar"] < x["or_lo"])
           & (x["bar"] >= SPB["first_bar"]) & (x["bar"] <= SPB["last_bar"])).fillna(False)
    seen = mom.cummax().shift(1, fill_value=False)
    sig = (seen & (dd["high"] >= x["vwap"] - SPB["zone_atr"] * x["atr"]) & (dd["close"] < dd["open"])
           & (dd["close"] < x["vwap"]) & (x["day_chg"] <= -0.6 * SPB["min_drop"])
           & (x["bar"] >= 3) & (x["bar"] <= SPB["last_bar"])).fillna(False)
    if not sig.any():
        return None
    ts = sig.idxmax()                                            # first signal of the day
    i = x.index.get_loc(ts)
    atr, vw = float(x["atr"].iloc[i]), float(x["vwap"].iloc[i])
    stop = max(float(dd["high"].iloc[i]), vw) + SPB["stop_atr"] * atr
    later = x.index[i + 1:]
    entry_ref = float(dd["open"].iloc[i + 1]) if len(later) else float(dd["close"].iloc[i])
    status = "NEW - entry at next candle" if ts == x.index[-1] else f"signalled {ts:%H:%M}, entry was {later[0]:%H:%M} open"
    if len(later):                                               # already stopped out today?
        if float(dd["high"].iloc[i + 1:].max()) >= stop:
            status = f"signalled {ts:%H:%M} - STOP already hit"
    risk = stop - entry_ref
    return dict(symbol=sym, signal_ts=ts, status=status, price=float(d["close"].iloc[-1]), entry_ref=entry_ref,
                stop=stop, risk_pct=risk / entry_ref * 100 if entry_ref > 0 else np.nan,
                day_chg_pct=float(x["day_chg"].iloc[i]) * 100, rel_pct=float(rl.iloc[i]) * 100,
                crvol=float(x["crvol"].iloc[i]), vwap=vw, exit_rule="exit at NEXT session's close (or stop)",
                exit_by=str(shift_sessions(today.date(), 1)))


def append_paper_journal(rows: List[dict], cfg: Config, now: pd.Timestamp) -> Tuple[str, int]:
    path = os.path.join(cfg.out_dir, PAPER_JOURNAL)
    new = pd.DataFrame([dict(logged=str(now), symbol=r["symbol"], signal_ts=str(r["signal_ts"]), entry_ref=r_(r["entry_ref"]),
                             stop=r_(r["stop"]), day_chg_pct=r_(r["day_chg_pct"]), rel_pct=r_(r["rel_pct"]),
                             crvol=r_(r["crvol"]), exit_by=r["exit_by"]) for r in rows])
    old = pd.read_csv(path) if os.path.exists(path) else pd.DataFrame(columns=new.columns)
    key = set(zip(old.get("symbol", []), pd.to_datetime(old.get("signal_ts", pd.Series([], dtype=str)), errors="coerce").dt.date
                  if len(old) else []))
    add = new[[(s_, pd.Timestamp(t_).date()) not in key for s_, t_ in zip(new["symbol"], new["signal_ts"])]] if len(new) else new
    if len(add):
        os.makedirs(cfg.out_dir, exist_ok=True)
        pd.concat([old, add], ignore_index=True).to_csv(path, index=False)
    return path, len(add)


def r_(v, nd=2):
    return round(float(v), nd) if isnum(v) else v


def paper_text(rows: List[dict], st: "Style", enabled_note: Optional[str]) -> List[str]:
    L = ["", st("  PAPER TEST - SHORT PULLBACK (BUY PUT)", "bold") + "   (experimental, NOT part of the picks above - paper trade only)",
         f"  Evidence: {SPB_EVIDENCE}"]
    if enabled_note:
        return L + [f"  {enabled_note}"]
    if not rows:
        return L + ["  No signal so far today."]
    body = [[r["symbol"], r["status"], _num(r["price"]), _num(r["entry_ref"]), _num(r["stop"]), f"{r['risk_pct']:.2f}%",
             f"{r['day_chg_pct']:+.2f}%", f"{r['rel_pct']:+.2f}%", f"{r['crvol']:.1f}", r["exit_by"]] for r in rows]
    cols = [["bold", "yellow" if "STOP" in r["status"] else ("green+bold" if r["status"].startswith("NEW") else None),
             None, None, "red", None, "red", None, None, None] for r in rows]
    return L + _table(["Stock", "Status", "Price", "Entry", "Stop", "Risk", "Day", "vs NIFTY", "Day RVOL", "Exit at close of"],
                      body, "llrrrrrrrl", cols, st) + ["  Stock levels shown; for options use a liquid put of a SAFE expiry (see the expiry rules above)."]


def paper_html(rows: List[dict], enabled_note: Optional[str]) -> str:
    e = html.escape
    head = (f"<div class=card><h1>Paper test &ndash; short pullback (buy put)</h1><p class=mute>Experimental, not part of the "
            f"picks above &ndash; paper trade only. {e(SPB_EVIDENCE)}</p>")
    if enabled_note:
        return head + f"<p>{e(enabled_note)}</p></div>"
    if not rows:
        return head + "<p>No signal so far today.</p></div>"
    trs = "".join(f"<tr><td><b>{e(r['symbol'])}</b></td><td>{e(r['status'])}</td><td class=n>{_num(r['price'])}</td>"
                  f"<td class=n>{_num(r['entry_ref'])}</td><td class=n>{_num(r['stop'])}</td><td class=n>{r['risk_pct']:.2f}%</td>"
                  f"<td class=n>{r['day_chg_pct']:+.2f}%</td><td class=n>{r['rel_pct']:+.2f}%</td><td class=n>{r['crvol']:.1f}</td>"
                  f"<td>{e(r['exit_by'])}</td></tr>" for r in rows)
    return (head + "<div class=tbl><table><tr><th>Stock</th><th>Status</th><th class=n>Price</th><th class=n>Entry</th>"
            "<th class=n>Stop</th><th class=n>Risk</th><th class=n>Day</th><th class=n>vs NIFTY</th><th class=n>Day RVOL</th>"
            "<th>Exit at close of</th></tr>" + trs + "</table></div></div>")


def paper_review(cfg: Config) -> None:
    """Score every logged SHORT-PULLBACK signal from 15m candles: stop first -> -1R, else R at the exit-day close."""
    path = os.path.join(cfg.out_dir, PAPER_JOURNAL)
    if not os.path.exists(path):
        print(f"No journal yet ({path}). Run 15min scans during market hours first.")
        return
    j = pd.read_csv(path)
    token, _ = load_token(cfg.upstox_token)
    prov = OhlcvProvider(cfg, UpstoxClient(token, cfg.upstox_rps, cfg.upstox_rpm, cfg.upstox_r30m))
    uni = {u["symbol"]: u for u in build_universe(cfg)}
    tf = TIMEFRAMES["15min"]
    out = []
    for _, r in j.iterrows():
        u = uni.get(r["symbol"])
        res = dict(symbol=r["symbol"], signal=str(r["signal_ts"])[:16], entry=r["entry_ref"], stop=r["stop"], result="?", r=np.nan)
        try:
            d = prov.bars(r["symbol"], u["instrument_key"], tf, 15)[0]
            sig_ts = pd.Timestamp(r["signal_ts"])
            sig_ts = sig_ts.tz_localize(IST) if sig_ts.tzinfo is None else sig_ts.tz_convert(IST)
            exit_day = pd.Timestamp(r["exit_by"], tz=IST)
            path_ = d[(d.index > sig_ts) & (d.index.normalize() <= exit_day)]
            if path_.empty:
                res["result"] = "no candles yet"
            else:
                ent, stop = float(path_["open"].iloc[0]), float(r["stop"])
                risk = stop - ent
                hit = path_[path_["high"] >= stop]
                done = (path_.index[-1].normalize() == exit_day and path_.index[-1].strftime("%H:%M") >= "15:15")
                cost = cfg.bt_cost_pct / 100 * ent / risk if risk > 0 else 0
                if risk <= 0:
                    res["result"] = "gap above stop at entry"
                elif len(hit):
                    res.update(result=f"STOP {hit.index[0]:%d-%b %H:%M}", r=-1 - cost)
                elif done:
                    res.update(result=f"closed {path_.index[-1]:%d-%b} {path_['close'].iloc[-1]:.2f}",
                               r=(ent - float(path_["close"].iloc[-1])) / risk - cost)
                else:
                    res.update(result=f"OPEN (now {path_['close'].iloc[-1]:.2f})",
                               r=(ent - float(path_["close"].iloc[-1])) / risk - cost)
                res["entry"] = ent
        except Exception as e:
            res["result"] = f"error: {e}"
        out.append(res)
    df = pd.DataFrame(out)
    print("\nPAPER TEST - SHORT PULLBACK: logged signals (R after 0.10% cost; OPEN = not finished yet)\n")
    print(df.to_string(index=False, formatters={"r": lambda v: f"{v:+.2f}" if isnum(v) else "-"}))
    fin = df[df["result"].str.startswith(("STOP", "closed"))]
    if len(fin):
        print(f"\nFinished: {len(fin)} | win {(fin['r'] > 0).mean() * 100:.0f}% | avg {fin['r'].mean():+.2f}R | total {fin['r'].sum():+.1f}R"
              f"   (backtest expectation about +0.17R per trade; judge only after 30+ finished signals)")
    df.to_csv(os.path.join(cfg.out_dir, "paper_review_short_pullback.csv"), index=False)


# =============================================================================
# 15c. MOMENTUM LEADERS  (v5.8 - information only, NOT trade signals)
# =============================================================================
LEADER_EXT_MAX = 3.5          # same limit as the "over-extended -> WAIT" rule in finalize()
PULLBACK_ZONE = (1.0, 2.0)    # x primary-TF ATR from EMA20: the best-paying entry distance in the 15m backtest


def momentum_leaders(feats: List[dict], cfg: Config, shortlisted: set, skipped: Dict[str, str]) -> List[dict]:
    """Strongest movers of the day in each stock's own direction (LONG = gainers, SHORT = losers),
    with how far price sits from EMA20 and the price zone where a pullback entry would be."""
    if cfg.leaders_n <= 0:
        return []
    rows = []
    for f in feats:
        side = f.get("side")
        if side not in ("LONG", "SHORT") or not isnum(f.get("day_chg")):
            continue
        s = 1 if side == "LONG" else -1
        move = s * f["day_chg"]
        if move <= 0:
            continue
        ext, ah, e20 = round(s * f["ext_atr"], 1), f["atr_h"], nz(f["ema20"], f["price"])
        z1, z2 = e20 + s * PULLBACK_ZONE[0] * ah, e20 + s * PULLBACK_ZONE[1] * ah
        if ext > LEADER_EXT_MAX:
            where = f"EXTENDED ({ext:.1f} ATR) - wait for a {'pullback' if s > 0 else 'bounce'} into the zone"
        elif ext > PULLBACK_ZONE[1]:
            where = f"above the zone ({ext:.1f} ATR) - getting closer"
        elif ext >= PULLBACK_ZONE[0]:
            where = f"IN THE PULLBACK ZONE ({ext:.1f} ATR)"
        else:
            where = f"below the zone ({ext:.1f} ATR) - momentum fading / trend test"
        sym = f["symbol"]
        rows.append(dict(symbol=sym, side=side, day_chg_pct=round(f["day_chg"] * 100, 2), price=r2(f["price"]),
                         score=max(f["long_score"], f["short_score"]), rsi=r2(f["rsi"], 1), rvol=r2(f["rvol"]),
                         ema20=r2(e20), ext_atr=round(ext, 2), zone_from=r2(min(z1, z2)), zone_to=r2(max(z1, z2)),
                         where=where, in_zone=PULLBACK_ZONE[0] <= ext <= PULLBACK_ZONE[1],
                         shortlisted=sym in shortlisted, skipped=skipped.get(sym), old_data=bool(f.get("old_data")),
                         tf=f["tf_label"]))
    rows.sort(key=lambda r: -abs(r["day_chg_pct"]))
    return rows[: cfg.leaders_n]


def leaders_text(rows: List[dict], st: "Style") -> List[str]:
    if not rows:
        return []
    L = ["", st("  MOMENTUM LEADERS", "bold") + "   (information only - the day's strongest movers; NOT trade signals)",
         f"  Pullback zone = EMA20 + {PULLBACK_ZONE[0]:g}..{PULLBACK_ZONE[1]:g} x {rows[0]['tf']} ATR (for BUY PUT: "
         "EMA20 minus). It moves with every new candle."]
    body, cols = [], []
    for r in rows:
        flag = "shortlisted" if r["shortlisted"] else ("skipped" if r["skipped"] else "")
        body.append([r["symbol"], "BUY CALL" if r["side"] == "LONG" else "BUY PUT", f"{r['day_chg_pct']:+.2f}%",
                     _num(r["price"]), f"{r['score']:.0f}", _num(r["rsi"], 0), _num(r["rvol"]),
                     f"{r['ext_atr']:.1f}", f"{_num(r['zone_from'])} - {_num(r['zone_to'])}", flag,
                     ("OLD DATA - " if r["old_data"] else "") + r["where"]])
        cols.append(["bold", "green" if r["side"] == "LONG" else "red", None, None, None, None, None,
                     "red" if r["ext_atr"] > LEADER_EXT_MAX else ("green" if r["in_zone"] else None), None, "dim",
                     "green+bold" if r["in_zone"] else ("yellow" if r["ext_atr"] > LEADER_EXT_MAX else None)])
    return L + _table(["Stock", "Action", "Day", "Price", "Score", "RSI", "RVOL", "Ext", "Pullback zone", "", "Where now"],
                      body, "llrrrrrrlll", cols, st)


def leaders_md(rows: List[dict]) -> List[str]:
    if not rows:
        return []
    L = ["\n## MOMENTUM LEADERS (information only, not trade signals)\n",
         f"Pullback zone = EMA20 ± {PULLBACK_ZONE[0]:g}–{PULLBACK_ZONE[1]:g} × {rows[0]['tf']} ATR.\n",
         "| Stock | Side | Day % | Price | Score | RSI | RVOL | Ext (ATR) | Pullback zone | Shortlisted | Where now |",
         "|---|---|---:|---:|---:|---:|---:|---:|---|---|---|"]
    for r in rows:
        L.append(f"| {r['symbol']} | {r['side']} | {r['day_chg_pct']:+.2f} | {fmt(r['price'])} | {r['score']:.0f} | "
                 f"{fmt(r['rsi'], 0)} | {fmt(r['rvol'])} | {r['ext_atr']:.1f} | {fmt(r['zone_from'])} – {fmt(r['zone_to'])} | "
                 f"{'yes' if r['shortlisted'] else ('skipped' if r['skipped'] else 'no')} | {r['where']} |")
    return L


def leaders_html(rows: List[dict]) -> str:
    if not rows:
        return ""
    e = html.escape
    trs = []
    for r in rows:
        col = "#16a34a" if r["in_zone"] else ("#d97706" if r["ext_atr"] > LEADER_EXT_MAX else "var(--ink)")
        flag = "shortlisted" if r["shortlisted"] else ("skipped" if r["skipped"] else "")
        trs.append(f"<tr><td><b>{e(r['symbol'])}</b></td><td class='nw {'up' if r['side'] == 'LONG' else 'dn'}'>"
                   f"{'BUY CALL' if r['side'] == 'LONG' else 'BUY PUT'}</td><td class=n>{r['day_chg_pct']:+.2f}%</td>"
                   f"<td class=n>{_num(r['price'])}</td><td class=n>{r['score']:.0f}</td><td class=n>{_num(r['rsi'], 0)}</td>"
                   f"<td class=n>{_num(r['rvol'])}</td><td class=n>{r['ext_atr']:.1f}</td>"
                   f"<td class=nw>{_num(r['zone_from'])} &ndash; {_num(r['zone_to'])}</td><td class=why>{flag}</td>"
                   f"<td style='color:{col};font-weight:600'>{'OLD DATA - ' if r['old_data'] else ''}{e(r['where'])}</td></tr>")
    return (f"<div class=card><h1>Momentum leaders</h1><p class=mute>Information only - the day's strongest movers, "
            f"not trade signals. Pullback zone = EMA20 &plusmn; {PULLBACK_ZONE[0]:g}&ndash;{PULLBACK_ZONE[1]:g} &times; "
            f"{e(rows[0]['tf'])} ATR; it moves with every new candle.</p><div class=tbl><table>"
            "<tr><th>Stock</th><th>Action</th><th class=n>Day</th><th class=n>Price</th><th class=n>Score</th>"
            "<th class=n>RSI</th><th class=n>RVOL</th><th class=n>Ext</th><th>Pullback zone</th><th></th><th>Where now</th></tr>"
            + "".join(trs) + "</table></div></div>")


# =============================================================================
# 16. ORCHESTRATION
# =============================================================================
def run(cfg: Config) -> dict:
    now = now_ist()
    run_dir = os.path.join(cfg.out_dir, f"{now:%Y%m%d_%H%M}")
    os.makedirs(run_dir, exist_ok=True)
    ux = UpstoxClient(cfg.upstox_token, cfg.upstox_rps, cfg.upstox_rpm, cfg.upstox_r30m)
    workers = max(1, int(cfg.workers))
    tf = parse_timeframe(cfg.timeframe)
    if not cfg.holding_days:
        cfg.holding_days = tf.default_hold_days
    plan = data_plan(tf, cfg.bar_safety, cfg.bars, cfg.lookback_days)
    print("\n" + format_plan(plan) + "\n")
    load_calibration(cfg, tf)
    log.info("Timeframe %s | %d worker thread(s) | holding period %d days", tf.key, workers, cfg.holding_days)
    prov = OhlcvProvider(cfg, ux)

    universe = build_universe(cfg)
    if not universe:
        raise SystemExit("Empty F&O universe")
    ban = load_ban_list(cfg, now.date())
    events = load_events(cfg, now.date())
    notes: List[str] = [ban["note"], events["note"]]
    log.info(ban["note"])
    log.info(events["note"])

    def load_daily(name, ukey, days, min_bars):
        """Daily candles (context / benchmark). Returns validated frame or None."""
        try:
            raw_d, _ = prov.bars(name, ukey, DAILY_TF, days)
            df_d, dq_d = validate_ohlcv(raw_d, cfg, now, DAILY_TF, min_bars, days, is_index=name.startswith(("NIFTY", "SECTOR")))
            if not dq_d["ok"]:
                log.debug("%s daily context issues: %s", name, dq_d["hard"])
            return df_d if df_d is not None and len(df_d) >= 25 else None
        except UpstoxAuthError:
            raise
        except Exception as e:
            log.debug("%s daily context unavailable: %s", name, e)
            return None

    # --- benchmark & regime (NIFTY on the scan timeframe + NIFTY daily for regime / daily RS)
    bench: Dict[str, Optional[pd.DataFrame]] = dict(p=None, d=None)
    try:
        raw, src = prov.bars("NIFTY50", NIFTY_UPSTOX_KEY, tf, max(plan["days"], plan["nifty_days"] if not tf.intraday else 0))
        bench["p"], ndq = validate_ohlcv(raw, cfg, now, tf, 30, plan["days"], is_index=True)
        if not ndq["ok"]:
            log.warning("NIFTY %s data issues: %s", tf.label, ndq["hard"])
    except UpstoxAuthError as e:
        raise SystemExit(f"Upstox refused the historical-data request ({e}).\n"
                         f"Generate a fresh access token and pass it with --token, UPSTOX_ACCESS_TOKEN or {TOKEN_FILE}.")
    except Exception as e:
        log.warning("NIFTY %s data unavailable (%s) — RS degraded", tf.label, e)
    if tf.intraday:
        nd = load_daily("NIFTY50", NIFTY_UPSTOX_KEY, plan["nifty_days"], 60)
        bench["d"] = build_daily(bench["p"], nd, tf) if bench["p"] is not None and len(bench["p"]) else nd
    else:
        bench["d"] = bench["p"]
    regime = market_regime(bench["d"])
    log.info("Market regime: %s", regime.get("regime"))

    # --- sector benchmarks: fetched once, in parallel, BEFORE the stock workers start,
    #     so workers only read this dict (no shared writes during the scan)
    sector_cache: Dict[str, Optional[pd.DataFrame]] = {}
    sector_specs: Dict[str, dict] = {}
    for u in universe:
        key = u.get("sector_key")
        if key and key not in sector_specs:
            sector_specs[key] = u

    def load_sector(key: str, u: dict):
        try:
            return key, load_daily(f"SECTOR_{u['sector']}", key, plan["context_days"], 60)
        except Exception as e:
            log.info("sector index %s unavailable: %s", key, e)
            return key, None

    if sector_specs:
        with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="sector") as ex:
            for key, df_s in ex.map(lambda kv: load_sector(*kv), sector_specs.items()):
                sector_cache[key] = df_s

    def sector_df(u):
        key = u.get("sector_key")
        return sector_cache.get(key) if key else None

    # --- per-stock stage: download bars on the chosen timeframe (+ daily context) -> data gate -> features
    total = len(universe)
    progress = {"done": 0}
    progress_lock = threading.Lock()

    def process_symbol(pos: int, u: dict):
        """Runs in a worker thread. Touches only its own objects; returns results."""
        sym = u["symbol"]
        feat, dq_row, msg, level = None, None, "", logging.INFO
        try:
            raw, src = prov.bars(sym, u["instrument_key"], tf, plan["days"])
            df, dq = validate_ohlcv(raw, cfg, now, tf, plan["min_bars"], plan["days"])
            dq_row = dict(symbol=sym, source=src, **{k: (" | ".join(v) if isinstance(v, list) else v) for k, v in dq.items()})
            if not dq["ok"]:
                msg = f"{sym:<12} REJECTED data: " + "; ".join(dq["hard"])
            else:
                ctx_d = load_daily(sym, u["instrument_key"], plan["context_days"], 60) if tf.intraday else None
                if tf.intraday and ctx_d is None:
                    dq["flags"].append("daily context unavailable - daily levels built from primary bars only")
                frames = build_frames(df, ctx_d, tf)
                feat = compute_features(u, frames, bench, sector_df(u), cfg, tf)
                feat["dq"], feat["source"] = dq, src
                if cfg.paper_test and tf.key == "15min":                # v5.9 paper test
                    try:
                        feat["spb"] = short_pullback_signal(sym, df, bench.get("p"), now)
                    except Exception as e_:
                        log.debug("paper test failed for %s: %s", sym, e_)
                dq_row["flags"] = " | ".join(dq["flags"])
                msg = (f"{sym:<12} ok  {tf.label} bars={dq['bars']}"
                       + (f"  daily={len(ctx_d)}" if ctx_d is not None else "")
                       + f"  last={feat['last_ts']:%d-%b %H:%M}  src={src}")
        except Exception as e:
            dq_row = dict(symbol=sym, ok=False, hard=str(e))
            msg, level = f"{sym:<12} FAILED: {e}", logging.WARNING
        with progress_lock:
            progress["done"] += 1
            n = progress["done"]
        log.log(level, "[%d/%d] %s", n, total, msg)
        return pos, feat, dq_row

    results: List[Tuple[int, Optional[dict], Optional[dict]]] = []
    t0 = time.monotonic()
    with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="scan") as ex:
        futures = [ex.submit(process_symbol, i, u) for i, u in enumerate(universe)]
        for fut in as_completed(futures):
            results.append(fut.result())
    results.sort(key=lambda r: r[0])          # deterministic order regardless of finish order
    feats = [r[1] for r in results if r[1] is not None]
    dq_rows = [r[2] for r in results if r[2] is not None]
    log.info("Scanned %d stocks in %.1fs with %d thread(s)", total, time.monotonic() - t0, workers)
    pd.DataFrame(dq_rows).to_csv(os.path.join(run_dir, "data_quality.csv"), index=False)
    if not feats:
        raise SystemExit("No stock passed the data-quality gate")

    # --- v5.8: old data must not pass silently
    if today_candle_expected(now, tf):
        old = [f for f in feats if f["last_ts"].date() < now.date()]
        for f in old:
            f["old_data"] = True
            f["dq"]["flags"].append(f"no {now:%d-%b} candles - last candle {f['last_ts']:%d-%b %H:%M}")
        if old:
            names = ", ".join(f["symbol"] for f in old[:10]) + (" ..." if len(old) > 10 else "")
            msg = (f"Today's candles could NOT be loaded for {len(old)} of {len(feats)} stocks - they were scored on "
                   f"the previous session and are capped at WAIT ({names}). Re-run; if every stock is affected, "
                   f"check the token / internet, or today may be an exchange holiday.")
            notes.append(msg)
            log.warning(msg)
    if prov.intraday_failures:
        log.warning("Upstox intraday (today's) candle request failed for %d instrument(s), e.g. %s",
                    len(prov.intraday_failures), ", ".join(prov.intraday_failures[:3]))

    # --- cross-sectional RS, scoring, direction
    add_rs_percentiles(feats)
    scan = []
    for f in feats:
        ls, lc = score_side(f, "LONG", regime)
        ss, sc_ = score_side(f, "SHORT", regime)
        if ls - ss >= cfg.direction_margin and ls >= cfg.min_direction_score:
            side = "LONG"
        elif ss - ls >= cfg.direction_margin and ss >= cfg.min_direction_score:
            side = "SHORT"
        else:
            side = "NEUTRAL"
        f.update(long_score=ls, short_score=ss, long_comp=lc, short_comp=sc_, side=side)
        p = f["plans"].get(side) if side != "NEUTRAL" else None
        scan.append(dict(symbol=f["symbol"], sector=f["info"]["sector"], side=side, long_score=ls, short_score=ss,
                         price=r2(f["price"]), day_chg_pct=r2(nz(f.get("day_chg"), np.nan) * 100),
                         ext_atr=r2(f["ext_atr"]), rs_pct=r2(f["rs_pct"], 1), rs_20d=r2(nz(f["rs_20d"]) * 100),
                         adx=r2(f["adx"]), rsi=r2(f["rsi"]), rvol=r2(f["rvol"]), atr_pct_d=r2(f["atr_pct_d"]), vol_fc_pct=r2((f.get("vol") or {}).get("ann_fc")),
                         vol_regime=r2((f.get("vol") or {}).get("regime_ratio")),
                         turnover_cr=r2(f["turnover_cr"], 0), trend_states=" / ".join(f"{a}:{b}" for a, b in zip(f["tf_names"], f["tf_state"])),
                         setup=p["setup"] if p else None, entry=r2(p["entry"]) if p else None,
                         stop=r2(p["stop"]) if p else None, t1=r2(p["t1"]) if p else None,
                         t2=r2(p["t2"]) if p else None, t3=r2(p["t3"]) if p else None,
                         rr_t2=r2(p["rr2"]) if p else None, expected_move=r2(p["expected_move"]) if p else None,
                         patterns="; ".join(f"{x['name']}[{x['direction'][0]}:{x['status']}]" for x in f["patterns"]),
                         last_candle=str(f["last_ts"])))
    scan_df = pd.DataFrame(scan)
    scan_df["best"] = scan_df[["long_score", "short_score"]].max(axis=1)
    scan_df.sort_values("best", ascending=False).to_csv(os.path.join(run_dir, "technical_scan.csv"), index=False)

    if (cfg.symbols or cfg.max_symbols) and len(feats) < 40:
        notes.append(f"Relative strength is ranked against only {len(feats)} stocks (subset scan) - "
                     "the Rel.Str column is not meaningful; scan the full universe for real ranks")
    directional = [f for f in feats if f["side"] != "NEUTRAL"]
    eligible = sorted([f for f in directional if max(f["long_score"], f["short_score"]) >= cfg.min_tech_score
                       and f["turnover_cr"] >= cfg.min_turnover_cr],
                      key=lambda f: -max(f["long_score"], f["short_score"]))
    qualified, skipped = [], []
    for f in eligible:                                 # untradeable stocks do not use up a top-N slot
        if len(qualified) >= cfg.top_n:
            break
        blk = tradability_block(f["symbol"], f["plans"][f["side"]], ban, events, now.date(), f["info"], cfg)
        if blk:
            skipped.append(dict(symbol=f["symbol"], side=f["side"],
                                score=max(f["long_score"], f["short_score"]), reason=blk))
            log.info("%s skipped: %s", f["symbol"], blk)
        else:
            qualified.append(f)
    log.info("Technically qualified candidates: %s", [f["symbol"] for f in qualified])
    leaders = momentum_leaders(feats, cfg, {f["symbol"] for f in qualified}, {s_["symbol"]: s_["reason"] for s_ in skipped})
    # v5.9 paper test (information only)
    paper_rows, paper_note = [], None
    if not cfg.paper_test:
        paper_note = "Paper test switched off (--no-paper-test)."
    elif tf.key != "15min":
        paper_note = "The paper-test rule was tested on 15min candles only - run the 15min scan to see it."
    else:
        paper_rows = sorted([f["spb"] for f in feats if f.get("spb") and not f.get("old_data")], key=lambda r: r["signal_ts"])
        if paper_rows:
            jpath, nadd = append_paper_journal(paper_rows, cfg, now)
            log.info("Paper test: %d signal(s) today, %d new logged to %s", len(paper_rows), nadd, jpath)
            pd.DataFrame(paper_rows).to_csv(os.path.join(run_dir, "paper_test_short_pullback.csv"), index=False)
    if leaders:
        pd.DataFrame(leaders).to_csv(os.path.join(run_dir, "momentum_leaders.csv"), index=False)

    # --- derivatives stage
    auth_failed = threading.Event()
    ranked: List[dict] = []
    stamps = dict(hist=None, candle=None, spot=None, futures=None, chain=None)
    stamps["hist"] = str(bar_end(max(f["last_ts"] for f in feats), tf))

    def derivative_job(f: dict) -> dict:
        """Runs in a worker thread: futures + option chain + strikes for one candidate."""
        side = f["side"]
        cand = dict(f=f, side=side, score=f["long_score"] if side == "LONG" else f["short_score"],
                    components=f["long_comp"] if side == "LONG" else f["short_comp"], regime=regime, dq=f["dq"])
        der, status = None, "no_token"
        if ux.authed and auth_failed.is_set():
            status = "auth_failed"
        elif ux.authed and not f["info"].get("instrument_key"):
            status = "error"
        elif ux.authed:
            try:
                der = analyse_candidate(cand, ux, cfg, now)
                status = "ok"
                log.info("derivatives done: %s", f["symbol"])
            except UpstoxAuthError as e:
                if not auth_failed.is_set():
                    log.error("Upstox token rejected (%s) — derivatives disabled", e)
                auth_failed.set()
                status = "auth_failed"
            except Exception as e:
                status = "error"
                log.warning("%s derivatives failed: %s", f["symbol"], e)
        cand["der"], cand["der_status"] = der, status
        cand["final"] = finalize(cand, der, cfg)
        cand["exit_plan"] = exit_plan_lines(cfg, f["tf_label"], f["plans"][side]["hold_days"],
                                            (der or {}).get("square_off_by"))
        return cand

    with ThreadPoolExecutor(max_workers=workers, thread_name_prefix="deriv") as ex:
        ranked = list(ex.map(derivative_job, qualified))   # map() keeps input order
    derivs_enabled = ux.authed and not auth_failed.is_set()
    deriv_problem = None if derivs_enabled else (
        "Upstox REJECTED the token - generate a fresh one; futures/option checks were skipped, so nothing can be confirmed."
        if auth_failed.is_set() else
        "No Upstox token - futures/option checks were skipped, so nothing can be confirmed.")

    for cand in ranked:                                     # file writes stay on the main thread
        der = cand["der"]
        if der and der.get("strikes"):
            rows = [{k: v for k, v in s_.items() if k not in ("plan", "components")} |
                    {f"score_{k}": v for k, v in s_["components"].items()} |
                    {f"opt_{k}": r2(v) for k, v in (s_["plan"] or {}).items() if k != "days"} for s_ in der["strikes"]]
            pd.DataFrame(rows).to_csv(os.path.join(run_dir, f"strikes_{cand['f']['symbol']}.csv"), index=False)
    sized = [c["final"]["sizing"] for c in ranked if isnum((c["final"].get("sizing") or {}).get("one_lot_risk_pct"))]
    if sized:                                               # v5.8: say so when sizing blocks almost everything
        zero = sum(1 for k in sized if k.get("lots", 0) == 0)
        if zero >= max(1, 0.5 * len(sized)):
            med = float(np.median([k["one_lot_risk_pct"] for k in sized]))
            notes.append(f"Sizing: {zero} of {len(sized)} priced candidates size to 0 lots - with capital Rs {cfg.capital:,.0f} "
                         f"and {sized[0]['risk_pct']:g}% risk, 1 lot typically risks {med:.2f}% of capital. Set --capital to your "
                         f"real capital, raise --fallback-risk, or use --min-one-lot (capped by --max-risk {cfg.max_risk_pct:g}%). "
                         f"This check could NOT size most trades.")
    state_rank = {"TRIGGERED": 0, "READY": 1, "WAIT": 2, "REJECTED": 3}
    ranked.sort(key=lambda c: (state_rank[c["final"]["state"]], -c["final"]["final_score"]))
    top = next((c for c in ranked if c["final"]["state"] in ("TRIGGERED", "READY")), ranked[0] if ranked else None)
    if top:
        stamps["candle"] = str(bar_end(top["f"]["last_ts"], tf))
        if top.get("der"):
            stamps.update(spot=top["der"]["stamps"].get("spot"), futures=top["der"]["stamps"].get("futures"),
                          chain=top["der"]["stamps"].get("chain"))
    ctx = dict(now=now, tf=tf, plan=plan, cfg=cfg, regime=regime, ranked=ranked, n_universe=len(universe), n_ok=len(feats),
               n_dir=len(directional), derivs_enabled=derivs_enabled, stamps=stamps,
               skipped=skipped, notes=notes, deriv_problem=deriv_problem, leaders=leaders,
               paper_rows=paper_rows, paper_note=paper_note)
    report = build_report(ctx)                       # full technical detail
    with open(os.path.join(run_dir, "report_detailed.md"), "w", encoding="utf-8") as fh:
        fh.write(report)
    view = build_view(ctx)
    with open(os.path.join(run_dir, "report.txt"), "w", encoding="utf-8") as fh:
        fh.write(render_text(view, Style(False)))
    html_path = os.path.join(run_dir, "report.html")
    with open(html_path, "w", encoding="utf-8") as fh:
        fh.write(render_html(view))
    js = dict(generated=str(now), regime=regime, stamps={k: str(v) for k, v in stamps.items()},
              notes=notes, skipped=skipped, momentum_leaders=leaders,
              paper_test_short_pullback=[{k: (str(v) if k == "signal_ts" else v) for k, v in r.items()} for r in paper_rows],
              candidates=[dict(symbol=c["f"]["symbol"], side=c["side"], tech_score=c["score"],
                               components=c["components"], state=c["final"]["state"],
                               final_score=c["final"]["final_score"], gates=c["final"]["gates"],
                               reject_reasons=c["final"]["reject_reasons"], wait_reasons=c["final"]["wait_reasons"],
                               plan={k: (r2(v) if isinstance(v, (int, float)) else v)
                                     for k, v in c["f"]["plans"][c["side"]].items() if k != "pattern"},
                               pattern=c["f"]["plans"][c["side"]]["pattern"],
                               derivatives=(c["der"] or {}).get("deriv"),
                               best_strike=({k: v for k, v in c["der"]["best"].items()} if c.get("der") and c["der"].get("best") else None),
                               buyer_checks=buyer_checks(c))
                          for c in ranked])
    if ranked:
        pd.DataFrame([buyer_checks_row(c) for c in ranked]).to_csv(os.path.join(run_dir, "buyer_checks.csv"), index=False)
    with open(os.path.join(run_dir, "report.json"), "w", encoding="utf-8") as fh:
        json.dump(js, fh, indent=2, default=lambda o: None if (isinstance(o, float) and math.isnan(o)) else str(o))
    use_color = cfg.color and sys.stdout.isatty() and os.getenv("NO_COLOR") is None
    if use_color and os.name == "nt":
        os.system("")                                # enables ANSI colours in Windows terminals
    print("\n" + render_text(view, Style(use_color)) + "\n")
    print(f"  Open in browser : {os.path.abspath(html_path)}")
    print(f"  Buyer checks    : {os.path.abspath(os.path.join(run_dir, 'buyer_checks.csv'))}")
    print(f"  IV history      : {os.path.abspath(os.path.join(cfg.cache_dir, 'iv_history'))}")
    print(f"  Chain snapshots : {os.path.abspath(os.path.join(cfg.cache_dir, 'chain_snapshots'))}"
          + ("" if cfg.chain_snapshots else "  (switched off)"))
    print(f"  All files       : {os.path.abspath(run_dir)}\n")
    return ctx


def collect_iv(cfg: Config) -> None:
    """Daily job: ATM IV of the nearest usable expiry for EVERY F&O stock -> IV history + chain snapshot.
    Run once a day (ideally ~15:00-15:25 IST) so the IV percentile has data for every stock, not only
    for the stocks that happen to be shortlisted."""
    now = now_ist()
    ux = UpstoxClient(cfg.upstox_token, cfg.upstox_rps, cfg.upstox_rpm, cfg.upstox_r30m)
    if not ux.authed:
        raise SystemExit("--collect-iv needs an Upstox token (option chains)")
    universe = [u for u in build_universe(cfg) if u.get("options_available") and u.get("opt_expiries")]
    out = []

    def job(u):
        sym = u["symbol"]
        exps = [e for e in u["opt_expiries"] if (e - now.date()).days >= cfg.min_dte]
        if not exps:
            return dict(symbol=sym, status="no expiry")
        e = exps[0]
        try:
            ch, cspot = parse_chain(ux.option_chain(u["instrument_key"], e), cfg, now, e)
        except UpstoxAuthError:
            raise
        except Exception as ex:
            return dict(symbol=sym, status=f"chain failed: {ex}")
        if ch.empty or not isnum(cspot):
            return dict(symbol=sym, status="empty chain")
        save_chain_snapshot(cfg, sym, e, ch, cspot, now)
        ca = chain_analytics(ch, cspot)
        s_ = iv_stats(cfg, sym, now.date(), ca.get("atm_iv"), (e - now.date()).days, e)
        return dict(symbol=sym, status="ok", expiry=str(e), atm_iv=r2(s_["atm_iv"]), iv_percentile=r2(s_["ivp"], 1),
                    iv_rank=r2(s_["ivr"], 1), history_days=s_["n_days"], ivp_check=s_["status"])

    with ThreadPoolExecutor(max_workers=max(1, int(cfg.workers)), thread_name_prefix="iv") as ex:
        for k, row in enumerate(ex.map(job, universe), 1):
            out.append(row)
            if k % 25 == 0:
                log.info("IV collected for %d/%d stocks", k, len(universe))
    os.makedirs(cfg.out_dir, exist_ok=True)
    path = os.path.join(cfg.out_dir, f"iv_collect_{now:%Y%m%d_%H%M}.csv")
    df = pd.DataFrame(out)
    df.to_csv(path, index=False)
    ok = df[df["status"] == "ok"] if "status" in df else df
    print(f"\n  IV collected for {len(ok)}/{len(universe)} F&O stocks on {now:%d-%b-%Y %H:%M}")
    if len(ok):
        ready = int((ok["history_days"] >= cfg.ivp_min_days).sum())
        print(f"  Stocks with >= {cfg.ivp_min_days} days of IV history (IV percentile APPLIED): {ready}")
        top = ok.dropna(subset=["iv_percentile"]).sort_values("iv_percentile")
        if len(top):
            print("  Cheapest IV vs own history :", ", ".join(f"{r.symbol} {r.iv_percentile:.0f}" for r in top.head(8).itertuples()))
            print("  Richest IV vs own history  :", ", ".join(f"{r.symbol} {r.iv_percentile:.0f}" for r in top.tail(8).itertuples()))
    print(f"  Summary   : {os.path.abspath(path)}")
    print(f"  History   : {os.path.abspath(os.path.join(cfg.cache_dir, 'iv_history'))}")
    print(f"  Snapshots : {os.path.abspath(os.path.join(cfg.cache_dir, 'chain_snapshots'))}\n")


SETTINGS_FILE = "settings.json"


def apply_settings_file(ap: argparse.ArgumentParser) -> Optional[str]:
    """v5.8: optional settings.json (next to the script or in the current folder) with your own defaults, e.g.
         {"capital": 1500000, "min_one_lot": true, "fallback_risk": 0.5}
    Keys are the option names with '_' instead of '-'. Anything typed on the command line still wins.
    The access token is NOT read from here - keep it in upstox_token.txt or UPSTOX_ACCESS_TOKEN."""
    for folder in (os.getcwd(), os.path.dirname(os.path.abspath(__file__))):
        path = os.path.join(folder, SETTINGS_FILE)
        if not os.path.exists(path):
            continue
        try:
            with open(path, encoding="utf-8") as fh:
                raw = json.load(fh)
        except Exception as e:
            raise SystemExit(f"{path} is not valid JSON ({e}). Example: {{\"capital\": 1500000, \"min_one_lot\": true}}")
        known = {act.dest for act in ap._actions}
        vals = {str(k).strip().lstrip("-").replace("-", "_"): v for k, v in raw.items()}
        vals = {("timeframe" if k == "timeframe" else k): v for k, v in vals.items()}
        bad = sorted(k for k in vals if k not in known or k in ("token", "help"))
        if bad:
            raise SystemExit(f"{path}: unknown or not allowed setting(s): {', '.join(bad)}. "
                             f"Use option names such as capital, min_one_lot, fallback_risk, top, max_risk.")
        ap.set_defaults(**vals)
        return f"Defaults from {path}: " + ", ".join(f"{k}={v}" for k, v in vals.items())
    return None


def main(argv=None):
    ap = argparse.ArgumentParser(description="SMART STOCKALPHA+ v6.0 F&O stock & option strike engine")
    ap.add_argument("timeframe_pos", nargs="?", metavar="TIMEFRAME",
                    help="15min | 30min | 1hour | 1day (also: 15m, 30m, 1h, 1hr, 60min, 1d, daily)")
    ap.add_argument("--timeframe", "-t", help="same as the positional TIMEFRAME")
    ap.add_argument("--bars", type=int, help="override: number of candles to download (default = calculated)")
    ap.add_argument("--days", type=int, help="override: calendar days to download")
    ap.add_argument("--show-plan", action="store_true", help="print how many bars/days each timeframe needs, then exit")
    ap.add_argument("--token", help=f"Upstox access token (else env UPSTOX_ACCESS_TOKEN, else {TOKEN_FILE})")
    ap.add_argument("--symbols", help="comma-separated subset, e.g. RELIANCE,SBIN")
    ap.add_argument("--max-symbols", type=int)
    ap.add_argument("--top", type=int, default=15, help="candidates sent to the option-chain stage (default 15)")
    ap.add_argument("--leaders", type=int, default=10, help="rows in the MOMENTUM LEADERS list (default 10, 0 = off)")
    ap.add_argument("--no-paper-test", action="store_true", help="hide the SHORT-PULLBACK paper-test section")
    ap.add_argument("--paper-review", action="store_true", help="score every logged paper-test signal and exit")
    ap.add_argument("--min-validate-days", type=int, default=180,
                    help="shortest backtest period that may be VALIDATED (default 180)")
    ap.add_argument("--min-one-lot", action=argparse.BooleanOptionalAction, default=False,
                    help="buy 1 lot when the risk budget is too small but 1 lot risks <= --max-risk "
                         "(--no-min-one-lot switches it off when settings.json turns it on)")
    ap.add_argument("--holding-days", type=int, help="default depends on timeframe (15m:2, 30m:3, 1H:5, 1D:10)")
    ap.add_argument("--min-score", type=float, help="minimum technical score (default 55, or the calibrated value)")
    ap.add_argument("--backtest", action="store_true", help="replay history, measure results and calibrate the rules")
    ap.add_argument("--test-days", type=int, help="backtest period in calendar days (default 15m:90 30m:150 1H:365 1D:1095)")
    ap.add_argument("--step", type=int, default=1, help="backtest: evaluate every Nth bar (faster, less precise)")
    ap.add_argument("--cost", type=float, default=0.10, help="backtest: round-trip cost + slippage in %% of price")
    ap.add_argument("--no-calibration", action="store_true", help="ignore any saved calibration in live scans")
    ap.add_argument("--min-rr", type=float, default=2.0)
    ap.add_argument("--max-spread", type=float, default=3.0)
    ap.add_argument("--min-option-rr", type=float, default=1.25,
                    help="minimum modelled option R:R to T2 after theta (default 1.25; v5.9 used 1.5)")
    ap.add_argument("--workers", type=int, default=4, help="parallel worker threads (default 4)")
    ap.add_argument("--upstox-rps", type=float, default=8.0, help="max Upstox requests/sec across all threads")
    ap.add_argument("--upstox-rpm", type=float, default=400.0, help="max Upstox requests per rolling minute")
    ap.add_argument("--upstox-r30m", type=float, default=1800.0, help="max Upstox requests per rolling 30 minutes")
    ap.add_argument("--settle-buffer", type=int, default=4,
                    help="square off options this many sessions before expiry (physical settlement), default 4")
    ap.add_argument("--no-ban-check", action="store_true", help="do not check the NSE F&O ban list")
    ap.add_argument("--no-event-check", action="store_true", help="do not check results / board-meeting dates")
    ap.add_argument("--out", default="output")
    ap.add_argument("--cache", default="cache")
    ap.add_argument("--no-cache", action="store_true")
    ap.add_argument("--log-level", default="INFO")
    ap.add_argument("--no-color", action="store_true", help="plain console output (no colours)")
    ap.add_argument("--capital", type=float, default=500000.0, help="trading capital in Rs for the Kelly lot size (default 500000)")
    ap.add_argument("--kelly-fraction", type=float, default=0.25, help="fraction of full Kelly (default 0.25)")
    ap.add_argument("--max-risk", type=float, default=2.0, help="max %% of capital risked per trade (default 2)")
    ap.add_argument("--fallback-risk", type=float, default=0.5, help="%% risk per trade when no validated backtest (default 0.5)")
    ap.add_argument("--max-ivp", type=float, default=80.0, help="block buying at/above this IV percentile (default 80)")
    ap.add_argument("--ivp-min-days", type=int, default=20, help="IV history days before the IV percentile is applied (default 20)")
    ap.add_argument("--min-vol-edge", type=float, default=-25.0,
                    help="block strikes whose (forecast vol - IV)/IV is below this %% (default -25)")
    ap.add_argument("--strong-score", type=float, default=75.0,
                    help="score that (with CONFIRMING derivatives) overrides the IV checks (default 75)")
    ap.add_argument("--collect-iv", action="store_true", help="save today's ATM IV + option chain for ALL F&O stocks, then exit")
    ap.add_argument("--no-chain-snapshot", action="store_true", help="do not save option-chain snapshots")
    ap.add_argument("--vol-model", default="blend", choices=VOL_MODELS,
                    help="volatility model for expected move / IV check (default blend; legacy = v5.5)")
    settings_note = apply_settings_file(ap)               # v5.8: your own defaults from settings.json
    a = ap.parse_args(argv)
    tf_text = a.timeframe or a.timeframe_pos or "1hour"
    try:
        tf = parse_timeframe(tf_text)
    except ValueError as e:
        ap.error(str(e))
    if a.show_plan:
        for t in TIMEFRAMES.values():
            print(format_plan(data_plan(t, 0.10, a.bars if t is tf else None, a.days if t is tf else None)) + "\n")
        return
    try:                                              # avoid UnicodeEncodeError on older Windows consoles
        sys.stdout.reconfigure(errors="replace")
    except Exception:
        pass
    logging.basicConfig(level=getattr(logging, a.log_level.upper(), logging.INFO),
                        format="%(asctime)s %(levelname)-7s [%(threadName)s] %(message)s", datefmt="%H:%M:%S")

    class _Redact(logging.Filter):
        def filter(self, record):
            record.msg = redact(record.getMessage())
            record.args = ()
            return True

    for hnd in logging.getLogger().handlers:
        hnd.addFilter(_Redact())
    if settings_note:
        log.info(settings_note)
    token, token_src = load_token(a.token)
    try:
        check_instrument_key(NIFTY_UPSTOX_KEY)
    except ValueError as e:
        ap.error(f"NIFTY_UPSTOX_KEY is wrong: {e}")
    if token and ("|" in token or not _JWT_RE.fullmatch(token)):
        log.warning("The access token does not look like an Upstox token (expected a long 'eyJ...' string)")
    log.info("Upstox token: %s", f"loaded from {token_src}" if token else "not set - technical scan only")
    cfg = Config(upstox_token=token, top_n=a.top, leaders_n=a.leaders, min_one_lot=a.min_one_lot,
                 paper_test=not a.no_paper_test, min_validate_days=a.min_validate_days,
                 holding_days=a.holding_days,
                 timeframe=tf.key, bars=a.bars, lookback_days=a.days,
                 min_tech_score=a.min_score if a.min_score is not None else 55.0,
                 min_score_from_user=a.min_score is not None, test_days=a.test_days, bt_step=a.step,
                 bt_cost_pct=a.cost, use_calibration=not a.no_calibration, min_rr=a.min_rr, max_spread_pct=a.max_spread, out_dir=a.out,
                 min_option_rr=a.min_option_rr,
                 cache_dir=a.cache, no_cache=a.no_cache, max_symbols=a.max_symbols,
                 workers=a.workers, upstox_rps=a.upstox_rps, upstox_rpm=a.upstox_rpm, upstox_r30m=a.upstox_r30m,
                 settle_buffer_days=a.settle_buffer, check_ban=not a.no_ban_check,
                 check_events=not a.no_event_check, color=not a.no_color, vol_model=a.vol_model,
                 capital=a.capital, kelly_fraction=a.kelly_fraction, max_risk_pct=a.max_risk,
                 fallback_risk_pct=a.fallback_risk, max_ivp=a.max_ivp, ivp_min_days=a.ivp_min_days,
                 min_vol_edge=a.min_vol_edge / 100, strong_signal_score=a.strong_score,
                 chain_snapshots=not a.no_chain_snapshot,
                 symbols=[s.strip() for s in a.symbols.split(",")] if a.symbols else None)
    if a.paper_review:                                       # v5.9
        paper_review(cfg)
        return
    if a.collect_iv:
        collect_iv(cfg)
        return
    if a.backtest:
        run_backtest(cfg)
        return
    run(cfg)


if __name__ == "__main__":
    main()
