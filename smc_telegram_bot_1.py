import os
import json
import urllib.request
import datetime as dt
import numpy as np
import pandas as pd
import yfinance as yf
import feedparser

# ---------------------------------------------------------------------------
# Configuration (set via environment variables or GitHub Secrets)
# ---------------------------------------------------------------------------
WATCHLIST = [
    "^NSEI",          # Nifty 50 Index
    "^NSEBANK",       # Bank Nifty Index
    "RELIANCE.NS",    # Reliance Industries (NSE)
    "HDFCBANK.NS",    # HDFC Bank (NSE)
    "TATAMOTORS.NS",  # Tata Motors (NSE)
    "INFY.NS",        # Infosys (NSE)
    "TCS.NS",         # TCS (NSE)
    "SBIN.NS",        # State Bank of India (NSE)
    "BTC-USD",        # Bitcoin
]
INTERVAL = "5m"        # "5m", "15m", "1h", "1d"
PERIOD = "5d"          # Pair: "5d" for 5m, "1mo" for 15m, "3mo" for 1h, "1y" for 1d
SWING_LOOKBACK = 5
RR_MIN = 2.0
ATR_SL_BUFFER = 0.15

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

RSS_FEEDS = [
    "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms",
    "https://www.investing.com/rss/news_25.rss",
]

BULLISH_WORDS = {
    "surge", "rally", "gain", "gains", "bullish", "breakout", "high", "record",
    "beat", "beats", "growth", "upgrade", "buy", "strong", "soar", "jump",
}
BEARISH_WORDS = {
    "drop", "fall", "falls", "plunge", "bearish", "crash", "low", "miss",
    "misses", "decline", "downgrade", "sell", "weak", "slump", "tumble",
}


# ---------------------------------------------------------------------------
# Market Data & News
# ---------------------------------------------------------------------------
def fetch_ohlcv(ticker: str, interval: str, period: str) -> pd.DataFrame:
    df = yf.download(ticker, interval=interval, period=period, progress=False, auto_adjust=False)
    if df.empty:
        return df
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = [col[0] for col in df.columns]
    df = df.dropna(subset=["Open", "High", "Low", "Close"]).copy()
    return df


def fetch_market_news(limit: int = 8) -> list[dict]:
    items = []
    for url in RSS_FEEDS:
        parsed = feedparser.parse(url)
        for entry in parsed.entries[:limit]:
            title = entry.get("title", "").strip()
            words = set(title.lower().replace(",", "").replace(".", "").split())
            bull = len(words & BULLISH_WORDS)
            bear = len(words & BEARISH_WORDS)
            sentiment = "Bullish" if bull > bear else ("Bearish" if bear > bull else "Neutral")
            items.append({"title": title, "sentiment": sentiment})
    return items[:limit]


