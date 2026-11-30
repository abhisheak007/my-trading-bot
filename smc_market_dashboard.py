import os
import json
import urllib.parse
import urllib.request
import datetime as dt
import numpy as np
import pandas as pd
import yfinance as yf
import feedparser
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="BluePeak SMC Terminal",
    page_icon="💎",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ---------------------------------------------------------------------------
# Premium Blue & White Institutional Styling
# ---------------------------------------------------------------------------
st.markdown(
    """
    <style>
    .stApp {
        background-color: #F4F7FB;
        color: #0B2545;
    }
    .block-container {
        padding-top: 0.9rem;
        padding-bottom: 1.5rem;
        max-width: 1440px;
    }
    .hero-banner {
        background: linear-gradient(135deg, #0B2545 0%, #16498C 55%, #1D63DC 100%);
        padding: 16px 22px;
        border-radius: 16px;
        color: #FFFFFF;
        box-shadow: 0 10px 28px rgba(11, 37, 69, 0.16);
        margin-bottom: 12px;
    }
    .hero-title {
        font-size: 1.5rem;
        font-weight: 700;
        letter-spacing: -0.02em;
        margin: 0;
        color: #FFFFFF;
    }
    .hero-sub {
        font-size: 0.88rem;
        color: #DBEAFE;
        margin-top: 4px;
    }
    div[data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1px solid #DCE6F5;
        border-radius: 14px;
        padding: 10px 14px;
        box-shadow: 0 4px 14px rgba(15, 45, 95, 0.05);
    }
    div[data-testid="stMetricLabel"] {
        color: #475569;
        font-weight: 600;
        font-size: 0.78rem;
    }
    div[data-testid="stMetricValue"] {
        color: #0B2545;
        font-size: 1.22rem;
        font-weight: 700;
    }
    .setup-card {
        background: linear-gradient(90deg, #EBF3FF 0%, #FFFFFF 100%);
        border-left: 5px solid #1D63DC;
        border-top: 1px solid #D3E2FA;
        border-right: 1px solid #D3E2FA;
        border-bottom: 1px solid #D3E2FA;
        padding: 13px 16px;
        border-radius: 12px;
        color: #0B2545;
        margin: 8px 0 10px 0;
        box-shadow: 0 3px 10px rgba(29, 99, 220, 0.07);
    }
    .roadmap-card {
        background: #FFFFFF;
        border: 1px solid #DCE6F5;
        border-top: 4px solid #1D63DC;
        padding: 13px 16px;
        border-radius: 12px;
        color: #0B2545;
        margin: 6px 0 10px 0;
        box-shadow: 0 3px 12px rgba(15, 45, 95, 0.05);
    }
    .ai-verdict-card {
        background: linear-gradient(90deg, #F0F9FF 0%, #FFFFFF 100%);
        border-left: 5px solid #0284C7;
        border: 1px solid #BAE6FD;
        padding: 13px 16px;
        border-radius: 12px;
        color: #0B2545;
        margin: 8px 0 12px 0;
        box-shadow: 0 3px 10px rgba(2, 132, 199, 0.08);
    }
    .wa-share-btn {
        display: inline-block;
        width: 100%;
        text-align: center;
        background: linear-gradient(135deg, #16A34A 0%, #15803D 100%);
        color: #FFFFFF !important;
        text-decoration: none;
        padding: 12px 14px;
        border-radius: 12px;
        font-weight: 700;
        font-size: 0.92rem;
        box-shadow: 0 4px 12px rgba(22, 163, 74, 0.25);
        margin-top: 8px;
    }
    .wa-share-btn:hover {
        opacity: 0.92;
    }
    .stButton > button[kind="primary"] {
        background: linear-gradient(135deg, #1D63DC 0%, #134074 100%);
        color: #FFFFFF;
        border: none;
        border-radius: 10px;
        font-weight: 600;
        box-shadow: 0 4px 12px rgba(29, 99, 220, 0.25);
    }
    .stButton > button[kind="secondary"] {
        background-color: #FFFFFF;
        color: #0B2545;
        border: 1px solid #CBD9EE;
        border-radius: 10px;
        font-weight: 600;
    }
    .stButton > button[kind="secondary"]:hover {
        border-color: #1D63DC;
        color: #1D63DC;
        background-color: #F0F6FF;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Core Markets & Trending Watchlist
# ---------------------------------------------------------------------------
CORE_MARKETS = {
    "Nifty 50": "^NSEI",
    "Sensex": "^BSESN",
    "Bank Nifty": "^NSEBANK",
    "XAU/USD (Gold)": "GC=F",
    "Bitcoin": "BTC-USD",
}

TRENDING_UNIVERSE = [
    ("Reliance", "RELIANCE.NS"),
    ("HDFC Bank", "HDFCBANK.NS"),
    ("Tata Motors", "TATAMOTORS.NS"),
    ("Infosys", "INFY.NS"),
    ("TCS", "TCS.NS"),
    ("SBI", "SBIN.NS"),
    ("ICICI Bank", "ICICIBANK.NS"),
    ("Bharti Airtel", "BHARTIARTL.NS"),
    ("ITC", "ITC.NS"),
    ("Larsen & Toubro", "LT.NS"),
    ("Bajaj Finance", "BAJFINANCE.NS"),
    ("Axis Bank", "AXISBANK.NS"),
]

DEFAULT_RSS_FEEDS = {
    "Economic Times Markets": "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms",
    "Moneycontrol Top News": "https://www.moneycontrol.com/rss/MCtopnews.xml",
    "Investing.com Market News": "https://www.investing.com/rss/news_25.rss",
    "Yahoo Finance (Ticker)": "https://feeds.finance.yahoo.com/rss/2.0/headline?s={ticker}&region=US&lang=en-US",
}

BULLISH_WORDS = {
    "surge", "rally", "gain", "gains", "bullish", "breakout", "high", "record",
    "beat", "beats", "growth", "upgrade", "buy", "strong", "soar", "jump",
    "positive", "profit", "outperform", "rebound", "recovery", "boom",
}
BEARISH_WORDS = {
    "drop", "fall", "falls", "plunge", "bearish", "crash", "low", "miss",
    "misses", "decline", "downgrade", "sell", "weak", "slump", "tumble",
    "negative", "loss", "underperform", "recession", "risk", "fear", "warn",
}


def get_global_gemini_key() -> tuple[str, bool]:
    """Read Gemini API key from Streamlit Secrets or environment so it works for all browsers/users."""
    try:
        secret_val = str(st.secrets.get("GEMINI_API_KEY", "")).strip()
        if secret_val:
            return secret_val, True
    except Exception:
        pass
    env_val = os.getenv("GEMINI_API_KEY", "").strip()
    if env_val:
        return env_val, True
    return "", False


def call_gemini_text(prompt: str, api_key: str) -> str:
    payload = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
    last_err = ""
    for model_id in ("gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-2.5-flash-lite"):
        try:
            endpoint = (
                "https://generativelanguage.googleapis.com/v1beta/models/"
                f"{model_id}:generateContent?key={api_key.strip()}"
            )
            req = urllib.request.Request(
                endpoint, data=payload, headers={"Content-Type": "application/json"}, method="POST"
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            return data["candidates"][0]["content"]["parts"][0]["text"]
        except Exception as err:
            last_err = str(err)
            continue
    return f"Gemini unavailable: {last_err}"


# ---------------------------------------------------------------------------
# Data Fetching & On-Demand Gemini AI Analysis
# ---------------------------------------------------------------------------
@st.cache_data(ttl=5)
def fetch_ohlcv(ticker: str, interval: str, period: str) -> pd.DataFrame:
    df = yf.download(ticker, interval=interval, period=period, progress=False, auto_adjust=False)
    if df.empty:
        return df
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = [col[0] for col in df.columns]
    df = df.dropna(subset=["Open", "High", "Low", "Close"]).copy()
    if df.index.tz is not None:
        df.index = df.index.tz_convert("Asia/Kolkata").tz_localize(None)
    return df


@st.cache_data(ttl=60)
def scan_trending_stocks() -> pd.DataFrame:
    tickers = [t for _, t in TRENDING_UNIVERSE]
    name_map = {t: name for name, t in TRENDING_UNIVERSE}
    rows = []
    try:
        data = yf.download(tickers, period="5d", interval="1d", group_by="ticker", progress=False, auto_adjust=False)
        for t in tickers:
            try:
                sub = data[t] if len(tickers) > 1 else data
                sub = sub.dropna(subset=["Close"])
                if len(sub) < 2:
                    continue
                prev_close = float(sub["Close"].iloc[-2])
                last_close = float(sub["Close"].iloc[-1])
                pct = ((last_close - prev_close) / prev_close) * 100.0
                avg_vol = float(sub["Volume"].iloc[:-1].mean()) if "Volume" in sub else 0.0
                last_vol = float(sub["Volume"].iloc[-1]) if "Volume" in sub else 0.0
                vol_ratio = (last_vol / avg_vol) if avg_vol > 0 else 1.0
                rows.append({
                    "Stock": name_map[t],
                    "Ticker": t,
                    "Price": round(last_close, 2),
                    "Change %": round(pct, 2),
                    "Vol Surge": round(vol_ratio, 2),
                })
            except Exception:
                continue
    except Exception:
        pass
    if not rows:
        return pd.DataFrame()
    out = pd.DataFrame(rows)
    out["AbsMove"] = out["Change %"].abs()
    out = out.sort_values(by=["AbsMove", "Vol Surge"], ascending=False).drop(columns=["AbsMove"])
    return out.reset_index(drop=True)


@st.cache_data(ttl=300)
def fetch_news(ticker: str, feed_choice: str, limit: int = 10) -> list[dict]:
    url = DEFAULT_RSS_FEEDS[feed_choice].format(ticker=ticker)
    parsed = feedparser.parse(url)
    items = []
    for entry in parsed.entries[:limit]:
        title = entry.get("title", "").strip()
        link = entry.get("link", "")
        published = entry.get("published", entry.get("updated", ""))
        words = set(title.lower().replace(",", "").replace(".", "").split())
        bull_hits = len(words & BULLISH_WORDS)
        bear_hits = len(words & BEARISH_WORDS)
        sentiment = "Bullish" if bull_hits > bear_hits else ("Bearish" if bear_hits > bull_hits else "Neutral")
        items.append({"title": title, "link": link, "published": published, "sentiment": sentiment})
    return items


def summarize_news_with_gemini(headlines_tuple: tuple[str, ...], ticker: str, api_key: str, lang_mode: str) -> str:
    if not headlines_tuple or not api_key:
        return ""
    headlines = "\n".join(f"- {h}" for h in headlines_tuple[:10])
    lang_instruction = (
        "Write in simple Telugu-English mix (Tenglish using English letters, e.g., 'Ee roju market bullish ga undi...')."
        if lang_mode == "Tenglish (Telugu + English)"
        else "Write in crisp, simple English."
    )
    prompt = (
        f"You are a trading analyst. {lang_instruction} "
        f"Summarize the main market drivers and overall short-term bias (Bullish, Bearish, or Neutral) "
        f"for {ticker} in 3 short bullet points based strictly on these headlines:\n{headlines}"
    )
    return call_gemini_text(prompt, api_key)


def analyze_upcoming_market_with_gemini(
    label: str,
    ticker: str,
    interval: str,
    last_price: float,
    trend: str,
    zone: str,
    live_candle_desc: str,
    roadmap_json: str,
    headlines_tuple: tuple[str, ...],
    api_key: str,
    lang_mode: str,
) -> str:
    if not api_key:
        return ""
    lang_instruction = (
        "Reply in simple Telugu-English mix (Tenglish using English letters)."
        if lang_mode == "Tenglish (Telugu + English)"
        else "Reply in crisp, simple English."
    )
    headlines = "\n".join(f"- {h}" for h in headlines_tuple[:5])
    prompt = (
        f"You are an expert Smart Money Concepts (SMC) analyst guiding a trader on the UPCOMING market move. {lang_instruction}\n"
        f"Tell the trader what is forming right now and where to wait for the next trade in 3 short lines:\n"
        f"1. Present Forming Move & Confidence (High / Medium / Wait)\n"
        f"2. Exact Upcoming Entry Zone to wait for (Buy Zone or Sell Zone) + why\n"
        f"3. Liquidity Trap / Invalidation warning.\n\n"
        f"Market: {label} ({ticker}) on {interval} | Current Live Price: {last_price}\n"
        f"Order Flow: {trend} | Dealing Zone: {zone}\n"
        f"Forming Candle Momentum: {live_candle_desc}\n"
        f"Upcoming Roadmap Levels: {roadmap_json}\n"
        f"Top News:\n{headlines}"
    )
    return call_gemini_text(prompt, api_key)


def build_whatsapp_share_url(label: str, ticker: str, interval: str, last_price: float, smc: dict) -> str:
    setup = smc["setup"]
    roadmap = smc["roadmap"]
    if setup:
        text = (
            f"📊 *SMC Trade Plan: {label}* ({ticker} | {interval})\n"
            f"🎯 Signal: *{setup['direction']}* ({setup['status']})\n"
            f"💰 Live Price: {last_price:,.2f}\n"
            f"✅ Entry: *{setup['entry']:,.2f}*\n"
            f"🛑 Stop-Loss: *{setup['sl']:,.2f}*\n"
            f"🎯 Target 1: *{setup['tp1']:,.2f}*\n"
            f"🎯 Target 2: *{setup['tp2']:,.2f}*\n"
            f"⚖️ R:R = {setup['rr']} : 1"
        )
    else:
        text = (
            f"🔮 *Upcoming SMC Watchlist: {label}* ({ticker} | {interval})\n"
            f"💰 Live Price: {last_price:,.2f} | Flow: {smc['trend']}\n"
            f"🟢 Next Buy Zone: {roadmap['buy_zone']}\n"
            f"🔴 Next Sell Zone: {roadmap['sell_zone']}"
        )
    return f"https://wa.me/?text={urllib.parse.quote(text)}"


# ---------------------------------------------------------------------------
# Forward-Looking Smart Money Concepts (SMC) Engine
# ---------------------------------------------------------------------------
def compute_atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    hl = df["High"] - df["Low"]
    hc = (df["High"] - df["Close"].shift(1)).abs()
    lc = (df["Low"] - df["Close"].shift(1)).abs()
    tr = pd.concat([hl, hc, lc], axis=1).max(axis=1)
    return tr.rolling(period, min_periods=1).mean()


def detect_swings(df: pd.DataFrame, lookback: int = 5) -> tuple[list[dict], list[dict]]:
    sh, sl = [], []
    highs, lows, idx = df["High"].values, df["Low"].values, df.index
    for i in range(lookback, len(df) - lookback):
        wh = highs[i - lookback : i + lookback + 1]
        wl = lows[i - lookback : i + lookback + 1]
        if highs[i] == np.max(wh) and np.sum(wh == highs[i]) == 1:
            sh.append({"pos": i, "time": idx[i], "price": float(highs[i])})
        if lows[i] == np.min(wl) and np.sum(wl == lows[i]) == 1:
            sl.append({"pos": i, "time": idx[i], "price": float(lows[i])})
    return sh, sl


def detect_smc(df: pd.DataFrame, swing_lookback: int = 5, rr_min: float = 2.0, atr_mult: float = 0.15) -> dict:
    df = df.copy()
    df["ATR"] = compute_atr(df)
    swing_highs, swing_lows = detect_swings(df, swing_lookback)

    fvgs = []
    for i in range(2, len(df)):
        h2, l2 = float(df["High"].iloc[i - 2]), float(df["Low"].iloc[i - 2])
        hc, lc = float(df["High"].iloc[i]), float(df["Low"].iloc[i])
        if h2 < lc:
            mit = bool((df["Low"].iloc[i + 1 :] <= h2).any()) if i + 1 < len(df) else False
            fvgs.append({"type": "Bullish FVG", "start": df.index[i - 2], "end": df.index[-1], "bottom": h2, "top": lc, "ce": (h2 + lc) / 2.0, "mitigated": mit})
        elif l2 > hc:
            mit = bool((df["High"].iloc[i + 1 :] >= l2).any()) if i + 1 < len(df) else False
            fvgs.append({"type": "Bearish FVG", "start": df.index[i - 2], "end": df.index[-1], "bottom": hc, "top": l2, "ce": (hc + l2) / 2.0, "mitigated": mit})

    structure_events = []
    trend = "Neutral"
    last_sh = swing_highs[0] if swing_highs else None
    last_sl = swing_lows[0] if swing_lows else None
    sh_i, sl_i = 0, 0
    for i in range(swing_lookback, len(df)):
        while sh_i < len(swing_highs) and swing_highs[sh_i]["pos"] < i:
            last_sh = swing_highs[sh_i]
            sh_i += 1
        while sl_i < len(swing_lows) and swing_lows[sl_i]["pos"] < i:
            last_sl = swing_lows[sl_i]
            sl_i += 1
        c = float(df["Close"].iloc[i])
        if last_sh and c > last_sh["price"] and i > last_sh["pos"]:
            lbl = "CHoCH" if trend == "Bearish" else "BOS"
            trend = "Bullish"
            structure_events.append({"pos": i, "origin_time": last_sh["time"], "time": df.index[i], "price": last_sh["price"], "direction": "Bullish", "label": lbl})
            last_sh = None
        elif last_sl and c < last_sl["price"] and i > last_sl["pos"]:
            lbl = "CHoCH" if trend == "Bullish" else "BOS"
            trend = "Bearish"
            structure_events.append({"pos": i, "origin_time": last_sl["time"], "time": df.index[i], "price": last_sl["price"], "direction": "Bearish", "label": lbl})
            last_sl = None

    order_blocks = []
    for ev in structure_events:
        pos = ev["pos"]
        win = df.iloc[max(0, pos - 12) : pos]
        if ev["direction"] == "Bullish":
            cands = win[win["Close"] < win["Open"]]
            if not cands.empty:
                row = cands.iloc[-1]
                mit = bool((df["Low"].iloc[pos + 1 :] < float(row["Low"])).any()) if pos + 1 < len(df) else False
                order_blocks.append({"type": "Bullish OB", "start": cands.index[-1], "end": df.index[-1], "bottom": float(row["Low"]), "top": float(row["High"]), "mitigated": mit})
        else:
            cands = win[win["Close"] > win["Open"]]
            if not cands.empty:
                row = cands.iloc[-1]
                mit = bool((df["High"].iloc[pos + 1 :] > float(row["High"])).any()) if pos + 1 < len(df) else False
                order_blocks.append({"type": "Bearish OB", "start": cands.index[-1], "end": df.index[-1], "bottom": float(row["Low"]), "top": float(row["High"]), "mitigated": mit})

    sweeps = []
    for sh in swing_highs[-6:]:
        after = df.iloc[sh["pos"] + 1 : min(len(df), sh["pos"] + 35)]
        bars = after[(after["High"] > sh["price"]) & (after["Close"] < sh["price"])]
        if not bars.empty:
            sweeps.append({"type": "Bearish Sweep", "time": bars.index[0], "price": float(bars["High"].iloc[0])})
    for sl in swing_lows[-6:]:
        after = df.iloc[sl["pos"] + 1 : min(len(df), sl["pos"] + 35)]
        bars = after[(after["Low"] < sl["price"]) & (after["Close"] > sl["price"])]
        if not bars.empty:
            sweeps.append({"type": "Bullish Sweep", "time": bars.index[0], "price": float(bars["Low"].iloc[0])})

    inducements = []
    if len(swing_lows) >= 2 and trend == "Bullish":
        minor_sl = swing_lows[-1]
        after = df.iloc[minor_sl["pos"] + 1 :]
        sweep_time = after[after["Low"] < minor_sl["price"]].index[0] if not after.empty and (after["Low"] < minor_sl["price"]).any() else df.index[-1]
        inducements.append({"type": "Bullish IDM", "start": minor_sl["time"], "end": sweep_time, "price": minor_sl["price"]})
    if len(swing_highs) >= 2 and trend == "Bearish":
        minor_sh = swing_highs[-1]
        after = df.iloc[minor_sh["pos"] + 1 :]
        sweep_time = after[after["High"] > minor_sh["price"]].index[0] if not after.empty and (after["High"] > minor_sh["price"]).any() else df.index[-1]
        inducements.append({"type": "Bearish IDM", "start": minor_sh["time"], "end": sweep_time, "price": minor_sh["price"]})

    recent_high = float(df["High"].tail(60).max())
    recent_low = float(df["Low"].tail(60).min())
    equilibrium = (recent_high + recent_low) / 2.0
    last_close = float(df["Close"].iloc[-1])
    last_open = float(df["Open"].iloc[-1])
    atr_val = float(df["ATR"].iloc[-1])
    zone = "Discount (Buy Zone)" if last_close < equilibrium else "Premium (Sell Zone)"

    candle_dir = "Bullish" if last_close >= last_open else "Bearish"
    last_3_move = last_close - float(df["Close"].iloc[-4]) if len(df) >= 4 else 0.0
    live_candle_desc = f"Live candle is {candle_dir}; 3-bar momentum: {last_3_move:+.2f} | ATR: {atr_val:.2f}"

    ote_buy_high = round(recent_high - 0.618 * (recent_high - recent_low), 2)
    ote_buy_low = round(recent_high - 0.786 * (recent_high - recent_low), 2)
    ote_sell_low = round(recent_low + 0.618 * (recent_high - recent_low), 2)
    ote_sell_high = round(recent_low + 0.786 * (recent_high - recent_low), 2)

    bull_obs = [o for o in order_blocks if o["type"] == "Bullish OB" and not o["mitigated"] and o["bottom"] <= last_close]
    bear_obs = [o for o in order_blocks if o["type"] == "Bearish OB" and not o["mitigated"] and o["top"] >= last_close]
    bull_fvgs = [f for f in fvgs if f["type"] == "Bullish FVG" and not f["mitigated"] and f["bottom"] <= last_close]
    bear_fvgs = [f for f in fvgs if f["type"] == "Bearish FVG" and not f["mitigated"] and f["top"] >= last_close]

    if bull_obs:
        d_ref = bull_obs[-1]
        buy_entry, buy_sl = round(d_ref["top"], 2), round(d_ref["bottom"] - atr_mult * atr_val, 2)
        buy_label = "Unmitigated Bullish OB"
    elif bull_fvgs:
        d_ref = bull_fvgs[-1]
        buy_entry, buy_sl = round(d_ref["ce"], 2), round(d_ref["bottom"] - atr_mult * atr_val, 2)
        buy_label = "Bullish FVG (50% CE)"
    else:
        buy_entry, buy_sl = ote_buy_high, round(ote_buy_low - atr_mult * atr_val, 2)
        buy_label = "OTE Discount Zone (0.618-0.786)"

    if bear_obs:
        s_ref = bear_obs[-1]
        sell_entry, sell_sl = round(s_ref["bottom"], 2), round(s_ref["top"] + atr_mult * atr_val, 2)
        sell_label = "Unmitigated Bearish OB"
    elif bear_fvgs:
        s_ref = bear_fvgs[-1]
        sell_entry, sell_sl = round(s_ref["ce"], 2), round(s_ref["top"] + atr_mult * atr_val, 2)
        sell_label = "Bearish FVG (50% CE)"
    else:
        sell_entry, sell_sl = ote_sell_low, round(ote_sell_high + atr_mult * atr_val, 2)
        sell_label = "OTE Premium Zone (0.618-0.786)"

    dist_buy_pct = abs(last_close - buy_entry) / last_close * 100.0
    dist_sell_pct = abs(sell_entry - last_close) / last_close * 100.0

    roadmap = {
        "bsl_target": round(recent_high, 2),
        "ssl_target": round(recent_low, 2),
        "buy_zone": f"{buy_entry:,.2f} (SL {buy_sl:,.2f}) via {buy_label}",
        "sell_zone": f"{sell_entry:,.2f} (SL {sell_sl:,.2f}) via {sell_label}",
        "buy_entry": buy_entry,
        "buy_sl": buy_sl,
        "sell_entry": sell_entry,
        "sell_sl": sell_sl,
        "dist_buy_pct": round(dist_buy_pct, 2),
        "dist_sell_pct": round(dist_sell_pct, 2),
    }

    setup = None
    reasons = []
    checks = {
        "Order Flow Aligned": False,
        "Discount/Premium Zone": False,
        "Liquidity Sweep / IDM": False,
        "Active OB / OTE Zone": False,
    }

    if trend == "Bullish":
        checks["Order Flow Aligned"] = True
        reasons.append("Bullish Order Flow")
        if last_close < equilibrium:
            checks["Discount/Premium Zone"] = True
            reasons.append("Discount Zone (<50%)")
        if any("Bullish" in s["type"] for s in sweeps) or inducements:
            checks["Liquidity Sweep / IDM"] = True
            reasons.append("Sweep / IDM Confirmed")
        checks["Active OB / OTE Zone"] = True
        reasons.append(buy_label)

        risk = max(buy_entry - buy_sl, atr_val * 0.5)
        tp1 = buy_entry + rr_min * risk
        tp2 = max(recent_high, buy_entry + (rr_min + 1.0) * risk)
        status = "LIVE TRIGGER ZONE" if dist_buy_pct <= 0.25 else f"WAIT FOR PULLBACK ({dist_buy_pct:.2f}% away)"
        setup = {
            "direction": "BUY / LONG",
            "status": status,
            "basis": buy_label,
            "entry": round(buy_entry, 2),
            "sl": round(buy_sl, 2),
            "tp1": round(tp1, 2),
            "tp2": round(tp2, 2),
            "rr": round((tp2 - buy_entry) / risk, 2),
            "score": min(5, len(reasons)),
            "reasons": reasons,
        }
    elif trend == "Bearish":
        checks["Order Flow Aligned"] = True
        reasons.append("Bearish Order Flow")
        if last_close >= equilibrium:
            checks["Discount/Premium Zone"] = True
            reasons.append("Premium Zone (>50%)")
        if any("Bearish" in s["type"] for s in sweeps) or inducements:
            checks["Liquidity Sweep / IDM"] = True
            reasons.append("Sweep / IDM Confirmed")
        checks["Active OB / OTE Zone"] = True
        reasons.append(sell_label)

        risk = max(sell_sl - sell_entry, atr_val * 0.5)
        tp1 = sell_entry - rr_min * risk
        tp2 = min(recent_low, sell_entry - (rr_min + 1.0) * risk)
        status = "LIVE TRIGGER ZONE" if dist_sell_pct <= 0.25 else f"WAIT FOR RALLY ({dist_sell_pct:.2f}% away)"
        setup = {
            "direction": "SELL / SHORT",
            "status": status,
            "basis": sell_label,
            "entry": round(sell_entry, 2),
            "sl": round(sell_sl, 2),
            "tp1": round(tp1, 2),
            "tp2": round(tp2, 2),
            "rr": round((sell_entry - tp2) / risk, 2),
            "score": min(5, len(reasons)),
            "reasons": reasons,
        }

    return {
        "df": df,
        "trend": trend,
        "zone": zone,
        "equilibrium": equilibrium,
        "live_candle_desc": live_candle_desc,
        "roadmap": roadmap,
        "fvgs": fvgs,
        "order_blocks": order_blocks,
        "structure_events": structure_events,
        "sweeps": sweeps,
        "inducements": inducements,
        "checks": checks,
        "setup": setup,
    }


# ---------------------------------------------------------------------------
# TradingView Lightweight Charts (Hands-Free Pinch/Scroll Zoom & Pan)
# ---------------------------------------------------------------------------
def render_tradingview_chart(
    smc: dict,
    is_mobile: bool,
    show_ob: bool,
    show_fvg: bool,
    show_sweeps: bool,
    show_structure: bool,
) -> None:
    df = smc["df"].copy()
    df = df[~df.index.duplicated(keep="last")].sort_index()

    candles = []
    volumes = []
    for ts, row in df.iterrows():
        t_sec = int(ts.timestamp())
        o, h, l, c = float(row["Open"]), float(row["High"]), float(row["Low"]), float(row["Close"])
        candles.append({"time": t_sec, "open": round(o, 2), "high": round(h, 2), "low": round(l, 2), "close": round(c, 2)})
        if "Volume" in df.columns and not pd.isna(row["Volume"]):
            volumes.append({
                "time": t_sec,
                "value": float(row["Volume"]),
                "color": "rgba(0, 168, 107, 0.35)" if c >= o else "rgba(225, 29, 72, 0.35)",
            })

    markers = []
    if show_structure:
        for ev in smc["structure_events"][-6:]:
            is_bull = ev["direction"] == "Bullish"
            markers.append({
                "time": int(ev["time"].timestamp()),
                "position": "aboveBar" if is_bull else "belowBar",
                "color": "#1D63DC" if ev["label"] == "BOS" else "#7C3AED",
                "shape": "arrowUp" if is_bull else "arrowDown",
                "text": ev["label"],
            })
    if show_sweeps:
        for sw in smc["sweeps"][-5:]:
            is_bull = "Bullish" in sw["type"]
            markers.append({
                "time": int(sw["time"].timestamp()),
                "position": "belowBar" if is_bull else "aboveBar",
                "color": "#D97706",
                "shape": "circle",
                "text": "Sweep",
            })
    markers.sort(key=lambda m: m["time"])

    price_lines = []
    setup = smc["setup"]
    roadmap = smc["roadmap"]
    if setup:
        price_lines.extend([
            {"price": setup["entry"], "color": "#1D63DC", "lineWidth": 2, "lineStyle": 0, "title": "ENTRY"},
            {"price": setup["sl"], "color": "#DC2626", "lineWidth": 2, "lineStyle": 2, "title": "STOP LOSS"},
            {"price": setup["tp1"], "color": "#059669", "lineWidth": 1, "lineStyle": 3, "title": "TP1"},
            {"price": setup["tp2"], "color": "#047857", "lineWidth": 2, "lineStyle": 0, "title": "TP2"},
        ])
    price_lines.extend([
        {"price": roadmap["bsl_target"], "color": "#64748B", "lineWidth": 1, "lineStyle": 3, "title": "BSL High"},
        {"price": roadmap["ssl_target"], "color": "#64748B", "lineWidth": 1, "lineStyle": 3, "title": "SSL Low"},
    ])

    if show_ob:
        for ob in [o for o in smc["order_blocks"] if not o["mitigated"]][-2:]:
            col = "#00875A" if "Bullish" in ob["type"] else "#D92D20"
            price_lines.append({"price": round(ob["top"], 2), "color": col, "lineWidth": 1, "lineStyle": 1, "title": f"{ob['type']} Top"})
            price_lines.append({"price": round(ob["bottom"], 2), "color": col, "lineWidth": 1, "lineStyle": 1, "title": f"{ob['type']} Low"})

    if show_fvg:
        for fvg in [f for f in smc["fvgs"] if not f["mitigated"]][-2:]:
            col = "#2563EB" if "Bullish" in fvg["type"] else "#D97706"
            price_lines.append({"price": round(fvg["ce"], 2), "color": col, "lineWidth": 1, "lineStyle": 3, "title": f"{fvg['type']} 50%"})

    if show_sweeps:
        for idm in smc["inducements"][-1:]:
            price_lines.append({"price": round(idm["price"], 2), "color": "#D97706", "lineWidth": 1, "lineStyle": 2, "title": "IDM"})

    chart_height = 460 if is_mobile else 640
    initial_bars = 35 if is_mobile else 60

    html_code = f"""
    <!DOCTYPE html>
    <html>
    <head>
      <script src="https://unpkg.com/lightweight-charts@4.2.0/dist/lightweight-charts.standalone.production.js"></script>
      <style>
        body {{ margin: 0; padding: 0; background: #FFFFFF; font-family: Inter, -apple-system, sans-serif; }}
        .tv-toolbar {{
          display: flex; justify-content: space-between; align-items: center;
          padding: 8px 12px; background: #F8FAFC; border-bottom: 1px solid #DCE6F5;
          font-size: 12px; color: #0B2545;
        }}
        .tv-btns button {{
          background: #FFFFFF; border: 1px solid #CBD9EE; color: #0B2545;
          padding: 4px 10px; border-radius: 6px; cursor: pointer; font-weight: 600; margin-left: 6px;
        }}
        .tv-btns button:hover {{ border-color: #1D63DC; color: #1D63DC; }}
        #tv-chart {{ width: 100%; height: {chart_height}px; }}
      </style>
    </head>
    <body>
      <div class="tv-toolbar">
        <span><b>TradingView Interactive Chart</b> — Scroll/Pinch to Zoom • Drag to Pan • Double-Click Axis to Auto-Fit</span>
        <div class="tv-btns">
          <button onclick="zoomBars(30)">Zoom In</button>
          <button onclick="zoomBars(80)">Zoom Out</button>
          <button onclick="chart.timeScale().fitContent()">Fit All</button>
        </div>
      </div>
      <div id="tv-chart"></div>
      <script>
        const candles = {json.dumps(candles)};
        const volumes = {json.dumps(volumes)};
        const markers = {json.dumps(markers)};
        const priceLines = {json.dumps(price_lines)};

        const chart = LightweightCharts.createChart(document.getElementById('tv-chart'), {{
          layout: {{ background: {{ color: '#FFFFFF' }}, textColor: '#0B2545' }},
          grid: {{ vertLines: {{ color: '#EBF1FA' }}, horzLines: {{ color: '#EBF1FA' }} }},
          crosshair: {{ mode: LightweightCharts.CrosshairMode.Normal }},
          rightPriceScale: {{ borderColor: '#DCE6F5' }},
          timeScale: {{ borderColor: '#DCE6F5', timeVisible: true, secondsVisible: false }},
          handleScroll: {{ mouseWheel: true, pressedMouseMove: true, horzTouchDrag: true, vertTouchDrag: true }},
          handleScale: {{ axisPressedMouseMove: true, mouseWheel: true, pinch: true }},
        }});

        const candleSeries = chart.addCandlestickSeries({{
          upColor: '#00A86B',
          downColor: '#E11D48',
          borderUpColor: '#006644',
          borderDownColor: '#991B1B',
          wickUpColor: '#006644',
          wickDownColor: '#991B1B',
        }});
        candleSeries.setData(candles);

        if (volumes.length > 0) {{
          const volSeries = chart.addHistogramSeries({{
            priceFormat: {{ type: 'volume' }},
            priceScaleId: '',
          }});
          volSeries.priceScale().applyOptions({{ scaleMargins: {{ top: 0.84, bottom: 0 }} }});
          volSeries.setData(volumes);
        }}

        if (markers.length > 0) {{
          candleSeries.setMarkers(markers);
        }}

        priceLines.forEach(pl => {{
          candleSeries.createPriceLine({{
            price: pl.price,
            color: pl.color,
            lineWidth: pl.lineWidth,
            lineStyle: pl.lineStyle,
            axisLabelVisible: true,
            title: pl.title,
          }});
        }});

        function zoomBars(count) {{
          const total = candles.length;
          if (total > count) {{
            chart.timeScale().setVisibleLogicalRange({{ from: total - count, to: total + 2 }});
          }} else {{
            chart.timeScale().fitContent();
          }}
        }}
        zoomBars({initial_bars});

        window.addEventListener('resize', () => {{
          chart.applyOptions({{ width: document.getElementById('tv-chart').clientWidth }});
        }});
      </script>
    </body>
    </html>
    """
    components.html(html_code, height=chart_height + 46, scrolling=False)


# ---------------------------------------------------------------------------
# App State, Global API Key Resolution & Hero Header
# ---------------------------------------------------------------------------
if "active_label" not in st.session_state:
    st.session_state.active_label = "Nifty 50"
if "active_ticker" not in st.session_state:
    st.session_state.active_ticker = "^NSEI"
if "ai_trade_verdict" not in st.session_state:
    st.session_state.ai_trade_verdict = ""
if "ai_news_summary" not in st.session_state:
    st.session_state.ai_news_summary = ""

global_gemini_key, has_global_key = get_global_gemini_key()

st.markdown(
    """
    <div class="hero-banner">
        <p class="hero-title">💎 BluePeak SMC &amp; AI Terminal</p>
        <div class="hero-sub">TradingView Interactive Charts • Forward-Looking SMC Roadmap • On-Demand Gemini AI • 1-Click WhatsApp Share</div>
    </div>
    """,
    unsafe_allow_html=True,
)

top_m1, top_m2, top_m3, top_m4 = st.columns([1.4, 1.0, 1.2, 0.9])
view_mode = top_m1.radio("Layout Mode", ["💻 Desktop View", "📱 Mobile View"], horizontal=True, label_visibility="collapsed")
is_mobile = "Mobile" in view_mode
interval = top_m2.selectbox("Timeframe", ["1m", "5m", "15m", "1h"], index=1, label_visibility="collapsed")
refresh_sec = top_m3.selectbox("Auto-Refresh", ["Off", "5 sec", "10 sec", "30 sec"], index=2, label_visibility="collapsed")
if top_m4.button("🔄 Refresh", use_container_width=True):
    st.cache_data.clear()

period_map = {"1m": "1d", "5m": "5d", "15m": "1mo", "1h": "3mo"}
period = period_map[interval]

if is_mobile:
    r1 = st.columns(3)
    r2 = st.columns(3)
    all_slots = r1 + r2
else:
    all_slots = st.columns(len(CORE_MARKETS) + 1)

for idx, (m_name, m_ticker) in enumerate(CORE_MARKETS.items()):
    btn_type = "primary" if st.session_state.active_ticker == m_ticker else "secondary"
    if all_slots[idx].button(m_name, use_container_width=True, type=btn_type):
        st.session_state.active_label = m_name
        st.session_state.active_ticker = m_ticker
        st.session_state.ai_trade_verdict = ""
        st.session_state.ai_news_summary = ""
        st.rerun()

with all_slots[-1]:
    custom_t = st.text_input("Custom", placeholder="SBIN.NS", label_visibility="collapsed").strip().upper()
    if custom_t and custom_t != st.session_state.active_ticker:
        st.session_state.active_label = custom_t
        st.session_state.active_ticker = custom_t
        st.session_state.ai_trade_verdict = ""
        st.session_state.ai_news_summary = ""

with st.sidebar:
    st.header("⚙️ Chart & AI Settings")
    swing_lookback = st.slider("Swing Sensitivity", 3, 10, 5)
    rr_min = st.slider("Minimum R:R (Target 1)", 1.5, 4.0, 2.0, 0.5)
    atr_mult = st.slider("Stop-Loss ATR Buffer", 0.05, 0.50, 0.15, 0.05)

    show_ob = st.checkbox("Show Order Blocks (OB)", value=True)
    show_fvg = st.checkbox("Show Fair Value Gaps (FVG)", value=True)
    show_structure = st.checkbox("Show BOS / CHoCH Markers", value=True)
    show_sweeps = st.checkbox("Show IDM & Fake Breakouts", value=True)

    st.divider()
    st.subheader("💰 Position Size Calculator")
    capital = st.number_input("Trading Capital (₹ / $)", min_value=1000, value=50000, step=5000)
    risk_pct = st.slider("Risk per Trade (%)", 0.5, 5.0, 1.0, 0.5)

    st.divider()
    st.subheader("🤖 Gemini AI (On-Demand)")
    feed_choice = st.selectbox("News Feed", list(DEFAULT_RSS_FEEDS.keys()))
    news_lang = st.selectbox("AI Language", ["Tenglish (Telugu + English)", "English"])
    if has_global_key:
        st.success("✅ Gemini AI Ready for All Browsers (Secrets)")
        gemini_key = global_gemini_key
    else:
        gemini_key = st.text_input("Gemini Free API Key (or set in Streamlit Secrets)", type="password", value="")


def render_live_terminal() -> None:
    ticker = st.session_state.active_ticker
    label = st.session_state.active_label
    df = fetch_ohlcv(ticker, interval, period)
    if df.empty:
        st.warning(f"No live data returned for `{ticker}` on `{interval}` right now.")
        return

    smc = detect_smc(df, swing_lookback=swing_lookback, rr_min=rr_min, atr_mult=atr_mult)
    news_items = fetch_news(ticker, feed_choice)
    last_price = float(df["Close"].iloc[-1])
    prev_price = float(df["Close"].iloc[-2]) if len(df) > 1 else last_price
    delta = last_price - prev_price

    if is_mobile:
        m1, m2 = st.columns(2)
        m1.metric(f"{label}", f"{last_price:,.2f}", f"{delta:+,.2f}")
        m2.metric("Order Flow", smc["trend"])
        m3, m4 = st.columns(2)
        m3.metric("Zone", smc["zone"])
        m4.metric("Live Sync", dt.datetime.now().strftime("%H:%M:%S"))
    else:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric(f"{label} ({ticker})", f"{last_price:,.2f}", f"{delta:+,.2f}")
        m2.metric("Order Flow", smc["trend"])
        m3.metric("Dealing Zone", smc["zone"])
        m4.metric("Live Sync", dt.datetime.now().strftime("%H:%M:%S"))

    setup = smc["setup"]
    roadmap = smc["roadmap"]
    wa_url = build_whatsapp_share_url(label, ticker, interval, last_price, smc)

    if setup:
        risk_per_unit = max(abs(setup["entry"] - setup["sl"]), 0.01)
        risk_amount = capital * (risk_pct / 100.0)
        qty = int(risk_amount // risk_per_unit)

        st.markdown(
            f"<div class='setup-card'><b>🎯 {setup['direction']}</b> — <b>{setup['status']}</b> "
            f"&nbsp;|&nbsp; Confluence: <b>{setup['score']}/5</b> &nbsp;|&nbsp; Qty: <b>{max(qty, 1)}</b> "
            f"&nbsp;|&nbsp; {', '.join(setup['reasons'])}</div>",
            unsafe_allow_html=True,
        )

        if is_mobile:
            s1, s2 = st.columns(2)
            s1.metric("Upcoming Entry", f"{setup['entry']:,.2f}")
            s2.metric("Stop-Loss", f"{setup['sl']:,.2f}")
            s3, s4 = st.columns(2)
            s3.metric("Target 1", f"{setup['tp1']:,.2f}")
            s4.metric(f"Target 2 (R:R {setup['rr']})", f"{setup['tp2']:,.2f}")
            st.markdown(f'<a class="wa-share-btn" href="{wa_url}" target="_blank">📲 Share on WhatsApp</a>', unsafe_allow_html=True)
        else:
            col_metrics, col_wa = st.columns([4.2, 1.2])
            with col_metrics:
                s1, s2, s3, s4, s5 = st.columns(5)
                s1.metric("Upcoming Entry", f"{setup['entry']:,.2f}")
                s2.metric("Stop-Loss", f"{setup['sl']:,.2f}")
                s3.metric("Target 1", f"{setup['tp1']:,.2f}")
                s4.metric("Target 2", f"{setup['tp2']:,.2f}")
                s5.metric("Reward : Risk", f"{setup['rr']} : 1")
            with col_wa:
                st.markdown(f'<a class="wa-share-btn" href="{wa_url}" target="_blank">📲 Share on WhatsApp</a>', unsafe_allow_html=True)
    else:
        st.info("⏳ Neutral Order Flow right now. Use the Upcoming Market Roadmap below to plan your next Buy/Sell zone.")
        st.markdown(f'<a class="wa-share-btn" href="{wa_url}" target="_blank">📲 Share Update on WhatsApp</a>', unsafe_allow_html=True)

    st.markdown(
        f"<div class='roadmap-card'><b>🔮 Upcoming Market Roadmap (Where to Trade Next):</b><br>"
        f"🟢 <b>Next Buy Zone:</b> {roadmap['buy_zone']} &nbsp;<i>({roadmap['dist_buy_pct']}% below live price)</i><br>"
        f"🔴 <b>Next Sell Zone:</b> {roadmap['sell_zone']} &nbsp;<i>({roadmap['dist_sell_pct']}% above live price)</i><br>"
        f"🧲 <b>Liquidity Magnets:</b> Upper BSL <code>{roadmap['bsl_target']:,.2f}</code> &nbsp;|&nbsp; Lower SSL <code>{roadmap['ssl_target']:,.2f}</code></div>",
        unsafe_allow_html=True,
    )

    # On-Demand Gemini AI Button (never runs automatically during live refresh)
    ai_col1, ai_col2 = st.columns([2, 3])
    with ai_col1:
        if st.button("🤖 Analyze Market with Gemini AI", use_container_width=True, type="primary"):
            if not gemini_key:
                st.warning("Add `GEMINI_API_KEY` in Streamlit Secrets or the sidebar first.")
            else:
                with st.spinner("Gemini AI is analyzing the forming chart..."):
                    headlines_t = tuple(n["title"] for n in news_items)
                    roadmap_str = json.dumps({"setup": setup, "roadmap": roadmap})
                    st.session_state.ai_trade_verdict = analyze_upcoming_market_with_gemini(
                        label, ticker, interval, round(last_price, 2), smc["trend"], smc["zone"],
                        smc["live_candle_desc"], roadmap_str, headlines_t, gemini_key, news_lang,
                    )
    with ai_col2:
        if st.session_state.ai_trade_verdict and st.button("Clear AI Analysis", use_container_width=False):
            st.session_state.ai_trade_verdict = ""

    if st.session_state.ai_trade_verdict:
        st.markdown(
            f"<div class='ai-verdict-card'><b>🤖 Gemini AI Upcoming Trade Suggestion</b><br>{st.session_state.ai_trade_verdict}</div>",
            unsafe_allow_html=True,
        )

    chk_cols = st.columns(2 if is_mobile else 4)
    for idx, (cname, passed) in enumerate(smc["checks"].items()):
        chk_cols[idx % (2 if is_mobile else 4)].write(f"{'✅' if passed else '⏳'} **{cname}**")

    # TradingView Lightweight Interactive Chart
    render_tradingview_chart(smc, is_mobile, show_ob, show_fvg, show_sweeps, show_structure)


run_every_map = {"Off": None, "5 sec": 5, "10 sec": 10, "30 sec": 30}
run_every_val = run_every_map[refresh_sec]

if hasattr(st, "fragment") and run_every_val is not None:
    @st.fragment(run_every=run_every_val)
    def live_section() -> None:
        render_live_terminal()

    live_section()
else:
    render_live_terminal()

tab_trending, tab_news = st.tabs(["🔥 Today's Trending Stocks", "🤖 Gemini AI & Daily News"])

with tab_trending:
    st.caption("Click any trending stock to load its live TradingView-style SMC chart and upcoming Entry/SL/Target zones.")
    trend_df = scan_trending_stocks()
    if trend_df.empty:
        st.write("Trending scan unavailable right now.")
    else:
        for _, row in trend_df.iterrows():
            if is_mobile:
                c1, c2 = st.columns([2, 1])
                chg_icon = "🟢" if row["Change %"] >= 0 else "🔴"
                c1.write(f"**{row['Stock']}** | ₹{row['Price']:,.2f} | {chg_icon} {row['Change %']:+.2f}%")
                if c2.button("Chart", key=f"btn_{row['Ticker']}", use_container_width=True):
                    st.session_state.active_label = row["Stock"]
                    st.session_state.active_ticker = row["Ticker"]
                    st.session_state.ai_trade_verdict = ""
                    st.rerun()
            else:
                c_name, c_price, c_chg, c_vol, c_btn = st.columns([2, 1.2, 1.2, 1.2, 1.2])
                c_name.write(f"**{row['Stock']}** (`{row['Ticker']}`)")
                c_price.write(f"₹{row['Price']:,.2f}")
                chg_icon = "🟢" if row["Change %"] >= 0 else "🔴"
                c_chg.write(f"{chg_icon} {row['Change %']:+.2f}%")
                c_vol.write(f"Vol: {row['Vol Surge']}x")
                if c_btn.button("View Chart", key=f"btn_{row['Ticker']}", use_container_width=True):
                    st.session_state.active_label = row["Stock"]
                    st.session_state.active_ticker = row["Ticker"]
                    st.session_state.ai_trade_verdict = ""
                    st.rerun()

with tab_news:
    news_items = fetch_news(st.session_state.active_ticker, feed_choice)
    if st.button("🤖 Summarize News with Gemini AI", type="primary"):
        if not gemini_key:
            st.warning("Save `GEMINI_API_KEY` in Streamlit Secrets or the sidebar first.")
        elif news_items:
            headlines_t = tuple(n["title"] for n in news_items)
            with st.spinner("Gemini AI is reading today's market news..."):
                st.session_state.ai_news_summary = summarize_news_with_gemini(
                    headlines_t, st.session_state.active_ticker, gemini_key, news_lang
                )
    if st.session_state.ai_news_summary:
        st.success(st.session_state.ai_news_summary)

    bull_c = sum(1 for n in news_items if n["sentiment"] == "Bullish")
    bear_c = sum(1 for n in news_items if n["sentiment"] == "Bearish")
    st.markdown(f"**Headline Sentiment:** 🟢 {bull_c} Bullish | 🔴 {bear_c} Bearish | ⚪ {len(news_items) - bull_c - bear_c} Neutral")
    for item in news_items:
        badge = "🟢" if item["sentiment"] == "Bullish" else ("🔴" if item["sentiment"] == "Bearish" else "⚪")
        st.markdown(f"{badge} **[{item['title']}]({item['link']})** — *{item['published']}*")
