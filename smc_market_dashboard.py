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


def get_secret_or_env(key: str) -> str:
    val = os.getenv(key, "")
    if val:
        return val
    try:
        return str(st.secrets.get(key, ""))
    except Exception:
        return ""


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
# Data Fetching, Gemini AI Market & News Analysis, WhatsApp Share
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


@st.cache_data(ttl=300)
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


@st.cache_data(ttl=90)
def analyze_trade_with_gemini(
    label: str,
    ticker: str,
    interval: str,
    last_price: float,
    trend: str,
    zone: str,
    setup_json: str,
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
        f"You are an expert Smart Money Concepts (SMC) trading coach. {lang_instruction}\n"
        f"Evaluate this live setup and give the trader a clear confidence verdict (High / Medium / Wait) in 3 short lines:\n"
        f"1. Confidence & Action (Take Trade / Wait for Pullback / Skip)\n"
        f"2. Why (combine the SMC technicals + news mood)\n"
        f"3. One key risk warning.\n\n"
        f"Market: {label} ({ticker}) on {interval} | Live Price: {last_price}\n"
        f"Order Flow: {trend} | Dealing Zone: {zone}\n"
        f"SMC Setup: {setup_json}\n"
        f"Top Headlines:\n{headlines}"
    )
    return call_gemini_text(prompt, api_key)


def build_whatsapp_share_url(label: str, ticker: str, interval: str, last_price: float, smc: dict) -> str:
    setup = smc["setup"]
    if setup:
        text = (
            f"📊 *SMC Trade Setup: {label}* ({ticker} | {interval})\n"
            f"🎯 Signal: *{setup['direction']}* ({setup['score']}/5 Confluence)\n"
            f"📌 Basis: {setup['basis']}\n"
            f"💰 Live Price: {last_price:,.2f}\n"
            f"✅ Entry: *{setup['entry']:,.2f}*\n"
            f"🛑 Stop-Loss: *{setup['sl']:,.2f}*\n"
            f"🎯 Target 1: *{setup['tp1']:,.2f}*\n"
            f"🎯 Target 2: *{setup['tp2']:,.2f}*\n"
            f"⚖️ R:R = {setup['rr']} : 1"
        )
    else:
        text = (
            f"📊 *SMC Market Update: {label}* ({ticker} | {interval})\n"
            f"💰 Price: {last_price:,.2f}\n"
            f"📈 Order Flow: {smc['trend']} | Zone: {smc['zone']}\n"
            f"⏳ Waiting for clean OB/FVG setup."
        )
    return f"https://wa.me/?text={urllib.parse.quote(text)}"