def summarize_with_gemini(news_items: list[dict], api_key: str) -> str:
    if not news_items or not api_key:
        return ""
    try:
        headlines = "\n".join(f"- {n['title']}" for n in news_items)
        prompt = (
            "Summarize today's key market drivers and overall short-term bias "
            "(Bullish, Bearish, or Neutral) in 3 short bullet points from these headlines:\n"
            + headlines
        )
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"gemini-2.0-flash:generateContent?key={api_key}"
        )
        payload = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode("utf-8")
        req = urllib.request.Request(
            url, data=payload, headers={"Content-Type": "application/json"}, method="POST"
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as exc:
        return f"AI summary skipped: {exc}"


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
    highs, lows = df["High"].values, df["Low"].values
    for i in range(lookback, len(df) - lookback):
        wh = highs[i - lookback : i + lookback + 1]
        wl = lows[i - lookback : i + lookback + 1]
        if highs[i] == np.max(wh) and np.sum(wh == highs[i]) == 1:
            sh.append({"pos": i, "price": float(highs[i])})
        if lows[i] == np.min(wl) and np.sum(wl == lows[i]) == 1:
            sl.append({"pos": i, "price": float(lows[i])})
    return sh, sl


def analyze_smc(df: pd.DataFrame) -> dict:
    df = df.copy()
    df["ATR"] = compute_atr(df)
    swing_highs, swing_lows = detect_swings(df, SWING_LOOKBACK)

    # Fair Value Gaps (FVG)
    fvgs = []
    for i in range(2, len(df)):
        h2, l2 = float(df["High"].iloc[i - 2]), float(df["Low"].iloc[i - 2])
        hc, lc = float(df["High"].iloc[i]), float(df["Low"].iloc[i])
        if h2 < lc:
            mit = bool((df["Low"].iloc[i + 1 :] <= h2).any()) if i + 1 < len(df) else False
            fvgs.append({"type": "Bullish FVG", "bottom": h2, "top": lc, "ce": (h2 + lc) / 2.0, "mitigated": mit})
        elif l2 > hc:
            mit = bool((df["High"].iloc[i + 1 :] >= l2).any()) if i + 1 < len(df) else False
            fvgs.append({"type": "Bearish FVG", "bottom": hc, "top": l2, "ce": (hc + l2) / 2.0, "mitigated": mit})

    # Order Flow (BOS / CHoCH)
    events = []
    trend = "Neutral"
    last_sh = swing_highs[0] if swing_highs else None
    last_sl = swing_lows[0] if swing_lows else None
    sh_i, sl_i = 0, 0
    for i in range(SWING_LOOKBACK, len(df)):
        while sh_i < len(swing_highs) and swing_highs[sh_i]["pos"] < i:
            last_sh = swing_highs[sh_i]
            sh_i += 1
        while sl_i < len(swing_lows) and swing_lows[sl_i]["pos"] < i:
            last_sl = swing_lows[sl_i]
            sl_i += 1
        c = float(df["Close"].iloc[i])
        if last_sh and c > last_sh["price"] and i > last_sh["pos"]:
            trend = "Bullish"
            events.append({"pos": i, "direction": "Bullish"})
            last_sh = None
        elif last_sl and c < last_sl["price"] and i > last_sl["pos"]:
            trend = "Bearish"
            events.append({"pos": i, "direction": "Bearish"})
            last_sl = None

    # Order Blocks (OB)
    obs = []
    for ev in events:
        pos = ev["pos"]
        win = df.iloc[max(0, pos - 12) : pos]
        if ev["direction"] == "Bullish":
            cands = win[win["Close"] < win["Open"]]
            if not cands.empty:
                row = cands.iloc[-1]
                mit = bool((df["Low"].iloc[pos + 1 :] < float(row["Low"])).any()) if pos + 1 < len(df) else False
                obs.append({"type": "Bullish OB", "bottom": float(row["Low"]), "top": float(row["High"]), "mitigated": mit})
        else:
            cands = win[win["Close"] > win["Open"]]
            if not cands.empty:
                row = cands.iloc[-1]
                mit = bool((df["High"].iloc[pos + 1 :] > float(row["High"])).any()) if pos + 1 < len(df) else False
                obs.append({"type": "Bearish OB", "bottom": float(row["Low"]), "top": float(row["High"]), "mitigated": mit})

    # Liquidity Sweeps (Fake Breakouts)
    sweep_count = 0
    for sh in swing_highs[-5:]:
        after = df.iloc[sh["pos"] + 1 : min(len(df), sh["pos"] + 30)]
        if not after[(after["High"] > sh["price"]) & (after["Close"] < sh["price"])].empty:
            sweep_count += 1
    for sl in swing_lows[-5:]:
        after = df.iloc[sl["pos"] + 1 : min(len(df), sl["pos"] + 30)]
        if not after[(after["Low"] < sl["price"]) & (after["Close"] > sl["price"])].empty:
            sweep_count += 1

    # Dealing Range & Entry / SL / Target
    recent_high = float(df["High"].tail(60).max())
    recent_low = float(df["Low"].tail(60).min())
    eq = (recent_high + recent_low) / 2.0
    last_close = float(df["Close"].iloc[-1])
    zone = "Discount" if last_close < eq else "Premium"
    atr_val = float(df["ATR"].iloc[-1])

    setup = None
    bull_obs = [o for o in obs if o["type"] == "Bullish OB" and not o["mitigated"]]
    bear_obs = [o for o in obs if o["type"] == "Bearish OB" and not o["mitigated"]]
    bull_fvgs = [f for f in fvgs if f["type"] == "Bullish FVG" and not f["mitigated"]]
    bear_fvgs = [f for f in fvgs if f["type"] == "Bearish FVG" and not f["mitigated"]]

    if trend == "Bullish" and (bull_obs or bull_fvgs):
        ref = bull_obs[-1] if bull_obs else bull_fvgs[-1]
        entry = ref["top"] if bull_obs else ref["ce"]
        sl = ref["bottom"] - ATR_SL_BUFFER * atr_val
        risk = max(entry - sl, atr_val * 0.5)
        tp1 = entry + RR_MIN * risk
        tp2 = max(recent_high, entry + (RR_MIN + 1.0) * risk)
        setup = {
            "direction": "LONG",
            "basis": "Bullish OB" if bull_obs else "Bullish FVG (50% CE)",
            "entry": round(entry, 2),
            "sl": round(sl, 2),
            "tp1": round(tp1, 2),
            "tp2": round(tp2, 2),
            "rr": round((tp2 - entry) / risk, 2),
        }
    elif trend == "Bearish" and (bear_obs or bear_fvgs):
        ref = bear_obs[-1] if bear_obs else bear_fvgs[-1]
        entry = ref["bottom"] if bear_obs else ref["ce"]
        sl = ref["top"] + ATR_SL_BUFFER * atr_val
        risk = max(sl - entry, atr_val * 0.5)
        tp1 = entry - RR_MIN * risk
        tp2 = min(recent_low, entry - (RR_MIN + 1.0) * risk)
        setup = {
            "direction": "SHORT",
            "basis": "Bearish OB" if bear_obs else "Bearish FVG (50% CE)",
            "entry": round(entry, 2),
            "sl": round(sl, 2),
            "tp1": round(tp1, 2),
            "tp2": round(tp2, 2),
            "rr": round((entry - tp2) / risk, 2),
        }

    return {
        "last_price": round(last_close, 2),
        "trend": trend,
        "zone": zone,
        "sweeps": sweep_count,
        "setup": setup,
    }


def split_telegram_chunks(lines: list[str], max_chars: int = 3900) -> list[str]:
    chunks, current = [], []
    current_len = 0
    for block in lines:
        block_len = len(block) + 1
        if current and current_len + block_len > max_chars:
            chunks.append("\n".join(current))
            current = [block]
            current_len = block_len
        else:
            current.append(block)
            current_len += block_len
    if current:
        chunks.append("\n".join(current))
    return chunks


def send_telegram(lines: list[str]) -> None:
    chunks = split_telegram_chunks(lines)
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        print("Missing TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID. Printing messages instead:\n")
        for idx, chunk in enumerate(chunks, 1):
            print(f"--- Part {idx}/{len(chunks)} ---\n{chunk}\n")
        return

    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    for idx, chunk in enumerate(chunks, 1):
        payload = json.dumps({
            "chat_id": TELEGRAM_CHAT_ID,
            "text": chunk,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        }).encode("utf-8")
        req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=15) as resp:
            print(f"Telegram part {idx}/{len(chunks)}:", resp.read().decode("utf-8"))


