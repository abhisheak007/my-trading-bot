import os
import json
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
    page_title="SMC & News Market Analyzer",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Free RSS News Feeds (No API key required)
# ---------------------------------------------------------------------------
DEFAULT_RSS_FEEDS = {
    "Yahoo Finance (Ticker)": "https://feeds.finance.yahoo.com/rss/2.0/headline?s={ticker}&region=US&lang=en-US",
    "Economic Times Markets": "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms",
    "Moneycontrol Top News": "https://www.moneycontrol.com/rss/MCtopnews.xml",
    "Investing.com Market News": "https://www.investing.com/rss/news_25.rss",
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


# ---------------------------------------------------------------------------
# Data Fetching & Telegram Delivery
# ---------------------------------------------------------------------------
@st.cache_data(ttl=300)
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


@st.cache_data(ttl=600)
def fetch_news(ticker: str, feed_choice: str, limit: int = 12) -> list[dict]:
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
        if bull_hits > bear_hits:
            sentiment = "Bullish"
        elif bear_hits > bull_hits:
            sentiment = "Bearish"
        else:
            sentiment = "Neutral"
        items.append({
            "title": title,
            "link": link,
            "published": published,
            "sentiment": sentiment,
        })
    return items


def summarize_news_with_gemini(news_items: list[dict], ticker: str, api_key: str) -> str:
    if not news_items or not api_key:
        return ""
    try:
        headlines = "\n".join(f"- {item['title']}" for item in news_items[:10])
        prompt = (
            f"You are a market analyst. Summarize the key market drivers and overall "
            f"short-term bias (Bullish, Bearish, or Neutral) for {ticker} in 3 concise "
            f"bullet points based strictly on these headlines:\n{headlines}"
        )
        endpoint = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"gemini-2.0-flash:generateContent?key={api_key}"
        )
        payload = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
        req = urllib.request.Request(
            endpoint,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as exc:
        return f"Gemini summary unavailable: {exc}"


def send_telegram_alert(bot_token: str, chat_id: str, message: str) -> tuple[bool, str]:
    if not bot_token or not chat_id:
        return False, "Enter both Telegram Bot Token and Chat ID in the sidebar."
    try:
        url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        payload = json.dumps({
            "chat_id": chat_id,
            "text": message,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        }).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            res = json.loads(resp.read().decode("utf-8"))
        if res.get("ok"):
            return True, "Alert sent to Telegram!"
        return False, f"Telegram error: {res}"
    except Exception as exc:
        return False, f"Failed to send Telegram alert: {exc}"


def format_telegram_message(
    ticker: str,
    interval: str,
    last_price: float,
    smc: dict,
    news_items: list[dict],
    ai_summary: str = "",
) -> str:
    bull_count = sum(1 for n in news_items if n["sentiment"] == "Bullish")
    bear_count = sum(1 for n in news_items if n["sentiment"] == "Bearish")
    if bull_count > bear_count:
        news_bias = f"Bullish ({bull_count}🟢 / {bear_count}🔴)"
    elif bear_count > bull_count:
        news_bias = f"Bearish ({bull_count}🟢 / {bear_count}🔴)"
    else:
        news_bias = f"Neutral ({bull_count}🟢 / {bear_count}🔴)"

    lines = [
        f"📊 <b>SMC Market Alert: {ticker} ({interval})</b>",
        f"💰 <b>Last Price:</b> {last_price:,.2f}",
        f"📈 <b>Order Flow:</b> {smc['trend']} | <b>Zone:</b> {smc['zone']}",
        f"📰 <b>News Bias:</b> {news_bias}",
    ]

    setup = smc["setup"]
    if setup:
        icon = "🟢" if setup["direction"] == "LONG" else "🔴"
        lines.extend([
            "",
            f"{icon} <b>Setup: {setup['direction']} ({setup['basis']})</b>",
            f"• <b>Entry:</b> <code>{setup['entry']:,.2f}</code>",
            f"• <b>Stop-Loss:</b> <code>{setup['sl']:,.2f}</code>",
            f"• <b>TP1:</b> <code>{setup['tp1']:,.2f}</code>",
            f"• <b>TP2:</b> <code>{setup['tp2']:,.2f}</code>",
            f"• <b>Max R:R:</b> 1 : {setup['rr']}",
        ])
    else:
        lines.append("\n⏳ <b>Setup:</b> No active OB/FVG trigger yet. Wait for sweep/CHoCH.")

    if ai_summary:
        clean_summary = ai_summary.replace("<", "&lt;").replace(">", "&gt;")
        lines.extend(["", f"🤖 <b>AI News Brief:</b>\n{clean_summary[:700]}"])

    lines.append(f"\n🕒 {dt.datetime.now().strftime('%Y-%m-%d %H:%M IST')}")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Smart Money Concepts (SMC) Engine
# ---------------------------------------------------------------------------
def compute_atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    high_low = df["High"] - df["Low"]
    high_close = (df["High"] - df["Close"].shift(1)).abs()
    low_close = (df["Low"] - df["Close"].shift(1)).abs()
    tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    return tr.rolling(period, min_periods=1).mean()


def detect_swings(df: pd.DataFrame, lookback: int = 5) -> tuple[list[dict], list[dict]]:
    swing_highs, swing_lows = [], []
    highs = df["High"].values
    lows = df["Low"].values
    idx = df.index
    for i in range(lookback, len(df) - lookback):
        window_h = highs[i - lookback : i + lookback + 1]
        window_l = lows[i - lookback : i + lookback + 1]
        if highs[i] == np.max(window_h) and np.sum(window_h == highs[i]) == 1:
            swing_highs.append({"pos": i, "time": idx[i], "price": float(highs[i])})
        if lows[i] == np.min(window_l) and np.sum(window_l == lows[i]) == 1:
            swing_lows.append({"pos": i, "time": idx[i], "price": float(lows[i])})
    return swing_highs, swing_lows


def detect_smc(df: pd.DataFrame, swing_lookback: int = 5, rr_min: float = 2.0, atr_mult: float = 0.15) -> dict:
    df = df.copy()
    df["ATR"] = compute_atr(df)
    swing_highs, swing_lows = detect_swings(df, swing_lookback)

    # 1. Fair Value Gaps (FVG)
    fvgs = []
    for i in range(2, len(df)):
        h_prev2 = float(df["High"].iloc[i - 2])
        l_prev2 = float(df["Low"].iloc[i - 2])
        h_curr = float(df["High"].iloc[i])
        l_curr = float(df["Low"].iloc[i])
        if h_prev2 < l_curr:
            mitigated = bool((df["Low"].iloc[i + 1 :] <= h_prev2).any()) if i + 1 < len(df) else False
            fvgs.append({
                "type": "Bullish FVG",
                "start": df.index[i - 2],
                "end": df.index[-1],
                "bottom": h_prev2,
                "top": l_curr,
                "ce": (h_prev2 + l_curr) / 2.0,
                "mitigated": mitigated,
            })
        elif l_prev2 > h_curr:
            mitigated = bool((df["High"].iloc[i + 1 :] >= l_prev2).any()) if i + 1 < len(df) else False
            fvgs.append({
                "type": "Bearish FVG",
                "start": df.index[i - 2],
                "end": df.index[-1],
                "bottom": h_curr,
                "top": l_prev2,
                "ce": (h_curr + l_prev2) / 2.0,
                "mitigated": mitigated,
            })

    # 2. Order Flow (BOS & CHoCH)
    structure_events = []
    trend = "Neutral"
    last_sh = swing_highs[0] if swing_highs else None
    last_sl = swing_lows[0] if swing_lows else None

    sh_ptr, sl_ptr = 0, 0
    for i in range(swing_lookback, len(df)):
        while sh_ptr < len(swing_highs) and swing_highs[sh_ptr]["pos"] < i:
            last_sh = swing_highs[sh_ptr]
            sh_ptr += 1
        while sl_ptr < len(swing_lows) and swing_lows[sl_ptr]["pos"] < i:
            last_sl = swing_lows[sl_ptr]
            sl_ptr += 1

        close_i = float(df["Close"].iloc[i])
        if last_sh and close_i > last_sh["price"] and i > last_sh["pos"]:
            label = "CHoCH" if trend == "Bearish" else "BOS"
            trend = "Bullish"
            structure_events.append({
                "pos": i,
                "time": df.index[i],
                "price": last_sh["price"],
                "direction": "Bullish",
                "label": f"Bullish {label}",
            })
            last_sh = None
        elif last_sl and close_i < last_sl["price"] and i > last_sl["pos"]:
            label = "CHoCH" if trend == "Bullish" else "BOS"
            trend = "Bearish"
            structure_events.append({
                "pos": i,
                "time": df.index[i],
                "price": last_sl["price"],
                "direction": "Bearish",
                "label": f"Bearish {label}",
            })
            last_sl = None

    # 3. Order Blocks (OB) linked to BOS/CHoCH
    order_blocks = []
    for ev in structure_events:
        pos = ev["pos"]
        search_start = max(0, pos - 12)
        if ev["direction"] == "Bullish":
            candidates = df.iloc[search_start:pos]
            bearish_candles = candidates[candidates["Close"] < candidates["Open"]]
            if not bearish_candles.empty:
                ob_row = bearish_candles.iloc[-1]
                ob_time = bearish_candles.index[-1]
                ob_low, ob_high = float(ob_row["Low"]), float(ob_row["High"])
                mitigated = bool((df["Low"].iloc[pos + 1 :] < ob_low).any()) if pos + 1 < len(df) else False
                order_blocks.append({
                    "type": "Bullish OB",
                    "start": ob_time,
                    "end": df.index[-1],
                    "bottom": ob_low,
                    "top": ob_high,
                    "mitigated": mitigated,
                })
        else:
            candidates = df.iloc[search_start:pos]
            bullish_candles = candidates[candidates["Close"] > candidates["Open"]]
            if not bullish_candles.empty:
                ob_row = bullish_candles.iloc[-1]
                ob_time = bullish_candles.index[-1]
                ob_low, ob_high = float(ob_row["Low"]), float(ob_row["High"])
                mitigated = bool((df["High"].iloc[pos + 1 :] > ob_high).any()) if pos + 1 < len(df) else False
                order_blocks.append({
                    "type": "Bearish OB",
                    "start": ob_time,
                    "end": df.index[-1],
                    "bottom": ob_low,
                    "top": ob_high,
                    "mitigated": mitigated,
                })

    # 4. Fake Breakouts / Liquidity Sweeps
    sweeps = []
    for sh in swing_highs:
        after = df.iloc[sh["pos"] + 1 : min(len(df), sh["pos"] + 40)]
        sweep_bars = after[(after["High"] > sh["price"]) & (after["Close"] < sh["price"])]
        if not sweep_bars.empty:
            sweeps.append({
                "type": "Bearish Sweep (BSL)",
                "time": sweep_bars.index[0],
                "price": float(sweep_bars["High"].iloc[0]),
                "swept_level": sh["price"],
            })
    for sl in swing_lows:
        after = df.iloc[sl["pos"] + 1 : min(len(df), sl["pos"] + 40)]
        sweep_bars = after[(after["Low"] < sl["price"]) & (after["Close"] > sl["price"])]
        if not sweep_bars.empty:
            sweeps.append({
                "type": "Bullish Sweep (SSL)",
                "time": sweep_bars.index[0],
                "price": float(sweep_bars["Low"].iloc[0]),
                "swept_level": sl["price"],
            })

    # 5. Inducement (IDM)
    inducements = []
    if len(swing_lows) >= 2 and trend == "Bullish":
        minor_sl = swing_lows[-1]
        after = df.iloc[minor_sl["pos"] + 1 :]
        if not after.empty and (after["Low"] < minor_sl["price"]).any():
            inducements.append({
                "type": "Bullish IDM Swept",
                "time": minor_sl["time"],
                "price": minor_sl["price"],
            })
    if len(swing_highs) >= 2 and trend == "Bearish":
        minor_sh = swing_highs[-1]
        after = df.iloc[minor_sh["pos"] + 1 :]
        if not after.empty and (after["High"] > minor_sh["price"]).any():
            inducements.append({
                "type": "Bearish IDM Swept",
                "time": minor_sh["time"],
                "price": minor_sh["price"],
            })

    # 6. Premium / Discount & OTE Dealing Range
    recent_high = float(df["High"].tail(60).max())
    recent_low = float(df["Low"].tail(60).min())
    equilibrium = (recent_high + recent_low) / 2.0
    last_close = float(df["Close"].iloc[-1])
    zone = "Discount" if last_close < equilibrium else "Premium"
    ote_bull_low = recent_high - 0.786 * (recent_high - recent_low)
    ote_bull_high = recent_high - 0.618 * (recent_high - recent_low)
    ote_bear_low = recent_low + 0.618 * (recent_high - recent_low)
    ote_bear_high = recent_low + 0.786 * (recent_high - recent_low)

    # 7. Trade Setup Suggestion (Entry, Stop-Loss, TP1, TP2)
    atr_val = float(df["ATR"].iloc[-1])
    setup = None
    active_bull_obs = [ob for ob in order_blocks if ob["type"] == "Bullish OB" and not ob["mitigated"]]
    active_bear_obs = [ob for ob in order_blocks if ob["type"] == "Bearish OB" and not ob["mitigated"]]
    active_bull_fvgs = [f for f in fvgs if f["type"] == "Bullish FVG" and not f["mitigated"]]
    active_bear_fvgs = [f for f in fvgs if f["type"] == "Bearish FVG" and not f["mitigated"]]

    if trend == "Bullish" and (active_bull_obs or active_bull_fvgs):
        if active_bull_obs:
            ref = active_bull_obs[-1]
            entry = ref["top"]
            sl = ref["bottom"] - atr_mult * atr_val
            basis = "Bullish Order Block"
        else:
            ref = active_bull_fvgs[-1]
            entry = ref["ce"]
            sl = ref["bottom"] - atr_mult * atr_val
            basis = "Bullish FVG (50% CE)"
        risk = max(entry - sl, atr_val * 0.5)
        tp1 = entry + rr_min * risk
        tp2 = max(recent_high, entry + (rr_min + 1.0) * risk)
        setup = {
            "direction": "LONG",
            "basis": basis,
            "entry": round(entry, 2),
            "sl": round(sl, 2),
            "tp1": round(tp1, 2),
            "tp2": round(tp2, 2),
            "rr": round((tp2 - entry) / risk, 2),
        }
    elif trend == "Bearish" and (active_bear_obs or active_bear_fvgs):
        if active_bear_obs:
            ref = active_bear_obs[-1]
            entry = ref["bottom"]
            sl = ref["top"] + atr_mult * atr_val
            basis = "Bearish Order Block"
        else:
            ref = active_bear_fvgs[-1]
            entry = ref["ce"]
            sl = ref["top"] + atr_mult * atr_val
            basis = "Bearish FVG (50% CE)"
        risk = max(sl - entry, atr_val * 0.5)
        tp1 = entry - rr_min * risk
        tp2 = min(recent_low, entry - (rr_min + 1.0) * risk)
        setup = {
            "direction": "SHORT",
            "basis": basis,
            "entry": round(entry, 2),
            "sl": round(sl, 2),
            "tp1": round(tp1, 2),
            "tp2": round(tp2, 2),
            "rr": round((entry - tp2) / risk, 2),
        }

    return {
        "df": df,
        "trend": trend,
        "zone": zone,
        "equilibrium": equilibrium,
        "recent_high": recent_high,
        "recent_low": recent_low,
        "ote_bull": (ote_bull_low, ote_bull_high),
        "ote_bear": (ote_bear_low, ote_bear_high),
        "fvgs": fvgs,
        "order_blocks": order_blocks,
        "structure_events": structure_events,
        "sweeps": sweeps,
        "inducements": inducements,
        "setup": setup,
    }


# ---------------------------------------------------------------------------
# Interactive Plotly Chart
# ---------------------------------------------------------------------------
def build_smc_chart(
    smc: dict,
    ticker: str,
    show_ob: bool,
    show_fvg: bool,
    show_sweeps: bool,
    show_structure: bool,
    show_eq: bool,
) -> go.Figure:
    df = smc["df"]
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.03,
        row_heights=[0.78, 0.22],
    )

    fig.add_trace(
        go.Candlestick(
            x=df.index,
            open=df["Open"],
            high=df["High"],
            low=df["Low"],
            close=df["Close"],
            name=ticker,
            increasing_line_color="#26a69a",
            decreasing_line_color="#ef5350",
        ),
        row=1,
        col=1,
    )

    if "Volume" in df.columns:
        colors = ["#26a69a" if c >= o else "#ef5350" for c, o in zip(df["Close"], df["Open"])]
        fig.add_trace(
            go.Bar(x=df.index, y=df["Volume"], marker_color=colors, name="Volume", opacity=0.45),
            row=2,
            col=1,
        )

    if show_ob:
        for ob in smc["order_blocks"][-6:]:
            color = "rgba(38, 166, 154, 0.22)" if "Bullish" in ob["type"] else "rgba(239, 83, 80, 0.22)"
            line_col = "#26a69a" if "Bullish" in ob["type"] else "#ef5350"
            fig.add_shape(
                type="rect",
                x0=ob["start"],
                x1=ob["end"],
                y0=ob["bottom"],
                y1=ob["top"],
                fillcolor=color,
                line=dict(color=line_col, width=1, dash="dot"),
                row=1,
                col=1,
            )

    if show_fvg:
        for fvg in [f for f in smc["fvgs"] if not f["mitigated"]][-6:]:
            color = "rgba(49, 134, 255, 0.18)" if "Bullish" in fvg["type"] else "rgba(255, 167, 38, 0.18)"
            fig.add_shape(
                type="rect",
                x0=fvg["start"],
                x1=fvg["end"],
                y0=fvg["bottom"],
                y1=fvg["top"],
                fillcolor=color,
                line=dict(width=0),
                row=1,
                col=1,
            )

    if show_sweeps and smc["sweeps"]:
        fig.add_trace(
            go.Scatter(
                x=[s["time"] for s in smc["sweeps"]],
                y=[s["price"] for s in smc["sweeps"]],
                mode="markers+text",
                marker=dict(symbol="diamond", size=10, color="#ffca28"),
                text=["Sweep" for _ in smc["sweeps"]],
                textposition="top center",
                name="Liquidity Sweep",
            ),
            row=1,
            col=1,
        )

    if show_sweeps and smc["inducements"]:
        fig.add_trace(
            go.Scatter(
                x=[m["time"] for m in smc["inducements"]],
                y=[m["price"] for m in smc["inducements"]],
                mode="markers+text",
                marker=dict(symbol="x", size=9, color="#ab47bc"),
                text=["IDM" for _ in smc["inducements"]],
                textposition="bottom center",
                name="Inducement (IDM)",
            ),
            row=1,
            col=1,
        )

    if show_structure and smc["structure_events"]:
        fig.add_trace(
            go.Scatter(
                x=[e["time"] for e in smc["structure_events"][-8:]],
                y=[e["price"] for e in smc["structure_events"][-8:]],
                mode="markers+text",
                marker=dict(symbol="triangle-up", size=8, color="#42a5f5"),
                text=[e["label"].replace("Bullish ", "").replace("Bearish ", "") for e in smc["structure_events"][-8:]],
                textposition="top center",
                name="BOS / CHoCH",
            ),
            row=1,
            col=1,
        )

    if show_eq:
        fig.add_hline(
            y=smc["equilibrium"],
            line_dash="dash",
            line_color="#9e9e9e",
            annotation_text="Eq (0.50)",
            annotation_position="top left",
            row=1,
            col=1,
        )

    setup = smc["setup"]
    if setup:
        fig.add_hline(y=setup["entry"], line_color="#29b6f6", line_width=2, annotation_text=f"ENTRY {setup['entry']}", row=1, col=1)
        fig.add_hline(y=setup["sl"], line_color="#ef5350", line_width=2, line_dash="dash", annotation_text=f"SL {setup['sl']}", row=1, col=1)
        fig.add_hline(y=setup["tp1"], line_color="#66bb6a", line_width=1.5, line_dash="dot", annotation_text=f"TP1 {setup['tp1']}", row=1, col=1)
        fig.add_hline(y=setup["tp2"], line_color="#26a69a", line_width=2, annotation_text=f"TP2 {setup['tp2']}", row=1, col=1)

    fig.update_layout(
        template="plotly_dark",
        height=640,
        margin=dict(l=10, r=10, t=30, b=10),
        xaxis_rangeslider_visible=False,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    return fig


# ---------------------------------------------------------------------------
# Streamlit UI
# ---------------------------------------------------------------------------
st.title("📊 Daily Market News & Smart Money Concepts (SMC) Analyzer")
st.caption("100% Free Stack: Yahoo Finance (`yfinance`) + Free RSS Feeds + Plotly + Telegram Alerts + Optional Gemini Free Tier")

with st.sidebar:
    st.header("⚙️ Market & SMC Settings")
    preset = st.selectbox(
        "Preset Ticker",
        ["^NSEI (Nifty 50)", "^NSEBANK (Bank Nifty)", "RELIANCE.NS", "TCS.NS", "BTC-USD", "ETH-USD", "GC=F (Gold)", "SPY", "Custom"],
    )
    if preset == "Custom":
        ticker = st.text_input("Enter Yahoo Finance Ticker", value="HDFCBANK.NS").strip().upper()
    else:
        ticker = preset.split(" ")[0]

    interval = st.selectbox("Timeframe", ["5m", "15m", "1h", "1d"], index=0)
    period_map = {"5m": "5d", "15m": "1mo", "1h": "3mo", "1d": "1y"}
    period = st.selectbox("Lookback Period", ["5d", "1mo", "3mo", "6mo", "1y"], index=["5d", "1mo", "3mo", "6mo", "1y"].index(period_map[interval]))

    swing_lookback = st.slider("Swing Sensitivity (bars)", 3, 10, 5)
    rr_min = st.slider("Minimum Risk:Reward (TP1)", 1.5, 4.0, 2.0, 0.5)
    atr_mult = st.slider("SL ATR Buffer", 0.05, 0.50, 0.15, 0.05)

    st.subheader("Chart Overlays")
    show_ob = st.checkbox("Order Blocks (OB)", value=True)
    show_fvg = st.checkbox("Fair Value Gaps (FVG)", value=True)
    show_sweeps = st.checkbox("Fake Breakouts & Inducement", value=True)
    show_structure = st.checkbox("BOS / CHoCH", value=True)
    show_eq = st.checkbox("0.50 Equilibrium Line", value=True)

    st.subheader("📰 News & AI Summary")
    feed_choice = st.selectbox("RSS News Source", list(DEFAULT_RSS_FEEDS.keys()))
    gemini_key = st.text_input("Optional Gemini Free API Key", type="password", value=get_secret_or_env("GEMINI_API_KEY"))

    st.subheader("📲 Telegram Alerts")
    tg_token = st.text_input("Telegram Bot Token", type="password", value=get_secret_or_env("TELEGRAM_BOT_TOKEN"))
    tg_chat_id = st.text_input("Telegram Chat ID", value=get_secret_or_env("TELEGRAM_CHAT_ID"))

df = fetch_ohlcv(ticker, interval, period)
if df.empty:
    st.error(f"No market data returned for `{ticker}` at `{interval}` / `{period}`. Try a different timeframe or ticker.")
    st.stop()

smc = detect_smc(df, swing_lookback=swing_lookback, rr_min=rr_min, atr_mult=atr_mult)
news_items = fetch_news(ticker, feed_choice)
last_price = float(df["Close"].iloc[-1])

# Top KPI Strip
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Last Price", f"{last_price:,.2f}")
c2.metric("Order Flow Bias", smc["trend"])
c3.metric("Dealing Zone", smc["zone"])
c4.metric("Active Bull/Bear OBs", f"{sum(not o['mitigated'] and 'Bullish' in o['type'] for o in smc['order_blocks'])} / {sum(not o['mitigated'] and 'Bearish' in o['type'] for o in smc['order_blocks'])}")
c5.metric("Unmitigated FVGs", f"{sum(not f['mitigated'] for f in smc['fvgs'])}")

# Suggested Trade Setup Banner + Send Alert Button
setup = smc["setup"]
col_setup, col_btn = st.columns([4, 1])
with col_setup:
    if setup:
        st.subheader(f"🎯 Suggested {setup['direction']} Setup ({setup['basis']})")
        s1, s2, s3, s4, s5 = st.columns(5)
        s1.metric("Entry", f"{setup['entry']:,.2f}")
        s2.metric("Stop-Loss", f"{setup['sl']:,.2f}")
        s3.metric("Target 1 (TP1)", f"{setup['tp1']:,.2f}")
        s4.metric("Target 2 (TP2)", f"{setup['tp2']:,.2f}")
        s5.metric("Max R:R", f"1 : {setup['rr']}")
    else:
        st.info("No clean unmitigated OB/FVG setup aligned with current Order Flow. Wait for a Liquidity Sweep or CHoCH.")

with col_btn:
    st.write("")
    st.write("")
    if st.button("📲 Send Alert", use_container_width=True, type="primary"):
        ai_brief = summarize_news_with_gemini(news_items, ticker, gemini_key) if gemini_key else ""
        msg = format_telegram_message(ticker, interval, last_price, smc, news_items, ai_brief)
        ok, status_msg = send_telegram_alert(tg_token, tg_chat_id, msg)
        if ok:
            st.success(status_msg)
        else:
            st.error(status_msg)

# Tabs: Chart | SMC Details | Daily News
tab_chart, tab_smc, tab_news = st.tabs(["📈 Interactive SMC Chart", "🧠 SMC Breakdown", "📰 Daily Market News"])

with tab_chart:
    fig = build_smc_chart(smc, ticker, show_ob, show_fvg, show_sweeps, show_structure, show_eq)
    st.plotly_chart(fig, use_container_width=True)

with tab_smc:
    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown("#### Recent Order Blocks")
        if smc["order_blocks"]:
            ob_df = pd.DataFrame(smc["order_blocks"][-8:])[["type", "start", "bottom", "top", "mitigated"]]
            st.dataframe(ob_df, use_container_width=True)
        else:
            st.write("No Order Blocks detected in this window.")

        st.markdown("#### Liquidity Sweeps (Fake Breakouts) & Inducement")
        sweep_rows = smc["sweeps"][-6:] + smc["inducements"][-4:]
        if sweep_rows:
            st.dataframe(pd.DataFrame(sweep_rows), use_container_width=True)
        else:
            st.write("No recent sweeps or inducement levels detected.")

    with col_b:
        st.markdown("#### Unmitigated Fair Value Gaps (FVG)")
        open_fvgs = [f for f in smc["fvgs"] if not f["mitigated"]][-8:]
        if open_fvgs:
            st.dataframe(pd.DataFrame(open_fvgs)[["type", "start", "bottom", "ce", "top"]], use_container_width=True)
        else:
            st.write("No unmitigated FVGs in this window.")

        st.markdown("#### Premium / Discount & OTE Levels")
        st.write(f"- **Range High:** `{smc['recent_high']:,.2f}`")
        st.write(f"- **Equilibrium (0.50):** `{smc['equilibrium']:,.2f}`")
        st.write(f"- **Range Low:** `{smc['recent_low']:,.2f}`")
        st.write(f"- **Bullish OTE (0.618–0.786):** `{smc['ote_bull'][0]:,.2f}` – `{smc['ote_bull'][1]:,.2f}`")
        st.write(f"- **Bearish OTE (0.618–0.786):** `{smc['ote_bear'][0]:,.2f}` – `{smc['ote_bear'][1]:,.2f}`")

with tab_news:
    if gemini_key and news_items:
        with st.spinner("Generating Gemini AI news brief..."):
            summary = summarize_news_with_gemini(news_items, ticker, gemini_key)
        if summary:
            st.success(summary)

    bull_count = sum(1 for n in news_items if n["sentiment"] == "Bullish")
    bear_count = sum(1 for n in news_items if n["sentiment"] == "Bearish")
    st.markdown(f"**Headline Sentiment Tally:** 🟢 {bull_count} Bullish | 🔴 {bear_count} Bearish | ⚪ {len(news_items) - bull_count - bear_count} Neutral")

    for item in news_items:
        badge = "🟢" if item["sentiment"] == "Bullish" else ("🔴" if item["sentiment"] == "Bearish" else "⚪")
        st.markdown(f"{badge} **[{item['title']}]({item['link']})** — *{item['published']}*")

st.caption(f"Last refreshed: {dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | Decision-support tool only, not financial advice.")