# ---------------------------------------------------------------------------
# Smart Money Concepts (SMC) Engine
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
            structure_events.append({
                "pos": i,
                "origin_time": last_sh["time"],
                "time": df.index[i],
                "price": last_sh["price"],
                "direction": "Bullish",
                "label": lbl,
            })
            last_sh = None
        elif last_sl and c < last_sl["price"] and i > last_sl["pos"]:
            lbl = "CHoCH" if trend == "Bullish" else "BOS"
            trend = "Bearish"
            structure_events.append({
                "pos": i,
                "origin_time": last_sl["time"],
                "time": df.index[i],
                "price": last_sl["price"],
                "direction": "Bearish",
                "label": lbl,
            })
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
    zone = "Discount (Buy Zone)" if last_close < equilibrium else "Premium (Sell Zone)"
    atr_val = float(df["ATR"].iloc[-1])

    bull_obs = [o for o in order_blocks if o["type"] == "Bullish OB" and not o["mitigated"]]
    bear_obs = [o for o in order_blocks if o["type"] == "Bearish OB" and not o["mitigated"]]
    bull_fvgs = [f for f in fvgs if f["type"] == "Bullish FVG" and not f["mitigated"]]
    bear_fvgs = [f for f in fvgs if f["type"] == "Bearish FVG" and not f["mitigated"]]

    setup = None
    reasons = []
    checks = {
        "Order Flow Aligned": False,
        "Discount/Premium Zone": False,
        "Liquidity Sweep / IDM": False,
        "Active OB or FVG": False,
    }

    if trend == "Bullish" and (bull_obs or bull_fvgs):
        checks["Order Flow Aligned"] = True
        reasons.append("Bullish Order Flow")
        if last_close < equilibrium:
            checks["Discount/Premium Zone"] = True
            reasons.append("Discount Zone (<50%)")
        if any("Bullish" in s["type"] for s in sweeps) or inducements:
            checks["Liquidity Sweep / IDM"] = True
            reasons.append("Sweep / IDM Confirmed")
        checks["Active OB or FVG"] = True

        if bull_obs:
            ref = bull_obs[-1]
            entry, sl, basis = ref["top"], ref["bottom"] - atr_mult * atr_val, "Bullish Order Block"
        else:
            ref = bull_fvgs[-1]
            entry, sl, basis = ref["ce"], ref["bottom"] - atr_mult * atr_val, "Bullish FVG (50%)"
        reasons.append(basis)
        risk = max(entry - sl, atr_val * 0.5)
        tp1 = entry + rr_min * risk
        tp2 = max(recent_high, entry + (rr_min + 1.0) * risk)
        setup = {
            "direction": "BUY / LONG",
            "basis": basis,
            "entry": round(entry, 2),
            "sl": round(sl, 2),
            "tp1": round(tp1, 2),
            "tp2": round(tp2, 2),
            "rr": round((tp2 - entry) / risk, 2),
            "score": min(5, len(reasons)),
            "reasons": reasons,
        }
    elif trend == "Bearish" and (bear_obs or bear_fvgs):
        checks["Order Flow Aligned"] = True
        reasons.append("Bearish Order Flow")
        if last_close >= equilibrium:
            checks["Discount/Premium Zone"] = True
            reasons.append("Premium Zone (>50%)")
        if any("Bearish" in s["type"] for s in sweeps) or inducements:
            checks["Liquidity Sweep / IDM"] = True
            reasons.append("Sweep / IDM Confirmed")
        checks["Active OB or FVG"] = True

        if bear_obs:
            ref = bear_obs[-1]
            entry, sl, basis = ref["bottom"], ref["top"] + atr_mult * atr_val, "Bearish Order Block"
        else:
            ref = bear_fvgs[-1]
            entry, sl, basis = ref["ce"], ref["top"] + atr_mult * atr_val, "Bearish FVG (50%)"
        reasons.append(basis)
        risk = max(sl - entry, atr_val * 0.5)
        tp1 = entry - rr_min * risk
        tp2 = min(recent_low, entry - (rr_min + 1.0) * risk)
        setup = {
            "direction": "SELL / SHORT",
            "basis": basis,
            "entry": round(entry, 2),
            "sl": round(sl, 2),
            "tp1": round(tp1, 2),
            "tp2": round(tp2, 2),
            "rr": round((entry - tp2) / risk, 2),
            "score": min(5, len(reasons)),
            "reasons": reasons,
        }

    return {
        "df": df,
        "trend": trend,
        "zone": zone,
        "equilibrium": equilibrium,
        "fvgs": fvgs,
        "order_blocks": order_blocks,
        "structure_events": structure_events,
        "sweeps": sweeps,
        "inducements": inducements,
        "checks": checks,
        "setup": setup,
    }