def main() -> None:
    news_items = fetch_market_news()
    bull = sum(1 for n in news_items if n["sentiment"] == "Bullish")
    bear = sum(1 for n in news_items if n["sentiment"] == "Bearish")
    news_bias = "Bullish" if bull > bear else ("Bearish" if bear > bull else "Neutral")
    ai_summary = summarize_with_gemini(news_items, GEMINI_API_KEY)

    report_blocks = [
        f"📊 <b>Daily SMC & News Brief ({INTERVAL})</b>\n"
        f"📰 <b>News Bias:</b> {news_bias} ({bull}🟢 / {bear}🔴)"
    ]
    if ai_summary:
        clean_ai = ai_summary.replace("<", "&lt;").replace(">", "&gt;")
        report_blocks.append(f"\n🤖 <b>AI Summary:</b>\n{clean_ai[:600]}")

    for ticker in WATCHLIST:
        df = fetch_ohlcv(ticker, INTERVAL, PERIOD)
        if df.empty:
            continue
        res = analyze_smc(df)
        setup = res["setup"]
        ticker_block = [
            f"\n<b>{ticker}</b> | Price: <code>{res['last_price']:,.2f}</code> | Flow: {res['trend']} ({res['zone']})"
        ]
        if setup:
            icon = "🟢" if setup["direction"] == "LONG" else "🔴"
            ticker_block.append(
                f"{icon} {setup['direction']} ({setup['basis']}) | "
                f"Entry: <code>{setup['entry']:,.2f}</code> | "
                f"SL: <code>{setup['sl']:,.2f}</code> | "
                f"TP1: <code>{setup['tp1']:,.2f}</code> | "
                f"TP2: <code>{setup['tp2']:,.2f}</code> (1:{setup['rr']})"
            )
        else:
            ticker_block.append("⏳ Wait for clean OB/FVG + sweep setup.")
        report_blocks.append("\n".join(ticker_block))

    report_blocks.append(f"\n🕒 {dt.datetime.now().strftime('%Y-%m-%d %H:%M')}")
    send_telegram(report_blocks)


if __name__ == "__main__":
    main()