# ---------------------------------------------------------------------------
# Responsive Dual-Mode Chart (Mobile 440px vs Desktop 720px)
# ---------------------------------------------------------------------------
def build_clear_chart(
    smc: dict,
    label: str,
    candle_count: int,
    is_mobile: bool,
    show_ob: bool,
    show_fvg: bool,
    show_sweeps: bool,
    show_structure: bool,
) -> go.Figure:
    effective_candles = min(candle_count, 35) if is_mobile else candle_count
    df = smc["df"].tail(effective_candles)
    x_start, x_end = df.index[0], df.index[-1]

    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.02, row_heights=[0.86, 0.14])

    fig.add_trace(
        go.Candlestick(
            x=df.index,
            open=df["Open"],
            high=df["High"],
            low=df["Low"],
            close=df["Close"],
            name=label,
            increasing=dict(line=dict(color="#006644", width=1.6), fillcolor="#00A86B"),
            decreasing=dict(line=dict(color="#991B1B", width=1.6), fillcolor="#E11D48"),
        ),
        row=1,
        col=1,
    )

    if "Volume" in df.columns:
        vol_colors = ["rgba(0, 168, 107, 0.35)" if c >= o else "rgba(225, 29, 72, 0.35)" for c, o in zip(df["Close"], df["Open"])]
        fig.add_trace(go.Bar(x=df.index, y=df["Volume"], marker_color=vol_colors, name="Volume"), row=2, col=1)

    if show_ob:
        for ob in [o for o in smc["order_blocks"] if not o["mitigated"]][-2:]:
            sx = max(ob["start"], x_start)
            is_bull = "Bullish" in ob["type"]
            col = "rgba(0, 168, 107, 0.15)" if is_bull else "rgba(225, 29, 72, 0.15)"
            border = "#00875A" if is_bull else "#D92D20"
            fig.add_shape(type="rect", x0=sx, x1=x_end, y0=ob["bottom"], y1=ob["top"], fillcolor=col, line=dict(color=border, width=1.4), row=1, col=1)
            fig.add_annotation(
                x=sx, y=ob["top"] if is_bull else ob["bottom"],
                text=f" {ob['type']} ", showarrow=False, xanchor="left",
                yanchor="bottom" if is_bull else "top",
                font=dict(color=border, size=10 if is_mobile else 11), bgcolor="rgba(255,255,255,0.85)",
                row=1, col=1,
            )

    if show_fvg:
        for fvg in [f for f in smc["fvgs"] if not f["mitigated"]][-2:]:
            sx = max(fvg["start"], x_start)
            is_bull = "Bullish" in fvg["type"]
            col = "rgba(29, 99, 220, 0.14)" if is_bull else "rgba(245, 158, 11, 0.15)"
            txt_col = "#1D63DC" if is_bull else "#B45309"
            fig.add_shape(type="rect", x0=sx, x1=x_end, y0=fvg["bottom"], y1=fvg["top"], fillcolor=col, line=dict(color=txt_col, width=0.8, dash="dot"), row=1, col=1)
            fig.add_annotation(
                x=sx, y=fvg["ce"],
                text=f" {fvg['type']} ", showarrow=False, xanchor="left",
                font=dict(color=txt_col, size=10 if is_mobile else 11), bgcolor="rgba(255,255,255,0.8)",
                row=1, col=1,
            )

    if show_structure:
        visible_events = [e for e in smc["structure_events"] if e["time"] >= x_start][-3:]
        for ev in visible_events:
            sx = max(ev["origin_time"], x_start)
            line_col = "#1D63DC" if ev["label"] == "BOS" else "#7C3AED"
            fig.add_shape(type="line", x0=sx, x1=ev["time"], y0=ev["price"], y1=ev["price"], line=dict(color=line_col, width=1.8, dash="dash"), row=1, col=1)
            fig.add_annotation(
                x=ev["time"], y=ev["price"],
                text=f" {ev['label']} ", showarrow=False, xanchor="right",
                yanchor="bottom" if ev["direction"] == "Bullish" else "top",
                font=dict(color="#FFFFFF", size=10), bgcolor=line_col,
                row=1, col=1,
            )

    if show_sweeps:
        for idm in smc["inducements"][-2:]:
            sx = max(idm["start"], x_start)
            ex = max(idm["end"], sx)
            fig.add_shape(type="line", x0=sx, x1=ex, y0=idm["price"], y1=idm["price"], line=dict(color="#D97706", width=1.6, dash="dot"), row=1, col=1)
            fig.add_annotation(x=sx, y=idm["price"], text=" IDM ", showarrow=False, xanchor="left", yanchor="top", font=dict(color="#FFFFFF", size=10), bgcolor="#D97706", row=1, col=1)

        recent_sweeps = [s for s in smc["sweeps"] if s["time"] >= x_start][-3:]
        if recent_sweeps:
            fig.add_trace(
                go.Scatter(
                    x=[s["time"] for s in recent_sweeps],
                    y=[s["price"] for s in recent_sweeps],
                    mode="markers+text",
                    marker=dict(symbol="diamond", size=11, color="#1D63DC", line=dict(color="#FFFFFF", width=2)),
                    text=["Sweep" for _ in recent_sweeps],
                    textposition="top center",
                    textfont=dict(color="#0B2545", size=11),
                    name="Fake Breakout",
                ),
                row=1,
                col=1,
            )

    setup = smc["setup"]
    if setup:
        badge_size = 10 if is_mobile else 12
        fig.add_hline(y=setup["entry"], line_color="#1D63DC", line_width=2.3, annotation_text=f" ENT {setup['entry']:,.2f} ", annotation_position="right", annotation_bgcolor="#1D63DC", annotation_font=dict(color="#FFFFFF", size=badge_size), row=1, col=1)
        fig.add_hline(y=setup["sl"], line_color="#DC2626", line_width=2.0, line_dash="dash", annotation_text=f" SL {setup['sl']:,.2f} ", annotation_position="right", annotation_bgcolor="#DC2626", annotation_font=dict(color="#FFFFFF", size=badge_size), row=1, col=1)
        fig.add_hline(y=setup["tp1"], line_color="#059669", line_width=1.6, line_dash="dot", annotation_text=f" TP1 {setup['tp1']:,.2f} ", annotation_position="right", annotation_bgcolor="#059669", annotation_font=dict(color="#FFFFFF", size=badge_size), row=1, col=1)
        fig.add_hline(y=setup["tp2"], line_color="#047857", line_width=2.3, annotation_text=f" TP2 {setup['tp2']:,.2f} ", annotation_position="right", annotation_bgcolor="#047857", annotation_font=dict(color="#FFFFFF", size=badge_size), row=1, col=1)

    fig.update_layout(
        template="plotly_white",
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(color="#0B2545", size=11 if is_mobile else 13),
        height=440 if is_mobile else 700,
        margin=dict(l=6, r=88 if is_mobile else 125, t=24, b=10),
        xaxis_rangeslider_visible=False,
        legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="left", x=0),
        dragmode="pan",
    )
    fig.update_xaxes(gridcolor="#EBF1FA", showline=True, linecolor="#DCE6F5")
    fig.update_yaxes(side="right", gridcolor="#EBF1FA", showline=True, linecolor="#DCE6F5", tickfont=dict(size=10 if is_mobile else 12))
    return fig


# ---------------------------------------------------------------------------
# App State & Hero Header with Dual-Mode Selector
# ---------------------------------------------------------------------------
if "active_label" not in st.session_state:
    st.session_state.active_label = "Nifty 50"
if "active_ticker" not in st.session_state:
    st.session_state.active_ticker = "^NSEI"

st.markdown(
    """
    <div class="hero-banner">
        <p class="hero-title">💎 BluePeak SMC &amp; AI Terminal</p>
        <div class="hero-sub">Dual Mobile/Desktop Preview • Auto-Drawn SMC Lines • Gemini AI Trade Confidence • 1-Click WhatsApp Share</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# Dual-Mode + Timeframe + Auto-Refresh Bar
top_m1, top_m2, top_m3, top_m4 = st.columns([1.4, 1.0, 1.2, 0.9])
view_mode = top_m1.radio("Layout Mode", ["💻 Desktop View", "📱 Mobile View"], horizontal=True, label_visibility="collapsed")
is_mobile = "Mobile" in view_mode
interval = top_m2.selectbox("Timeframe", ["1m", "5m", "15m", "1h"], index=1, label_visibility="collapsed")
refresh_sec = top_m3.selectbox("Auto-Refresh", ["Off", "5 sec", "10 sec", "30 sec"], index=2, label_visibility="collapsed")
if top_m4.button("🔄 Refresh", use_container_width=True):
    st.cache_data.clear()

period_map = {"1m": "1d", "5m": "5d", "15m": "1mo", "1h": "3mo"}
period = period_map[interval]

# Quick Market Buttons (2 rows on Mobile, 1 row on Desktop)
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
        st.rerun()

with all_slots[-1]:
    custom_t = st.text_input("Custom", placeholder="SBIN.NS", label_visibility="collapsed").strip().upper()
    if custom_t:
        st.session_state.active_label = custom_t
        st.session_state.active_ticker = custom_t

with st.sidebar:
    st.header("⚙️ Chart & AI Settings")
    candle_count = st.slider("Candles Visible (Desktop Zoom)", 30, 100, 50, 5)
    swing_lookback = st.slider("Swing Sensitivity", 3, 10, 5)
    rr_min = st.slider("Minimum R:R (Target 1)", 1.5, 4.0, 2.0, 0.5)
    atr_mult = st.slider("Stop-Loss ATR Buffer", 0.05, 0.50, 0.15, 0.05)

    show_ob = st.checkbox("Show Order Blocks (OB)", value=True)
    show_fvg = st.checkbox("Show Fair Value Gaps (FVG)", value=True)
    show_structure = st.checkbox("Show BOS / CHoCH Lines", value=True)
    show_sweeps = st.checkbox("Show IDM & Fake Breakouts", value=True)

    st.divider()
    st.subheader("💰 Position Size Calculator")
    capital = st.number_input("Trading Capital (₹ / $)", min_value=1000, value=50000, step=5000)
    risk_pct = st.slider("Risk per Trade (%)", 0.5, 5.0, 1.0, 0.5)

    st.divider()
    st.subheader("🤖 Gemini AI Analysis")
    feed_choice = st.selectbox("News Feed", list(DEFAULT_RSS_FEEDS.keys()))
    news_lang = st.selectbox("AI Language", ["Tenglish (Telugu + English)", "English"])
    gemini_key = st.text_input("Gemini Free API Key", type="password", value=get_secret_or_env("GEMINI_API_KEY"))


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

    # Responsive KPI Strip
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
    wa_url = build_whatsapp_share_url(label, ticker, interval, last_price, smc)

    if setup:
        risk_per_unit = max(abs(setup["entry"] - setup["sl"]), 0.01)
        risk_amount = capital * (risk_pct / 100.0)
        qty = int(risk_amount // risk_per_unit)

        st.markdown(
            f"<div class='setup-card'><b>🎯 {setup['direction']}</b> — Confluence: <b>{setup['score']}/5</b> "
            f"&nbsp;|&nbsp; Qty: <b>{max(qty, 1)}</b> (Risk: {risk_amount:,.0f}) "
            f"&nbsp;|&nbsp; {', '.join(setup['reasons'])}</div>",
            unsafe_allow_html=True,
        )

        if is_mobile:
            s1, s2 = st.columns(2)
            s1.metric("Entry Price", f"{setup['entry']:,.2f}")
            s2.metric("Stop-Loss", f"{setup['sl']:,.2f}")
            s3, s4 = st.columns(2)
            s3.metric("Target 1", f"{setup['tp1']:,.2f}")
            s4.metric("Target 2 (R:R " + str(setup['rr']) + ")", f"{setup['tp2']:,.2f}")
            st.markdown(f'<a class="wa-share-btn" href="{wa_url}" target="_blank">📲 Share on WhatsApp</a>', unsafe_allow_html=True)
        else:
            col_metrics, col_wa = st.columns([4.2, 1.2])
            with col_metrics:
                s1, s2, s3, s4, s5 = st.columns(5)
                s1.metric("Entry Price", f"{setup['entry']:,.2f}")
                s2.metric("Stop-Loss", f"{setup['sl']:,.2f}")
                s3.metric("Target 1", f"{setup['tp1']:,.2f}")
                s4.metric("Target 2", f"{setup['tp2']:,.2f}")
                s5.metric("Reward : Risk", f"{setup['rr']} : 1")
            with col_wa:
                st.markdown(f'<a class="wa-share-btn" href="{wa_url}" target="_blank">📲 Share on WhatsApp</a>', unsafe_allow_html=True)
    else:
        st.info("⏳ No clean Order Block or FVG setup right now. Wait for a Liquidity Sweep or Break of Structure.")
        st.markdown(f'<a class="wa-share-btn" href="{wa_url}" target="_blank">📲 Share Update on WhatsApp</a>', unsafe_allow_html=True)

    # Gemini AI Market + Trade Confidence Verdict
    if gemini_key:
        headlines_t = tuple(n["title"] for n in news_items)
        setup_str = json.dumps(setup) if setup else "No active setup yet"
        verdict = analyze_trade_with_gemini(
            label, ticker, interval, round(last_price, 2), smc["trend"], smc["zone"],
            setup_str, headlines_t, gemini_key, news_lang,
        )
        if verdict:
            st.markdown(
                f"<div class='ai-verdict-card'><b>🤖 Gemini AI Trade Confidence Verdict</b><br>{verdict}</div>",
                unsafe_allow_html=True,
            )

    # Pre-Trade Checklist
    chk_cols = st.columns(2 if is_mobile else 4)
    for idx, (cname, passed) in enumerate(smc["checks"].items()):
        chk_cols[idx % (2 if is_mobile else 4)].write(f"{'✅' if passed else '⏳'} **{cname}**")

    # Responsive Chart
    fig = build_clear_chart(smc, label, candle_count, is_mobile, show_ob, show_fvg, show_sweeps, show_structure)
    st.plotly_chart(fig, use_container_width=True, config={"scrollZoom": True, "displayModeBar": not is_mobile})


run_every_map = {"Off": None, "5 sec": 5, "10 sec": 10, "30 sec": 30}
run_every_val = run_every_map[refresh_sec]

if hasattr(st, "fragment") and run_every_val is not None:
    @st.fragment(run_every=run_every_val)
    def live_section() -> None:
        render_live_terminal()

    live_section()
else:
    render_live_terminal()

# Bottom Tabs: Today's Trending Stocks + Gemini AI Market News
tab_trending, tab_news = st.tabs(["🔥 Today's Trending Stocks", "🤖 Gemini AI & Daily News"])

with tab_trending:
    st.caption("Click any trending stock to load its live Blue & White SMC chart and Entry/SL/Target levels.")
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
                    st.rerun()

with tab_news:
    news_items = fetch_news(st.session_state.active_ticker, feed_choice)
    if gemini_key and news_items:
        headlines_t = tuple(n["title"] for n in news_items)
        with st.spinner("Gemini AI is reading today's market news..."):
            ai_summary = summarize_news_with_gemini(headlines_t, st.session_state.active_ticker, gemini_key, news_lang)
        if ai_summary:
            st.success(ai_summary)
    elif not gemini_key:
        st.info("Add your free Google Gemini API Key in the sidebar (or Streamlit Secrets as `GEMINI_API_KEY`) to unlock AI trade verdicts and news summaries.")

    bull_c = sum(1 for n in news_items if n["sentiment"] == "Bullish")
    bear_c = sum(1 for n in news_items if n["sentiment"] == "Bearish")
    st.markdown(f"**Headline Sentiment:** 🟢 {bull_c} Bullish | 🔴 {bear_c} Bearish | ⚪ {len(news_items) - bull_c - bear_c} Neutral")
    for item in news_items:
        badge = "🟢" if item["sentiment"] == "Bullish" else ("🔴" if item["sentiment"] == "Bearish" else "⚪")
        st.markdown(f"{badge} **[{item['title']}]({item['link']})** — *{item['published']}*")
