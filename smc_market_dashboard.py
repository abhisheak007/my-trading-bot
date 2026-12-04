import os
import json
import urllib.parse
import urllib.request
import datetime as dt
import numpy as np
import pandas as pd
import yfinance as yf
import feedparser
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="Abhi TradingView",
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
        padding-top: 3.4rem;
        padding-bottom: 1.5rem;
        max-width: 1440px;
    }
    .hero-banner {
        background: linear-gradient(135deg, #0B2545 0%, #16498C 55%, #1D63DC 100%);
        padding: 18px 24px;
        border-radius: 16px;
        color: #FFFFFF;
        box-shadow: 0 10px 28px rgba(11, 37, 69, 0.16);
        margin-bottom: 14px;
    }
    .hero-title {
        font-size: 1.55rem;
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
    .binary-call-card {
        background: linear-gradient(90deg, #ECFDF5 0%, #FFFFFF 100%);
        border-left: 6px solid #059669;
        border: 1px solid #A7F3D0;
        padding: 14px 18px;
        border-radius: 12px;
        color: #064E3B;
        margin: 8px 0 10px 0;
        box-shadow: 0 4px 14px rgba(5, 150, 105, 0.10);
    }
    .binary-put-card {
        background: linear-gradient(90deg, #FFF1F2 0%, #FFFFFF 100%);
        border-left: 6px solid #E11D48;
        border: 1px solid #FECDD3;
        padding: 14px 18px;
        border-radius: 12px;
        color: #881337;
        margin: 8px 0 10px 0;
        box-shadow: 0 4px 14px rgba(225, 29, 72, 0.10);
    }
    .pa-card {
        background: linear-gradient(90deg, #ECFDF5 0%, #FFFFFF 100%);
        border-left: 5px solid #059669;
        border-top: 1px solid #A7F3D0;
        border-right: 1px solid #A7F3D0;
        border-bottom: 1px solid #A7F3D0;
        padding: 12px 16px;
        border-radius: 12px;
        color: #064E3B;
        margin: 6px 0 10px 0;
        box-shadow: 0 3px 10px rgba(5, 150, 105, 0.06);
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
# Separate Asset Lists: Stocks/SMC Terminal vs Binary Trading (1m)
# ---------------------------------------------------------------------------
CORE_MARKETS = {
    "Nifty 50": "^NSEI",
    "Sensex": "^BSESN",
    "Bank Nifty": "^NSEBANK",
    "XAU/USD (Gold)": "GC=F",
    "Bitcoin": "BTC-USD",
}

BINARY_ASSETS_BY_CAT = {
    "Forex (29 Pairs)": {
        "EUR/USD": "EURUSD=X", "GBP/USD": "GBPUSD=X", "USD/JPY": "USDJPY=X",
        "AUD/USD": "AUDUSD=X", "USD/CAD": "USDCAD=X", "USD/CHF": "USDCHF=X",
        "NZD/USD": "NZDUSD=X", "EUR/GBP": "EURGBP=X", "EUR/JPY": "EURJPY=X",
        "GBP/JPY": "GBPJPY=X", "AUD/JPY": "AUDJPY=X", "CAD/JPY": "CADJPY=X",
        "CHF/JPY": "CHFJPY=X", "NZD/JPY": "NZDJPY=X", "EUR/AUD": "EURAUD=X",
        "EUR/CAD": "EURCAD=X", "EUR/CHF": "EURCHF=X", "EUR/NZD": "EURNZD=X",
        "GBP/AUD": "GBPAUD=X", "GBP/CAD": "GBPCAD=X", "GBP/CHF": "GBPCHF=X",
        "GBP/NZD": "GBPNZD=X", "AUD/CAD": "AUDCAD=X", "AUD/CHF": "AUDCHF=X",
        "AUD/NZD": "AUDNZD=X", "USD/MXN": "MXN=X", "USD/ZAR": "ZAR=X",
        "USD/SGD": "SGD=X", "USD/INR": "INR=X",
    },
    "Cryptocurrencies (8)": {
        "BTC/USD": "BTC-USD", "ETH/USD": "ETH-USD", "LTC/USD": "LTC-USD",
        "XRP/USD": "XRP-USD", "SOL/USD": "SOL-USD", "BNB/USD": "BNB-USD",
        "DOGE/USD": "DOGE-USD", "ADA/USD": "ADA-USD",
    },
    "Global Indices (15)": {
        "S&P 500": "^GSPC", "Dow Jones": "^DJI", "NASDAQ 100": "^NDX",
        "FTSE 100": "^FTSE", "DAX (Germany)": "^GDAXI", "CAC 40 (France)": "^FCHI",
        "Euro Stoxx 50": "^STOXX50E", "Nikkei 225": "^N225", "Hang Seng": "^HSI",
        "Nifty 50": "^NSEI", "Bank Nifty": "^NSEBANK", "Sensex": "^BSESN",
        "ASX 200": "^AXJO", "SMI (Switzerland)": "^SSMI", "KOSPI": "^KS11",
    },
    "Commodities (6)": {
        "Gold (XAU/USD)": "GC=F", "Silver (XAG/USD)": "SI=F",
        "Crude Oil (WTI)": "CL=F", "Brent Crude Oil": "BZ=F",
        "Natural Gas": "NG=F", "Copper": "HG=F",
    },
}

GLOBAL_DERIVATIVES_CATALOG = {
    "NSE Derivatives (Futures / Options / Gift Nifty)": {
        "max_leverage": "Up to 500x Futures / 10x Options",
        "default_lev": 20,
        "assets": {
            "Nifty 50 (Index / Gift Nifty Proxy)": "^NSEI",
            "Bank Nifty (Index)": "^NSEBANK",
            "FinNifty (Index)": "^CNXFIN",
            "Reliance (Stock Fut)": "RELIANCE.NS",
            "HDFC Bank (Stock Fut)": "HDFCBANK.NS",
            "TCS (Stock Fut)": "TCS.NS",
            "SBI (Stock Fut)": "SBIN.NS",
            "Infosys (Stock Fut)": "INFY.NS",
        },
    },
    "Indian Commodities (MCX Proxies in INR)": {
        "max_leverage": "Up to 500x",
        "default_lev": 50,
        "assets": {
            "MCX Gold Proxy (COMEX + INR)": "GC=F",
            "MCX Silver Proxy (COMEX + INR)": "SI=F",
            "MCX Copper Proxy": "HG=F",
            "MCX Crude Oil Proxy": "CL=F",
            "MCX Natural Gas Proxy": "NG=F",
            "MCX Aluminum Proxy": "ALI=F",
        },
    },
    "Global Commodities (COMEX)": {
        "max_leverage": "Up to 200x",
        "default_lev": 50,
        "assets": {
            "Gold (GC)": "GC=F",
            "Silver (SI)": "SI=F",
            "Copper (HG)": "HG=F",
            "Crude Oil (CL)": "CL=F",
            "Natural Gas (NG)": "NG=F",
        },
    },
    "Forex (Major, Minor & Exotic)": {
        "max_leverage": "Up to 200x",
        "default_lev": 100,
        "assets": {
            "EUR/USD": "EURUSD=X",
            "GBP/USD": "GBPUSD=X",
            "USD/JPY": "USDJPY=X",
            "AUD/USD": "AUDUSD=X",
            "USD/CAD": "USDCAD=X",
            "USD/CHF": "USDCHF=X",
            "NZD/USD": "NZDUSD=X",
            "EUR/GBP": "EURGBP=X",
            "USD/MXN": "MXN=X",
            "USD/ZAR": "ZAR=X",
            "EUR/JPY": "EURJPY=X",
            "GBP/JPY": "GBPJPY=X",
            "USD/INR": "INR=X",
        },
    },
    "US Stocks (NYSE & NASDAQ)": {
        "max_leverage": "Up to 50x",
        "default_lev": 10,
        "assets": {
            "Apple (AAPL)": "AAPL",
            "NVIDIA (NVDA)": "NVDA",
            "Tesla (TSLA)": "TSLA",
            "Microsoft (MSFT)": "MSFT",
            "Amazon (AMZN)": "AMZN",
            "Meta (META)": "META",
            "Alphabet (GOOGL)": "GOOGL",
            "AMD (AMD)": "AMD",
        },
    },
    "Global Indices": {
        "max_leverage": "Up to 200x",
        "default_lev": 50,
        "assets": {
            "S&P 500": "^GSPC",
            "Dow Jones": "^DJI",
            "NASDAQ 100": "^NDX",
            "DAX (Germany)": "^GDAXI",
            "FTSE 100 (UK)": "^FTSE",
            "Nikkei 225 (Japan)": "^N225",
        },
    },
    "Cryptocurrencies (USD & INR)": {
        "max_leverage": "Up to 100x",
        "default_lev": 20,
        "assets": {
            "Bitcoin (BTC/USD)": "BTC-USD",
            "Ethereum (ETH/USD)": "ETH-USD",
            "Litecoin (LTC/USD)": "LTC-USD",
            "Ripple (XRP/USD)": "XRP-USD",
        },
    },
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


def call_freellmapi_text(prompt: str, api_key: str, base_url: str = "http://127.0.0.1:31415/v1") -> str:
    clean_base = (base_url or "http://127.0.0.1:31415/v1").strip().rstrip("/")
    endpoint = clean_base if clean_base.endswith("/chat/completions") else f"{clean_base}/chat/completions"
    payload = json.dumps({
        "model": "auto",
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 400,
    }).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=payload,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key.strip()}"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return f"[FreeLLMAPI] {data['choices'][0]['message']['content']}"


def call_ai_router(
    prompt: str,
    gemini_key: str,
    ai_provider: str = "Auto (FreeLLMAPI -> Gemini)",
    free_key: str = "",
    free_url: str = "http://127.0.0.1:31415/v1",
) -> str:
    errs = []
    if ("FreeLLMAPI" in ai_provider or "Auto" in ai_provider) and free_key.strip():
        try:
            return call_freellmapi_text(prompt, free_key, free_url)
        except Exception as err:
            errs.append(f"FreeLLMAPI: {err}")
    if ("Gemini" in ai_provider or "Auto" in ai_provider) and gemini_key.strip():
        res = call_gemini_text(prompt, gemini_key)
        if not res.startswith("Gemini unavailable:"):
            return res
        errs.append(res)
    return "AI unavailable: " + (" | ".join(errs) if errs else "Add a FreeLLMAPI or Gemini API key in the sidebar.")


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
    df = df[(df["High"] > 0) & (df["Low"] > 0) & (df["Close"] > 0)]
    if df.index.tz is not None:
        df.index = df.index.tz_convert("Asia/Kolkata").tz_localize(None)
    return df


@st.cache_data(ttl=1800)
def get_usdinr_rate() -> float:
    try:
        df_fx = yf.download("INR=X", period="1d", interval="15m", progress=False, auto_adjust=False)
        if not df_fx.empty:
            if isinstance(df_fx.columns, pd.MultiIndex):
                df_fx.columns = [c[0] for c in df_fx.columns]
            return float(df_fx["Close"].dropna().iloc[-1])
    except Exception:
        pass
    return 84.5


@st.cache_data(ttl=180)
def scan_trending_stocks() -> pd.DataFrame:
    tickers = [t for _, t in TRENDING_UNIVERSE]
    name_map = {t: name for name, t in TRENDING_UNIVERSE}
    rows = []
    try:
        data = yf.download(tickers, period="2d", interval="1d", group_by="ticker", threads=True, progress=False, auto_adjust=False)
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


@st.cache_data(ttl=45)
def scan_best_setups(assets_dict: dict, interval: str, period: str, mode: str = "smc") -> list[dict]:
    """Scan all charts in a watchlist and rank the best ready-to-trade setups."""
    results = []
    for name, ticker in list(assets_dict.items())[:10]:
        try:
            df = fetch_ohlcv(ticker, interval, period)
            if df.empty or len(df) < 30:
                continue
            if interval == "1m":
                df = df.tail(150)
            if mode == "playlist":
                res = detect_global_smc_pa(df, swing_lookback=5, rr_min=2.0, min_points=50.0)
            else:
                res = detect_smc(df, swing_lookback=5, rr_min=2.0, atr_mult=0.15)
            last_px = float(df["Close"].iloc[-1])
            _, is_live = get_market_status(df, ticker, interval)
            if mode == "binary":
                sig = res["binary_signal"]
                results.append({
                    "Name": name,
                    "Ticker": ticker,
                    "Live": "🟢" if is_live else "🔴",
                    "Trend": res["price_action"].get("primary_trend", "↔️ SIDEWAYS"),
                    "Signal": sig["call_put"],
                    "Strength %": f"{sig.get('strength_pct', 50)}% ({sig.get('strength_label', 'MODERATE')})",
                    "Score": sig.get("strength_pct", 50),
                    "Price": round(last_px, 5),
                    "Side": sig["side"],
                })
            else:
                setup = res["setup"]
                if setup:
                    results.append({
                        "Name": name,
                        "Ticker": ticker,
                        "Live": "🟢" if is_live else "🔴",
                        "Signal": f"{setup['direction']} ({setup['status']})",
                        "Score": setup["score"],
                        "Price": round(last_px, 4),
                        "Basis": setup.get("basis", "SMC + PA"),
                    })
        except Exception:
            continue
    results.sort(key=lambda x: (x["Live"] == "🟢", x["Score"]), reverse=True)
    return results


@st.cache_data(ttl=300)
def fetch_news(ticker: str, feed_choice: str, limit: int = 10, fallback_query: str = "") -> list[dict]:
    url = DEFAULT_RSS_FEEDS[feed_choice].format(ticker=ticker)
    parsed = feedparser.parse(url)
    if not parsed.entries and fallback_query:
        q = urllib.parse.quote(f"{fallback_query} market news")
        parsed = feedparser.parse(f"https://news.google.com/rss/search?q={q}&hl=en-IN&gl=IN&ceid=IN:en")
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


def summarize_news_with_gemini(
    headlines_tuple: tuple[str, ...],
    ticker: str,
    api_key: str,
    lang_mode: str,
    ai_provider: str = "Auto (FreeLLMAPI -> Gemini)",
    free_key: str = "",
    free_url: str = "http://127.0.0.1:31415/v1",
) -> str:
    if not headlines_tuple or (not api_key and not free_key):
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
    return call_ai_router(prompt, api_key, ai_provider, free_key, free_url)


def format_recent_candles(df: pd.DataFrame, n: int = 10) -> str:
    sub = df.tail(n)
    lines = []
    for ts, r in sub.iterrows():
        lines.append(
            f"{ts.strftime('%H:%M')} O:{float(r['Open']):.4f} H:{float(r['High']):.4f} "
            f"L:{float(r['Low']):.4f} C:{float(r['Close']):.4f}"
        )
    return " | ".join(lines)


def get_market_status(df: pd.DataFrame, ticker: str, interval: str) -> tuple[str, bool]:
    """Return (status_badge, is_live) for any Stocks, Binary, or Global ticker."""
    if df.empty:
        return "🔴 MARKET CLOSED", False
    if ticker.endswith("-USD"):
        return "🟢 LIVE MARKET (24/7)", True

    now_ist = dt.datetime.now()
    last_ts = df.index[-1]
    if hasattr(last_ts, "to_pydatetime"):
        last_ts = last_ts.to_pydatetime()

    is_indian = ticker.endswith((".NS", ".BO")) or ticker in ("^NSEI", "^NSEBANK", "^CNXFIN", "^BSESN")
    if is_indian:
        wd = now_ist.weekday()
        hm = now_ist.hour * 60 + now_ist.minute
        if wd < 5 and (9 * 60 + 15) <= hm <= (15 * 60 + 30):
            return "🟢 LIVE MARKET (NSE/BSE Open)", True
        return "🔴 MARKET CLOSED (Last NSE Session)", False

    # Global / Forex / COMEX / US: check freshness of latest candle
    age_mins = abs((now_ist - last_ts).total_seconds()) / 60.0
    max_age = {"1m": 15, "5m": 25, "15m": 45, "1h": 120, "1d": 2880}.get(interval, 60)
    if now_ist.weekday() >= 5:
        return "🔴 MARKET CLOSED (Weekend)", False
    if age_mins <= max_age:
        return "🟢 LIVE MARKET", True
    return "🔴 MARKET CLOSED (Last Session)", False


def analyze_upcoming_market_with_gemini(
    label: str,
    ticker: str,
    interval: str,
    last_price: float,
    trend: str,
    zone: str,
    pa_summary: str,
    live_candle_desc: str,
    roadmap_json: str,
    headlines_tuple: tuple[str, ...],
    api_key: str,
    lang_mode: str,
    is_binary: bool = False,
    recent_candles_str: str = "",
    ai_provider: str = "Auto (FreeLLMAPI -> Gemini)",
    free_key: str = "",
    free_url: str = "http://127.0.0.1:31415/v1",
) -> str:
    if not api_key and not free_key:
        return ""
    lang_instruction = (
        "Reply in simple Telugu-English mix (Tenglish using English letters)."
        if lang_mode == "Tenglish (Telugu + English)"
        else "Reply in crisp, simple English."
    )
    if is_binary:
        prompt = (
            f"You are an expert 1-Minute Binary analyst using ONLY the Trading Queen (@Tradingofficialqueen) strategy. {lang_instruction}\n"
            f"Apply ONLY Trading Queen rules (Uptrend HH/HL Support 3rd touch, Downtrend LH/LL Resistance 3rd touch, MSS Shift, Stuck R-G-R-G Avoid, Target Open vs Fulfilled, Pure Doji 1st Breakout, Hammer/2x Hammer, 3-Candle Ice Cream, FFLC, Tailless, Exhaustion/3x+ Wick Avoid) in 4 crisp lines:\n"
            f"1. Next 1m Move & Winning %: CALL / PUT / WAIT + Trade Winning Chance (0-100%)\n"
            f"2. Trading Queen Pattern & Target: exact candle pattern, Body Ratio, and Target Open/Fulfilled\n"
            f"3. Market Structure & S&R: Uptrend/Downtrend/MSS + 3rd Touch or Rejection\n"
            f"4. Caution / Skip Filter.\n\n"
            f"Asset: {label} ({ticker}) | 1m Price: {last_price}\n"
            f"Order Flow: {trend} | Zone: {zone} | Price Action: {pa_summary}\n"
            f"Last 10 Candles: {recent_candles_str}\n"
            f"SMC Context: {roadmap_json}"
        )
    else:
        headlines = "\n".join(f"- {h}" for h in headlines_tuple[:5]) if headlines_tuple else "None"
        prompt = (
            f"You are an expert Smart Money Concepts (SMC) & Price Action analyst. {lang_instruction}\n"
            f"Do NOT give entry points or stop-loss points. Use ONLY SMC and Price Action in 4 crisp lines:\n"
            f"1. Market Bias & Strength: BULLISH / BEARISH / NEUTRAL (High / Medium / Low)\n"
            f"2. Expected Next Move & Liquidity Magnets: where price is likely drawn next (BSL/SSL/OB/FVG)\n"
            f"3. SMC + Price Action Reason: Valid BOS/CHoCH, Order Block, FVG, Liquidity Sweep, Pin Bar/Engulfing, 20/50 EMA, and News\n"
            f"4. Invalidation / Risk Warning.\n\n"
            f"Market: {label} ({ticker}) on {interval} | Live Price: {last_price}\n"
            f"Order Flow: {trend} | Zone: {zone} | Price Action: {pa_summary}\n"
            f"Momentum: {live_candle_desc}\n"
            f"Last 10 Candles: {recent_candles_str}\n"
            f"SMC Context: {roadmap_json}\n"
            f"Headlines:\n{headlines}"
        )
    return call_ai_router(prompt, api_key, ai_provider, free_key, free_url)


def build_whatsapp_share_url(label: str, ticker: str, interval: str, last_price: float, smc: dict) -> str:
    setup = smc["setup"]
    roadmap = smc["roadmap"]
    pa = smc["price_action"]
    if setup:
        text = (
            f"📊 *Abhi TradingView | {label}* ({ticker} | {interval})\n"
            f"🎯 Bias: *{setup['direction']}* ({setup['status']})\n"
            f"📈 Price Action: {pa['signal']} ({pa['pattern']})\n"
            f"💰 Live Price: {last_price:,.4f} | Confluence: *{setup['score']}/5*\n"
            f"🟢 Buy OB Zone: {roadmap['buy_zone']}\n"
            f"🔴 Sell OB Zone: {roadmap['sell_zone']}"
        )
    else:
        text = (
            f"🔮 *Abhi TradingView Watchlist: {label}* ({ticker} | {interval})\n"
            f"💰 Live Price: {last_price:,.4f} | Flow: {smc['trend']}\n"
            f"📈 Price Action: {pa['signal']} ({pa['pattern']})\n"
            f"🟢 Next Buy Zone: {roadmap['buy_zone']}\n"
            f"🔴 Next Sell Zone: {roadmap['sell_zone']}"
        )
    return f"https://wa.me/?text={urllib.parse.quote(text)}"


def build_binary_whatsapp_url(label: str, ticker: str, last_price: float, bin_sig: dict, pa: dict) -> str:
    text = (
        f"⚡ *Abhi TradingView | 1m Binary Next Candle*\n"
        f"🪙 Asset: *{label}* ({ticker}) | Expiry: *1 Minute*\n"
        f"🎯 Next Candle: *{bin_sig['call_put']}*\n"
        f"💪 Trade Strength: *{bin_sig.get('strength_pct', 50)}% ({bin_sig.get('strength_label', 'MODERATE')})*\n"
        f"💰 Live Price: {last_price:,.5f}\n"
        f"📈 Price Action: {pa['pattern']} ({pa['signal']})\n"
        f"📌 Reason: {', '.join(bin_sig['reasons'])}"
    )
    return f"https://wa.me/?text={urllib.parse.quote(text)}"


# ---------------------------------------------------------------------------
# Price Action Strategy + Forward-Looking SMC + 1m Binary Signal Engine
# ---------------------------------------------------------------------------
def compute_atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    hl = df["High"] - df["Low"]
    hc = (df["High"] - df["Close"].shift(1)).abs()
    lc = (df["Low"] - df["Close"].shift(1)).abs()
    tr = pd.concat([hl, hc, lc], axis=1).max(axis=1)
    return tr.rolling(period, min_periods=1).mean()


def detect_price_action(df: pd.DataFrame) -> dict:
    close = df["Close"]
    ema20 = close.ewm(span=20, adjust=False).mean()
    ema50 = close.ewm(span=50, adjust=False).mean()

    last_c = float(close.iloc[-1])
    e20 = float(ema20.iloc[-1])
    e50 = float(ema50.iloc[-1])
    ema_trend = "Bullish (Above 20/50 EMA)" if last_c > e20 and e20 >= e50 else (
        "Bearish (Below 20/50 EMA)" if last_c < e20 and e20 <= e50 else "Mixed / Pullback"
    )

    pattern = "Consolidation"
    signal = "WAIT"
    if len(df) >= 3:
        o1, h1, l1, c1 = [float(df[k].iloc[-2]) for k in ("Open", "High", "Low", "Close")]
        o2, h2, l2, c2 = [float(df[k].iloc[-1]) for k in ("Open", "High", "Low", "Close")]
        body1 = abs(c1 - o1)
        body2 = abs(c2 - o2)
        upper_wick2 = h2 - max(o2, c2)
        lower_wick2 = min(o2, c2) - l2

        if c2 > o2 and o1 > c1 and c2 >= o1 and o2 <= c1 and body2 > body1:
            pattern = "Bullish Engulfing"
            signal = "BUY CONFIRMED"
        elif c2 < o2 and o1 < c1 and c2 <= o1 and o2 >= c1 and body2 > body1:
            pattern = "Bearish Engulfing"
            signal = "SELL CONFIRMED"
        elif lower_wick2 > max(body2 * 2.0, 1e-6) and upper_wick2 < body2:
            pattern = "Bullish Pin Bar (Hammer)"
            signal = "BUY REJECTION"
        elif upper_wick2 > max(body2 * 2.0, 1e-6) and lower_wick2 < body2:
            pattern = "Bearish Pin Bar (Shooting Star)"
            signal = "SELL REJECTION"
        elif h2 <= h1 and l2 >= l1:
            pattern = "Inside Bar (Breakout Pending)"
            signal = "WATCH BREAKOUT"

    # Primary Trend ("Trend is Your Friend"): EMA20/50 + Slope + Recent Price Position
    e20_prev = float(ema20.iloc[-6]) if len(ema20) >= 6 else e20
    e50_prev = float(ema50.iloc[-6]) if len(ema50) >= 6 else e50
    slope_up = e20 > e20_prev and e50 >= e50_prev
    slope_dn = e20 < e20_prev and e50 <= e50_prev
    if last_c > e20 and e20 > e50 and slope_up:
        primary_trend = "📈 UPTREND"
        trend_dir = "UP"
    elif last_c < e20 and e20 < e50 and slope_dn:
        primary_trend = "📉 DOWNTREND"
        trend_dir = "DOWN"
    elif last_c > e50 and e20 >= e50:
        primary_trend = "📈 UPTREND"
        trend_dir = "UP"
    elif last_c < e50 and e20 <= e50:
        primary_trend = "📉 DOWNTREND"
        trend_dir = "DOWN"
    else:
        primary_trend = "↔️ SIDEWAYS"
        trend_dir = "SIDEWAYS"

    # Latest candle Body Ratio
    o_c = float(df["Open"].iloc[-1])
    h_c = float(df["High"].iloc[-1])
    l_c = float(df["Low"].iloc[-1])
    c_c = float(df["Close"].iloc[-1])
    rng_c = max(h_c - l_c, 1e-9)
    b_c = abs(c_c - o_c)
    w_c = max(rng_c - b_c, 1e-9)
    body_ratio_pct = round(b_c / rng_c * 100.0, 1)
    body_wick_ratio = round(b_c / w_c, 2)

    return {
        "ema20": round(e20, 5),
        "ema50": round(e50, 5),
        "ema_trend": ema_trend,
        "primary_trend": primary_trend,
        "trend_dir": trend_dir,
        "body_ratio_pct": body_ratio_pct,
        "body_wick_ratio": body_wick_ratio,
        "pattern": pattern,
        "signal": signal,
        "ema20_series": ema20,
        "ema50_series": ema50,
    }


def detect_binary_psychology(df: pd.DataFrame) -> dict:
    """
    Binary Candlestick Psychology rules:
    1. Market Type: Trending vs Ranging vs Stuck/Stack (R-G-R-G chop -> AVOID)
    2. Pure Doji (Open ~= Close) 1st Breakout (works ONCE per Doji)
    3. Exhaustion Candle (abnormally big shaved candle with no wicks -> AVOID / Reversal risk)
    """
    atr = compute_atr(df)
    atr_val = float(atr.iloc[-1]) if len(atr) else 0.0001

    # 1. Market Type (last 12 candles)
    win = df.tail(12)
    dirs = [1 if float(r["Close"]) >= float(r["Open"]) else -1 for _, r in win.iterrows()]
    flips = sum(1 for i in range(1, len(dirs)) if dirs[i] != dirs[i - 1])
    flip_ratio = flips / max(len(dirs) - 1, 1)
    net_move = abs(float(win["Close"].iloc[-1]) - float(win["Open"].iloc[0]))
    total_range = float(win["High"].max() - win["Low"].min())

    if flip_ratio >= 0.72 and net_move < max(total_range * 0.35, 1e-9):
        market_type = "Stuck / Choppy (AVOID)"
        market_ok = False
    elif net_move >= max(total_range * 0.55, 1e-9):
        market_type = "Trending Market"
        market_ok = True
    else:
        market_type = "Ranging Market (SNR)"
        market_ok = True

    # 2. Exhaustion Candle Check on latest candle
    o_last, h_last, l_last, c_last = [float(df[k].iloc[-1]) for k in ("Open", "High", "Low", "Close")]
    body_last = abs(c_last - o_last)
    rng_last = max(h_last - l_last, 1e-9)
    upper_w = h_last - max(o_last, c_last)
    lower_w = min(o_last, c_last) - l_last
    is_exhaustion = (
        body_last > max(atr_val * 1.8, 1e-9)
        and upper_w <= body_last * 0.15
        and lower_w <= body_last * 0.15
    )

    # 3. Pure Doji 1st Breakout Check (scan last 6 candles before current)
    doji_signal = "NONE"
    doji_high, doji_low = None, None
    look_start = max(0, len(df) - 7)
    for i in range(len(df) - 2, look_start - 1, -1):
        oi, hi, li, ci = [float(df[k].iloc[i]) for k in ("Open", "High", "Low", "Close")]
        rng_i = max(hi - li, 1e-9)
        if abs(ci - oi) <= rng_i * 0.08:
            # Check if any candle between i+1 and len(df)-2 already broke it (only works ONCE)
            prior_broke = False
            for j in range(i + 1, len(df) - 1):
                cj = float(df["Close"].iloc[j])
                if cj > hi or cj < li:
                    prior_broke = True
                    break
            if not prior_broke:
                doji_high, doji_low = hi, li
                if c_last > hi:
                    doji_signal = "1st Doji Breakout CALL"
                elif c_last < li:
                    doji_signal = "1st Doji Breakout PUT"
                else:
                    doji_signal = "Pure Doji Waiting Breakout"
            break

    # 4. Sure-Shot Patterns (Double Hammer & 3-Candle Headless Ice Cream Stick near S&R)
    snr_high = float(df["High"].tail(40).max())
    snr_low = float(df["Low"].tail(40).min())
    snr_tol = max((snr_high - snr_low) * 0.22, atr_val * 1.2)
    sureshot = "NONE"

    if len(df) >= 3:
        c_rows = [df.iloc[-3], df.iloc[-2], df.iloc[-1]]
        is_g = [float(r["Close"]) > float(r["Open"]) for r in c_rows]
        is_r = [float(r["Close"]) < float(r["Open"]) for r in c_rows]

        def is_hammer_bar(r) -> bool:
            o, h, l, c = float(r["Open"]), float(r["High"]), float(r["Low"]), float(r["Close"])
            b = max(abs(c - o), 1e-9)
            lw = min(o, c) - l
            uw = h - max(o, c)
            return max(lw, uw) >= b * 1.8

        # Pattern 1 & 2: Double Hammer near Resistance / Support
        if is_g[1] and is_g[2] and is_hammer_bar(c_rows[1]) and is_hammer_bar(c_rows[2]) and (snr_high - float(c_rows[2]["Close"])) <= snr_tol:
            sureshot = "Double Green Hammer PUT"
        elif is_r[1] and is_r[2] and is_hammer_bar(c_rows[1]) and is_hammer_bar(c_rows[2]) and (float(c_rows[2]["Close"]) - snr_low) <= snr_tol:
            sureshot = "Double Red Hammer CALL"
        else:
            # Pattern 3 & 4: 3 Same-Color Candles + Headless Ice Cream Stick on 3rd candle
            o3, h3, l3, c3 = [float(c_rows[2][k]) for k in ("Open", "High", "Low", "Close")]
            r3 = max(h3 - l3, 1e-9)
            b3 = abs(c3 - o3)
            uw3 = h3 - max(o3, c3)
            lw3 = min(o3, c3) - l3
            if all(is_g) and uw3 <= r3 * 0.10 and lw3 >= max(b3 * 0.35, r3 * 0.25) and (snr_high - c3) <= snr_tol:
                sureshot = "3-Green Ice Cream PUT"
            elif all(is_r) and lw3 <= r3 * 0.10 and uw3 >= max(b3 * 0.35, r3 * 0.25) and (c3 - snr_low) <= snr_tol:
                sureshot = "3-Red Ice Cream CALL"

    # 5. FFLC (Fulfill Last Candle) Reversal Strategy
    fflc_signal = "NONE"
    if len(df) >= 4:
        if c_last > o_last:
            # Find most recent Red candle in last 6 bars and check if current Green candle just fulfilled its High
            for k in range(len(df) - 2, max(-1, len(df) - 7), -1):
                ok, hk, lk, ck = [float(df[x].iloc[k]) for x in ("Open", "High", "Low", "Close")]
                if ck < ok and (ok - ck) >= atr_val * 0.5:
                    prev_max_c = max(float(df["Close"].iloc[m]) for m in range(k + 1, len(df) - 1)) if k + 1 < len(df) - 1 else -1e9
                    if c_last >= hk and prev_max_c < hk:
                        fflc_signal = "FFLC Bearish PUT"
                    break
        elif c_last < o_last:
            for k in range(len(df) - 2, max(-1, len(df) - 7), -1):
                ok, hk, lk, ck = [float(df[x].iloc[k]) for x in ("Open", "High", "Low", "Close")]
                if ck > ok and (ck - ok) >= atr_val * 0.5:
                    prev_min_c = min(float(df["Close"].iloc[m]) for m in range(k + 1, len(df) - 1)) if k + 1 < len(df) - 1 else 1e9
                    if c_last <= lk and prev_min_c > lk:
                        fflc_signal = "FFLC Bullish CALL"
                    break

    # 6. Second Candle Continuation Strategy (1st confirmation candle just closed -> enter on 2nd)
    second_candle = "NONE"
    if len(df) >= 3:
        o_prev, c_prev = float(df["Open"].iloc[-2]), float(df["Close"].iloc[-2])
        ema20_val = float(df["Close"].ewm(span=20, adjust=False).mean().iloc[-1])
        if c_last > o_last and c_prev < o_prev and c_last > ema20_val:
            second_candle = "2nd Candle CALL (Healthy)" if lower_w <= rng_last * 0.08 else "2nd Candle CALL"
        elif c_last < o_last and c_prev > o_prev and c_last < ema20_val:
            second_candle = "2nd Candle PUT (Healthy)" if upper_w <= rng_last * 0.08 else "2nd Candle PUT"

    # 7. Shorts Strategies: Sureshot Pullback, Range Box Breakout & Expanding Momentum
    shorts_signal = "NONE"
    if len(df) >= 10:
        ema20_val = float(df["Close"].ewm(span=20, adjust=False).mean().iloc[-1])
        o_m2, h_m2, l_m2, c_m2 = [float(df[k].iloc[-2]) for k in ("Open", "High", "Low", "Close")]
        b_m2 = max(abs(c_m2 - o_m2), 1e-9)
        uw_m2 = h_m2 - max(o_m2, c_m2)
        lw_m2 = min(o_m2, c_m2) - l_m2
        b_prev = abs(c_m2 - o_m2)

        # (a) Sureshot Pullback (9i6OVayGzbA)
        if c_last > ema20_val and c_m2 < o_m2 and uw_m2 >= b_m2 * 1.4 and c_last > o_last:
            shorts_signal = "Pullback Sureshot CALL"
        elif c_last < ema20_val and c_m2 > o_m2 and lw_m2 >= b_m2 * 1.4 and c_last < o_last:
            shorts_signal = "Pullback Sureshot PUT"
        else:
            # (b) Range Box Breakout (rObz8iSe2zY)
            box = df.iloc[-10:-1]
            box_hi, box_lo = float(box["High"].max()), float(box["Low"].min())
            if (box_hi - box_lo) <= max(atr_val * 2.5, 1e-9):
                if c_last > box_hi and (c_last - o_last) > atr_val * 0.5:
                    shorts_signal = "Range Box Breakout CALL"
                elif c_last < box_lo and (o_last - c_last) > atr_val * 0.5:
                    shorts_signal = "Range Box Breakout PUT"

            # (c) Expanding Momentum Continuation with Untouched Target (5K_5JvYN5tI)
            if shorts_signal == "NONE" and not is_exhaustion:
                if c_last > o_last and c_m2 > o_m2 and body_last > b_prev * 1.15 and lower_w <= rng_last * 0.10 and (snr_high - c_last) > atr_val * 0.5:
                    shorts_signal = "Expanding Momentum CALL"
                elif c_last < o_last and c_m2 < o_m2 and body_last > b_prev * 1.15 and upper_w <= rng_last * 0.10 and (c_last - snr_low) > atr_val * 0.5:
                    shorts_signal = "Expanding Momentum PUT"

    # 8. Masterclass Psychology (yrwx26z5atI): Tailless Strength, Spinning Top Context & Abnormal 3x Hammer Guard
    masterclass_candle = "Normal"
    is_abnormal_wick = False
    if body_last > 0:
        max_wick = max(upper_w, lower_w)
        if max_wick >= body_last * 3.0:
            is_abnormal_wick = True
            masterclass_candle = "Abnormal 3x+ Wick Hammer (AVOID)"
        elif abs(upper_w - lower_w) <= rng_last * 0.15 and upper_w >= body_last * 0.7 and lower_w >= body_last * 0.7:
            masterclass_candle = "Spinning Top (Cont. in Trend / Rev. in Range)"
        elif c_last > o_last and lower_w <= rng_last * 0.06 and upper_w <= body_last * 0.6:
            masterclass_candle = "Bullish Tailless (Strong CALL)"
        elif c_last < o_last and upper_w <= rng_last * 0.06 and lower_w <= body_last * 0.6:
            masterclass_candle = "Bearish Tailless (Strong PUT)"
        elif c_last > o_last and upper_w <= rng_last * 0.06 and lower_w > body_last * 0.4:
            masterclass_candle = "Bullish Headless (Weaker)"
        elif c_last < o_last and lower_w <= rng_last * 0.06 and upper_w > body_last * 0.4:
            masterclass_candle = "Bearish Headless (Weaker)"

    # 9. Advanced Candle Micro-Structure Reading (Body %, Wick Pressure, 3-Bar Momentum, S&R Position)
    body_pct = round(body_last / rng_last * 100.0, 1)
    upper_wick_pct = round(upper_w / rng_last * 100.0, 1)
    lower_wick_pct = round(lower_w / rng_last * 100.0, 1)
    total_wick = max(upper_w + lower_w, 1e-9)
    body_wick_ratio = round(body_last / total_wick, 2)

    if lower_wick_pct >= 42.0 and c_last >= o_last:
        candle_pressure = "Strong Buyer Rejection (Lower Wick)"
    elif upper_wick_pct >= 42.0 and c_last <= o_last:
        candle_pressure = "Strong Seller Rejection (Upper Wick)"
    elif body_pct >= 65.0 and c_last > o_last:
        candle_pressure = "Solid Bullish Body Control"
    elif body_pct >= 65.0 and c_last < o_last:
        candle_pressure = "Solid Bearish Body Control"
    else:
        candle_pressure = "Balanced / Indecision"

    momentum_dir = "Flat"
    if len(df) >= 3:
        b_list = [abs(float(df["Close"].iloc[k]) - float(df["Open"].iloc[k])) for k in (-3, -2, -1)]
        c_list = [float(df["Close"].iloc[k]) > float(df["Open"].iloc[k]) for k in (-3, -2, -1)]
        if all(c_list) and b_list[2] >= b_list[1] * 0.9:
            momentum_dir = "Bullish Acceleration (3 Green)"
        elif not any(c_list) and b_list[2] >= b_list[1] * 0.9:
            momentum_dir = "Bearish Acceleration (3 Red)"
        elif c_list[1] and c_list[2]:
            momentum_dir = "Bullish Follow-Through"
        elif (not c_list[1]) and (not c_list[2]):
            momentum_dir = "Bearish Follow-Through"

    snr_pos = "Mid-Range"
    if (snr_high - c_last) <= snr_tol:
        snr_pos = "At Resistance Zone"
    elif (c_last - snr_low) <= snr_tol:
        snr_pos = "At Support Zone"

    return {
        "market_type": market_type,
        "market_ok": market_ok,
        "is_exhaustion": is_exhaustion,
        "is_abnormal_wick": is_abnormal_wick,
        "masterclass_candle": masterclass_candle,
        "doji_signal": doji_signal,
        "doji_high": round(doji_high, 5) if doji_high is not None else None,
        "doji_low": round(doji_low, 5) if doji_low is not None else None,
        "sureshot": sureshot,
        "fflc_signal": fflc_signal,
        "second_candle": second_candle,
        "shorts_signal": shorts_signal,
        "body_pct": body_pct,
        "body_wick_ratio": body_wick_ratio,
        "upper_wick_pct": upper_wick_pct,
        "lower_wick_pct": lower_wick_pct,
        "candle_pressure": candle_pressure,
        "momentum_dir": momentum_dir,
        "snr_pos": snr_pos,
    }


def detect_global_smc_pa(df: pd.DataFrame, swing_lookback: int = 5, rr_min: float = 2.0, min_points: float = 50.0) -> dict:
    """
    Global & Derivatives Pro Strategy:
    - Playlist SMC (PLOjWnhhVKLwFBq_ywZHGhB1JkYXmUdk34):
      1. Valid BOS requires ~50% Deep Pullback (Shallow <45% = Invalid; Wick-only = Sweep).
      2. 4-Rule Valid Order Block: Liquidity Sweep + FVG + Unmitigated + Valid BOS.
      3. 3 OB Entry Tiers (Top / 50% Mid / Bottom) + Sideways Avoid.
    - Combined with Price Action Strategy (20/50 EMA, Pin Bar, Engulfing, Inside Bar).
    """
    df = df.copy()
    df["ATR"] = compute_atr(df)
    pa = detect_price_action(df)
    swing_highs, swing_lows = detect_swings(df, swing_lookback)

    fvgs = []
    for i in range(2, len(df)):
        h2, l2 = float(df["High"].iloc[i - 2]), float(df["Low"].iloc[i - 2])
        hc, lc = float(df["High"].iloc[i]), float(df["Low"].iloc[i])
        if h2 < lc:
            mit = bool((df["Low"].iloc[i + 1 :] <= h2).any()) if i + 1 < len(df) else False
            fvgs.append({"type": "Bullish FVG", "start": df.index[i - 1], "end": df.index[-1], "bottom": h2, "top": lc, "ce": (h2 + lc) / 2.0, "mitigated": mit, "pos": i})
        elif l2 > hc:
            mit = bool((df["High"].iloc[i + 1 :] >= l2).any()) if i + 1 < len(df) else False
            fvgs.append({"type": "Bearish FVG", "start": df.index[i - 1], "end": df.index[-1], "bottom": hc, "top": l2, "ce": (hc + l2) / 2.0, "mitigated": mit, "pos": i})

    structure_events = []
    trend = "Sideways (Avoid)"
    strong_high, strong_low = None, None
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
            leg_low = float(df["Low"].iloc[max(0, last_sh["pos"]) : i].min())
            prior_low = last_sl["price"] if last_sl else leg_low
            retrace_ok = leg_low <= (last_sh["price"] - 0.45 * max(last_sh["price"] - prior_low, 1e-9))
            lbl = "CHoCH" if "Bearish" in trend else ("BOS" if retrace_ok else "Shallow Break")
            if lbl in ("BOS", "CHoCH"):
                trend = "Bullish Uptrend"
                strong_low = leg_low
                structure_events.append({"pos": i, "origin_time": last_sh["time"], "time": df.index[i], "price": last_sh["price"], "direction": "Bullish", "label": lbl})
            last_sh = None
        elif last_sl and c < last_sl["price"] and i > last_sl["pos"]:
            leg_high = float(df["High"].iloc[max(0, last_sl["pos"]) : i].max())
            prior_high = last_sh["price"] if last_sh else leg_high
            retrace_ok = leg_high >= (last_sl["price"] + 0.45 * max(prior_high - last_sl["price"], 1e-9))
            lbl = "CHoCH" if "Bullish" in trend else ("BOS" if retrace_ok else "Shallow Break")
            if lbl in ("BOS", "CHoCH"):
                trend = "Bearish Downtrend"
                strong_high = leg_high
                structure_events.append({"pos": i, "origin_time": last_sl["time"], "time": df.index[i], "price": last_sl["price"], "direction": "Bearish", "label": lbl})
            last_sl = None

    sweeps = []
    for sh in swing_highs[-8:]:
        after = df.iloc[sh["pos"] + 1 : min(len(df), sh["pos"] + 35)]
        bars = after[(after["High"] > sh["price"]) & (after["Close"] < sh["price"])]
        if not bars.empty:
            sweeps.append({"type": "Bearish Sweep", "time": bars.index[0], "pos": df.index.get_loc(bars.index[0]), "price": float(bars["High"].iloc[0])})
    for sl in swing_lows[-8:]:
        after = df.iloc[sl["pos"] + 1 : min(len(df), sl["pos"] + 35)]
        bars = after[(after["Low"] < sl["price"]) & (after["Close"] > sl["price"])]
        if not bars.empty:
            sweeps.append({"type": "Bullish Sweep", "time": bars.index[0], "pos": df.index.get_loc(bars.index[0]), "price": float(bars["Low"].iloc[0])})

    order_blocks = []
    for ev in structure_events:
        pos = ev["pos"]
        win = df.iloc[max(0, pos - 14) : pos]
        has_fvg = any(abs(f["pos"] - pos) <= 10 for f in fvgs)
        if ev["direction"] == "Bullish":
            cands = win[win["Close"] < win["Open"]]
            if not cands.empty:
                row = cands.iloc[-1]
                ob_pos = df.index.get_loc(cands.index[-1])
                has_sweep = any(abs(s["pos"] - ob_pos) <= 6 and "Bullish" in s["type"] for s in sweeps)
                mitigated = bool((df["Low"].iloc[pos + 1 :] < float(row["Low"])).any()) if pos + 1 < len(df) else False
                order_blocks.append({
                    "type": "Bullish OB", "start": cands.index[-1], "end": df.index[-1],
                    "bottom": float(row["Low"]), "top": float(row["High"]),
                    "mid": (float(row["High"]) + float(row["Low"])) / 2.0,
                    "mitigated": mitigated, "valid_4rules": bool(has_fvg and not mitigated), "has_sweep": has_sweep,
                })
        else:
            cands = win[win["Close"] > win["Open"]]
            if not cands.empty:
                row = cands.iloc[-1]
                ob_pos = df.index.get_loc(cands.index[-1])
                has_sweep = any(abs(s["pos"] - ob_pos) <= 6 and "Bearish" in s["type"] for s in sweeps)
                mitigated = bool((df["High"].iloc[pos + 1 :] > float(row["High"])).any()) if pos + 1 < len(df) else False
                order_blocks.append({
                    "type": "Bearish OB", "start": cands.index[-1], "end": df.index[-1],
                    "bottom": float(row["Low"]), "top": float(row["High"]),
                    "mid": (float(row["High"]) + float(row["Low"])) / 2.0,
                    "mitigated": mitigated, "valid_4rules": bool(has_fvg and not mitigated), "has_sweep": has_sweep,
                })

    recent_high = float(df["High"].tail(80).max())
    recent_low = float(df["Low"].tail(80).min())
    equilibrium = (recent_high + recent_low) / 2.0
    last_close = float(df["Close"].iloc[-1])
    atr_val = float(df["ATR"].iloc[-1])
    zone = "Discount (<50%)" if last_close < equilibrium else "Premium (>50%)"

    valid_bull_obs = [o for o in order_blocks if o["type"] == "Bullish OB" and not o["mitigated"]]
    valid_bear_obs = [o for o in order_blocks if o["type"] == "Bearish OB" and not o["mitigated"]]
    bull_fvgs = [f for f in fvgs if f["type"] == "Bullish FVG" and not f["mitigated"]]
    bear_fvgs = [f for f in fvgs if f["type"] == "Bearish FVG" and not f["mitigated"]]

    setup = None
    reasons = []
    if "Bullish" in trend and (valid_bull_obs or bull_fvgs):
        if valid_bull_obs:
            ref = valid_bull_obs[-1]
            entry_top, entry_50, entry_bot = ref["top"], ref["mid"], ref["bottom"]
            sl = ref["bottom"] - atr_val * 0.2
            basis = "Valid Bullish OB (FVG + Unmitigated)" if ref["valid_4rules"] else "Bullish OB"
            if ref["has_sweep"]:
                reasons.append("Liquidity Sweep")
        else:
            ref = bull_fvgs[-1]
            entry_top, entry_50, entry_bot = ref["top"], ref["ce"], ref["bottom"]
            sl = ref["bottom"] - atr_val * 0.2
            basis = "Bullish FVG (50% CE)"
        reasons.extend(["Valid 50% BOS Uptrend", basis])
        if "BUY" in pa["signal"] or "Bullish" in pa["ema_trend"]:
            reasons.append(f"PA: {pa['pattern']}")
        risk = max(entry_50 - sl, atr_val * 0.5)
        tp1 = entry_50 + rr_min * risk
        tp2 = max(recent_high, entry_50 + max(min_points, (rr_min + 1.0) * risk))
        pts_move = abs(tp2 - entry_50)
        meets_50 = pts_move >= min_points
        setup = {
            "direction": "BUY / LONG",
            "status": f"✅ {pts_move:,.2f} pts Target (50+ Ready)" if meets_50 else f"⏳ {pts_move:,.2f} pts (< {min_points:.0f} pts min)",
            "pts_move": round(pts_move, 2),
            "basis": basis,
            "entry_top": round(entry_top, 4),
            "entry": round(entry_50, 4),
            "entry_bot": round(entry_bot, 4),
            "sl": round(sl, 4),
            "tp1": round(tp1, 4),
            "tp2": round(tp2, 4),
            "rr": round(pts_move / risk, 2),
            "score": min(5, len(reasons) + (1 if meets_50 else 0)),
            "reasons": reasons,
        }
    elif "Bearish" in trend and (valid_bear_obs or bear_fvgs):
        if valid_bear_obs:
            ref = valid_bear_obs[-1]
            entry_top, entry_50, entry_bot = ref["bottom"], ref["mid"], ref["top"]
            sl = ref["top"] + atr_val * 0.2
            basis = "Valid Bearish OB (FVG + Unmitigated)" if ref["valid_4rules"] else "Bearish OB"
            if ref["has_sweep"]:
                reasons.append("Liquidity Sweep")
        else:
            ref = bear_fvgs[-1]
            entry_top, entry_50, entry_bot = ref["bottom"], ref["ce"], ref["top"]
            sl = ref["top"] + atr_val * 0.2
            basis = "Bearish FVG (50% CE)"
        reasons.extend(["Valid 50% BOS Downtrend", basis])
        if "SELL" in pa["signal"] or "Bearish" in pa["ema_trend"]:
            reasons.append(f"PA: {pa['pattern']}")
        risk = max(sl - entry_50, atr_val * 0.5)
        tp1 = entry_50 - rr_min * risk
        tp2 = min(recent_low, entry_50 - max(min_points, (rr_min + 1.0) * risk))
        pts_move = abs(entry_50 - tp2)
        meets_50 = pts_move >= min_points
        setup = {
            "direction": "SELL / SHORT",
            "status": f"✅ {pts_move:,.2f} pts Target (50+ Ready)" if meets_50 else f"⏳ {pts_move:,.2f} pts (< {min_points:.0f} pts min)",
            "pts_move": round(pts_move, 2),
            "basis": basis,
            "entry_top": round(entry_top, 4),
            "entry": round(entry_50, 4),
            "entry_bot": round(entry_bot, 4),
            "sl": round(sl, 4),
            "tp1": round(tp1, 4),
            "tp2": round(tp2, 4),
            "rr": round(pts_move / risk, 2),
            "score": min(5, len(reasons) + (1 if meets_50 else 0)),
            "reasons": reasons,
        }

    roadmap = {
        "bsl_target": round(recent_high, 4),
        "ssl_target": round(recent_low, 4),
        "strong_high": round(strong_high, 4) if strong_high else round(recent_high, 4),
        "strong_low": round(strong_low, 4) if strong_low else round(recent_low, 4),
        "buy_zone": f"{(valid_bull_obs[-1]['mid'] if valid_bull_obs else recent_low):,.4f}",
        "sell_zone": f"{(valid_bear_obs[-1]['mid'] if valid_bear_obs else recent_high):,.4f}",
    }

    return {
        "df": df,
        "trend": trend,
        "zone": zone,
        "equilibrium": equilibrium,
        "price_action": pa,
        "live_candle_desc": f"Close: {last_close:.4f} | ATR: {atr_val:.4f}",
        "roadmap": roadmap,
        "fvgs": fvgs,
        "order_blocks": order_blocks,
        "structure_events": structure_events,
        "sweeps": sweeps,
        "inducements": [],
        "setup": setup,
    }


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
    pa = detect_price_action(df)
    bin_psych = detect_binary_psychology(df)
    swing_highs, swing_lows = detect_swings(df, swing_lookback)

    fvgs = []
    for i in range(2, len(df)):
        h2, l2 = float(df["High"].iloc[i - 2]), float(df["Low"].iloc[i - 2])
        hc, lc = float(df["High"].iloc[i]), float(df["Low"].iloc[i])
        if h2 < lc:
            mit = bool((df["Low"].iloc[i + 1 :] <= h2).any()) if i + 1 < len(df) else False
            fvgs.append({"type": "Bullish FVG", "start": df.index[i - 1], "end": df.index[-1], "bottom": h2, "top": lc, "ce": (h2 + lc) / 2.0, "mitigated": mit})
        elif l2 > hc:
            mit = bool((df["High"].iloc[i + 1 :] >= l2).any()) if i + 1 < len(df) else False
            fvgs.append({"type": "Bearish FVG", "start": df.index[i - 1], "end": df.index[-1], "bottom": hc, "top": l2, "ce": (hc + l2) / 2.0, "mitigated": mit})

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
    live_candle_desc = f"Live candle is {candle_dir}; 3-bar momentum: {last_3_move:+.5f} | ATR: {atr_val:.5f}"

    ote_buy_high = round(recent_high - 0.618 * (recent_high - recent_low), 5)
    ote_buy_low = round(recent_high - 0.786 * (recent_high - recent_low), 5)
    ote_sell_low = round(recent_low + 0.618 * (recent_high - recent_low), 5)
    ote_sell_high = round(recent_low + 0.786 * (recent_high - recent_low), 5)

    bull_obs = [o for o in order_blocks if o["type"] == "Bullish OB" and not o["mitigated"] and o["bottom"] <= last_close]
    bear_obs = [o for o in order_blocks if o["type"] == "Bearish OB" and not o["mitigated"] and o["top"] >= last_close]
    bull_fvgs = [f for f in fvgs if f["type"] == "Bullish FVG" and not f["mitigated"] and f["bottom"] <= last_close]
    bear_fvgs = [f for f in fvgs if f["type"] == "Bearish FVG" and not f["mitigated"] and f["top"] >= last_close]

    if bull_obs:
        d_ref = bull_obs[-1]
        buy_entry, buy_sl = round(d_ref["top"], 5), round(d_ref["bottom"] - atr_mult * atr_val, 5)
        buy_label = "Unmitigated Bullish OB"
    elif bull_fvgs:
        d_ref = bull_fvgs[-1]
        buy_entry, buy_sl = round(d_ref["ce"], 5), round(d_ref["bottom"] - atr_mult * atr_val, 5)
        buy_label = "Bullish FVG (50% CE)"
    else:
        buy_entry, buy_sl = ote_buy_high, round(ote_buy_low - atr_mult * atr_val, 5)
        buy_label = "OTE Discount Zone (0.618-0.786)"

    if bear_obs:
        s_ref = bear_obs[-1]
        sell_entry, sell_sl = round(s_ref["bottom"], 5), round(s_ref["top"] + atr_mult * atr_val, 5)
        sell_label = "Unmitigated Bearish OB"
    elif bear_fvgs:
        s_ref = bear_fvgs[-1]
        sell_entry, sell_sl = round(s_ref["ce"], 5), round(s_ref["top"] + atr_mult * atr_val, 5)
        sell_label = "Bearish FVG (50% CE)"
    else:
        sell_entry, sell_sl = ote_sell_low, round(ote_sell_high + atr_mult * atr_val, 5)
        sell_label = "OTE Premium Zone (0.618-0.786)"

    dist_buy_pct = abs(last_close - buy_entry) / last_close * 100.0
    dist_sell_pct = abs(sell_entry - last_close) / last_close * 100.0

    roadmap = {
        "bsl_target": round(recent_high, 5),
        "ssl_target": round(recent_low, 5),
        "buy_zone": f"{buy_entry:,.4f} via {buy_label}",
        "sell_zone": f"{sell_entry:,.4f} via {sell_label}",
        "dist_buy_pct": round(dist_buy_pct, 2),
        "dist_sell_pct": round(dist_sell_pct, 2),
    }

    setup = None
    reasons = []
    pa_aligned_bull = "BUY" in pa["signal"] or "Bullish" in pa["ema_trend"]
    pa_aligned_bear = "SELL" in pa["signal"] or "Bearish" in pa["ema_trend"]

    checks = {
        "Order Flow Aligned": False,
        "Discount/Premium Zone": False,
        "Liquidity Sweep / IDM": False,
        "Price Action Strategy": False,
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
        if pa_aligned_bull:
            checks["Price Action Strategy"] = True
            reasons.append(f"PA: {pa['pattern']}")
        reasons.append(buy_label)

        risk = max(buy_entry - buy_sl, atr_val * 0.5)
        tp1 = buy_entry + rr_min * risk
        tp2 = max(recent_high, buy_entry + (rr_min + 1.0) * risk)
        status = "LIVE TRIGGER ZONE" if dist_buy_pct <= 0.25 else f"WAIT FOR PULLBACK ({dist_buy_pct:.2f}% away)"
        setup = {
            "direction": "BUY / LONG",
            "status": status,
            "basis": buy_label,
            "entry": round(buy_entry, 4),
            "sl": round(buy_sl, 4),
            "tp1": round(tp1, 4),
            "tp2": round(tp2, 4),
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
        if pa_aligned_bear:
            checks["Price Action Strategy"] = True
            reasons.append(f"PA: {pa['pattern']}")
        reasons.append(sell_label)

        risk = max(sell_sl - sell_entry, atr_val * 0.5)
        tp1 = sell_entry - rr_min * risk
        tp2 = min(recent_low, sell_entry - (rr_min + 1.0) * risk)
        status = "LIVE TRIGGER ZONE" if dist_sell_pct <= 0.25 else f"WAIT FOR RALLY ({dist_sell_pct:.2f}% away)"
        setup = {
            "direction": "SELL / SHORT",
            "status": status,
            "basis": sell_label,
            "entry": round(sell_entry, 4),
            "sl": round(sell_sl, 4),
            "tp1": round(tp1, 4),
            "tp2": round(tp2, 4),
            "rr": round((sell_entry - tp2) / risk, 2),
            "score": min(5, len(reasons)),
            "reasons": reasons,
        }

    # 1-Minute Binary Next-Candle Signal (CALL / PUT / WAIT)
    call_score, put_score = 0, 0
    call_reasons, put_reasons = [], []

    if trend == "Bullish":
        call_score += 1
        call_reasons.append("1m Bullish Order Flow")
    elif trend == "Bearish":
        put_score += 1
        put_reasons.append("1m Bearish Order Flow")

    if last_close < equilibrium:
        call_score += 1
        call_reasons.append("Discount Zone")
    else:
        put_score += 1
        put_reasons.append("Premium Zone")

    if "BUY" in pa["signal"]:
        call_score += 2
        call_reasons.append(f"1m {pa['pattern']}")
    elif "SELL" in pa["signal"]:
        put_score += 2
        put_reasons.append(f"1m {pa['pattern']}")

    if "Bullish" in pa["ema_trend"]:
        call_score += 1
        call_reasons.append("Above 20/50 EMA")
    elif "Bearish" in pa["ema_trend"]:
        put_score += 1
        put_reasons.append("Below 20/50 EMA")

    if any("Bullish" in s["type"] for s in sweeps[-2:]):
        call_score += 1
        call_reasons.append("Bullish Sweep")
    if any("Bearish" in s["type"] for s in sweeps[-2:]):
        put_score += 1
        put_reasons.append("Bearish Sweep")

    if bin_psych["doji_signal"] == "1st Doji Breakout CALL":
        call_score += 2
        call_reasons.append("1st Pure Doji Breakout")
    elif bin_psych["doji_signal"] == "1st Doji Breakout PUT":
        put_score += 2
        put_reasons.append("1st Pure Doji Breakout")

    if "CALL" in bin_psych["sureshot"]:
        call_score += 2
        call_reasons.append(bin_psych["sureshot"])
    elif "PUT" in bin_psych["sureshot"]:
        put_score += 2
        put_reasons.append(bin_psych["sureshot"])

    if "CALL" in bin_psych["fflc_signal"]:
        call_score += 2
        call_reasons.append(bin_psych["fflc_signal"])
    elif "PUT" in bin_psych["fflc_signal"]:
        put_score += 2
        put_reasons.append(bin_psych["fflc_signal"])

    if "CALL" in bin_psych["second_candle"]:
        call_score += 2
        call_reasons.append(bin_psych["second_candle"])
    elif "PUT" in bin_psych["second_candle"]:
        put_score += 2
        put_reasons.append(bin_psych["second_candle"])

    if "CALL" in bin_psych["shorts_signal"]:
        call_score += 2
        call_reasons.append(bin_psych["shorts_signal"])
    elif "PUT" in bin_psych["shorts_signal"]:
        put_score += 2
        put_reasons.append(bin_psych["shorts_signal"])

    if "Bullish Tailless" in bin_psych.get("masterclass_candle", ""):
        call_score += 1
        call_reasons.append("Bullish Tailless")
    elif "Bearish Tailless" in bin_psych.get("masterclass_candle", ""):
        put_score += 1
        put_reasons.append("Bearish Tailless")

    # Add advanced candle micro-structure bonuses
    if "Buyer" in bin_psych.get("candle_pressure", "") or "Bullish Body" in bin_psych.get("candle_pressure", ""):
        call_score += 1
        call_reasons.append(bin_psych["candle_pressure"])
    elif "Seller" in bin_psych.get("candle_pressure", "") or "Bearish Body" in bin_psych.get("candle_pressure", ""):
        put_score += 1
        put_reasons.append(bin_psych["candle_pressure"])

    if "Bullish" in bin_psych.get("momentum_dir", ""):
        call_score += 1
        call_reasons.append(bin_psych["momentum_dir"])
    elif "Bearish" in bin_psych.get("momentum_dir", ""):
        put_score += 1
        put_reasons.append(bin_psych["momentum_dir"])

    if bin_psych.get("snr_pos") == "At Support Zone":
        call_score += 1
        call_reasons.append("Support Bounce Zone")
    elif bin_psych.get("snr_pos") == "At Resistance Zone":
        put_score += 1
        put_reasons.append("Resistance Rejection Zone")

    # Trend is Your Friend: boost with-trend trades, penalize counter-trend
    t_dir = pa.get("trend_dir", "SIDEWAYS")
    trend_note = "Sideways (Neutral)"
    trend_bonus = 0
    if t_dir == "UP":
        call_score += 2
        call_reasons.append("Trend is Friend (Uptrend CALL)")
    elif t_dir == "DOWN":
        put_score += 2
        put_reasons.append("Trend is Friend (Downtrend PUT)")

    lean_side = "CALL" if call_score >= put_score else "PUT"
    if (t_dir == "UP" and lean_side == "CALL") or (t_dir == "DOWN" and lean_side == "PUT"):
        trend_bonus = 8
        trend_note = f"✅ With Trend ({pa.get('primary_trend', t_dir)})"
    elif t_dir in ("UP", "DOWN"):
        trend_bonus = -7
        trend_note = f"⚠️ Counter-Trend ({pa.get('primary_trend', t_dir)})"

    win_score = max(call_score, put_score)
    score_gap = abs(call_score - put_score)
    raw_strength = min(98, max(32, 42 + win_score * 5 + score_gap * 4 + trend_bonus))

    def _tier(pct: int, side_lbl: str) -> str:
        if pct >= 80:
            return f"🔥 SURESHOT STRONG {side_lbl}"
        if pct >= 66:
            return f"✅ GOOD {side_lbl}"
        if pct >= 52:
            return f"⚠️ MODERATE {side_lbl}"
        return "🛑 WEAK / AVOID"

    if not bin_psych["market_ok"]:
        binary_signal = {
            "call_put": "AVOID / WAIT — Stuck Choppy Market (R-G-R-G)",
            "side": "WAIT",
            "lean_side": lean_side,
            "strength_pct": 28,
            "strength_label": "🛑 WEAK / AVOID",
            "confidence": 1, "trend_note": trend_note,
            "reasons": ["Stuck linear R-G-R-G chop detected"],
        }
    elif bin_psych["is_exhaustion"]:
        binary_signal = {
            "call_put": "AVOID / WAIT — Exhaustion Candle Detected",
            "side": "WAIT",
            "lean_side": lean_side,
            "strength_pct": 32,
            "strength_label": "🛑 WEAK / AVOID",
            "confidence": 1, "trend_note": trend_note,
            "reasons": ["Abnormally large shaved exhaustion candle"],
        }
    elif bin_psych.get("is_abnormal_wick"):
        binary_signal = {
            "call_put": "AVOID / WAIT — Abnormal 3x+ Wick Hammer",
            "side": "WAIT",
            "lean_side": lean_side,
            "strength_pct": 30,
            "strength_label": "🛑 WEAK / AVOID",
            "confidence": 1, "trend_note": trend_note,
            "reasons": ["Excessive 3x+ wicks indicate unstable price"],
        }
    elif call_score >= 3 and call_score > put_score:
        binary_signal = {
            "call_put": "CALL (HIGHER) — Next 1m Candle",
            "side": "CALL",
            "lean_side": "CALL",
            "strength_pct": raw_strength,
            "strength_label": _tier(raw_strength, "CALL"),
            "confidence": min(5, call_score), "trend_note": trend_note,
            "reasons": call_reasons,
        }
    elif put_score >= 3 and put_score > call_score:
        binary_signal = {
            "call_put": "PUT (LOWER) — Next 1m Candle",
            "side": "PUT",
            "lean_side": "PUT",
            "strength_pct": raw_strength,
            "strength_label": _tier(raw_strength, "PUT"),
            "confidence": min(5, put_score), "trend_note": trend_note,
            "reasons": put_reasons,
        }
    else:
        binary_signal = {
            "call_put": f"WAIT — Weak Setup (Leaning {lean_side})",
            "side": "WAIT",
            "lean_side": lean_side,
            "strength_pct": min(54, raw_strength),
            "strength_label": "⚠️ MODERATE / WAIT",
            "confidence": max(call_score, put_score), "trend_note": trend_note,
            "reasons": call_reasons if call_score >= put_score else put_reasons,
        }

    return {
        "df": df,
        "trend": trend,
        "zone": zone,
        "equilibrium": equilibrium,
        "price_action": pa,
        "live_candle_desc": live_candle_desc,
        "roadmap": roadmap,
        "binary_signal": binary_signal,
        "binary_psychology": bin_psych,
        "fvgs": fvgs,
        "order_blocks": order_blocks,
        "structure_events": structure_events,
        "sweeps": sweeps,
        "inducements": inducements,
        "checks": checks,
        "setup": setup,
    }


def to_tradingview_symbol(ticker: str) -> str:
    if ticker.endswith("=X"):
        pair = ticker.replace("=X", "")
        if len(pair) == 3:
            pair = "USD" + pair
        return f"FX:{pair}"
    if ticker.endswith("-USD"):
        return f"BINANCE:{ticker.replace('-USD', 'USDT')}"
    mapping = {
        "GC=F": "OANDA:XAUUSD", "SI=F": "OANDA:XAGUSD", "CL=F": "NYMEX:CL1!",
        "BZ=F": "ICEEUR:BRN1!", "NG=F": "NYMEX:NG1!", "HG=F": "COMEX:HG1!",
        "^GSPC": "SP:SPX", "^DJI": "DJ:DJI", "^NDX": "NASDAQ:NDX",
        "^FTSE": "TVC:UKX", "^GDAXI": "XETR:DAX", "^FCHI": "EURONEXT:PX1",
        "^N225": "TVC:NI225", "^HSI": "HSI:HSI", "^NSEI": "NSE:NIFTY",
        "^NSEBANK": "NSE:BANKNIFTY", "^BSESN": "BSE:SENSEX",
    }
    return mapping.get(ticker, ticker.replace(".NS", ""))


def render_tradingview_live_widget(ticker: str, is_mobile: bool, is_maximized: bool = False, smc: dict | None = None, interval: str = "1") -> None:
    tv_sym = to_tradingview_symbol(ticker)
    tv_tf_map = {"1m": "1", "5m": "5", "15m": "15", "1h": "60", "1d": "D"}
    tv_tf = tv_tf_map.get(interval, "1")
    h = (640 if is_mobile else 820) if is_maximized else (420 if is_mobile else 560)
    if smc:
        obs = [o for o in smc.get("order_blocks", []) if not o.get("mitigated")]
        ob_txt = f"{obs[-1]['bottom']:,.4f}–{obs[-1]['top']:,.4f}" if obs else "None"
        evs = smc.get("structure_events", [])
        ev_txt = f"{evs[-1]['label']} ({evs[-1]['direction']} @ {evs[-1]['price']:,.4f})" if evs else "Pending"
        rm = smc.get("roadmap", {})
        st.markdown(
            f"<div style='background:#F4F7FB;border:1px solid #D6E2F5;border-radius:8px;padding:7px 12px;margin-bottom:6px;font-size:12px;color:#0B2545;'>"
            f"📺 <b>TradingView 60fps + SMC:</b> Flow <b>{smc.get('trend', 'Neutral')}</b> &nbsp;|&nbsp; "
            f"🟥 <b>Red OB:</b> <code>{ob_txt}</code> &nbsp;|&nbsp; "
            f"🔵🟡 <b>BOS/CHoCH:</b> <code>{ev_txt}</code> &nbsp;|&nbsp; "
            f"🧲 <b>BSL/SSL:</b> <code>{rm.get('bsl_target', 0):,.4f}</code> / <code>{rm.get('ssl_target', 0):,.4f}</code>"
            f"</div>",
            unsafe_allow_html=True,
        )
    widget_html = f"""
    <div class="tradingview-widget-container" style="height:{h}px;width:100%;">
      <div id="tv_live_box" style="height:{h}px;width:100%;"></div>
      <script type="text/javascript" src="https://s3.tradingview.com/tv.js"></script>
      <script type="text/javascript">
      new TradingView.widget({{
        "autosize": true,
        "symbol": "{tv_sym}",
        "interval": "{tv_tf}",
        "timezone": "Asia/Kolkata",
        "theme": "light",
        "style": "1",
        "locale": "en",
        "allow_symbol_change": true,
        "studies": ["MAExp@tv-basicstudies"],
        "container_id": "tv_live_box"
      }});
      </script>
    </div>
    """
    components.html(widget_html, height=h + 10, scrolling=False)


# ---------------------------------------------------------------------------
# TradingView Chart with Auto-Shaded OB/FVG Rectangles & 2-Click Rectangle Tool
# ---------------------------------------------------------------------------
def render_tradingview_chart(
    smc: dict,
    is_mobile: bool,
    show_ob: bool,
    show_fvg: bool,
    show_sweeps: bool,
    show_structure: bool,
    show_ema: bool,
    binary_mode: bool = False,
    chart_key: str = "default",
    is_maximized: bool = False,
) -> None:
    df = smc["df"].copy()
    df = df[~df.index.duplicated(keep="last")].sort_index()
    pa = smc["price_action"]

    last_px = float(df["Close"].iloc[-1])
    decimals = 5 if last_px < 10 else (3 if last_px < 500 else 2)
    candles = []
    volumes = []
    ema20_pts = []
    ema50_pts = []
    for ts, row in df.iterrows():
        t_sec = int(ts.timestamp())
        o, h, l, c = float(row["Open"]), float(row["High"]), float(row["Low"]), float(row["Close"])
        candles.append({
            "time": t_sec,
            "open": round(o, decimals),
            "high": round(h, decimals),
            "low": round(l, decimals),
            "close": round(c, decimals),
        })
        if "Volume" in df.columns and not pd.isna(row["Volume"]) and float(row["Volume"]) > 0:
            volumes.append({
                "time": t_sec,
                "value": float(row["Volume"]),
                "color": "rgba(0, 168, 107, 0.35)" if c >= o else "rgba(225, 29, 72, 0.35)",
            })
        ema20_pts.append({"time": t_sec, "value": round(float(pa["ema20_series"].loc[ts]), decimals)})
        ema50_pts.append({"time": t_sec, "value": round(float(pa["ema50_series"].loc[ts]), decimals)})

    last_t_sec = int(df.index[-1].timestamp())
    auto_rects = []
    if show_ob:
        for ob in [o for o in smc["order_blocks"] if not o["mitigated"]][-3:]:
            auto_rects.append({
                "t1": int(ob["start"].timestamp()),
                "t2": last_t_sec,
                "p1": round(ob["top"], decimals),
                "p2": round(ob["bottom"], decimals),
                "fill": "rgba(220, 38, 38, 0.18)",
                "stroke": "rgba(220, 38, 38, 0.65)",
                "label": ob["type"],
            })
    if show_fvg:
        for fvg in [f for f in smc["fvgs"] if not f["mitigated"]][-3:]:
            is_bull = "Bullish" in fvg["type"]
            auto_rects.append({
                "t1": int(fvg["start"].timestamp()),
                "t2": last_t_sec,
                "p1": round(fvg["top"], decimals),
                "p2": round(fvg["bottom"], decimals),
                "fill": "rgba(29, 99, 220, 0.14)" if is_bull else "rgba(217, 119, 6, 0.15)",
                "stroke": "#1D63DC" if is_bull else "#D97706",
                "label": fvg["type"],
            })

    # Keep ONLY the latest active BOS / CHoCH (remove old/used ones)
    all_evs = smc.get("structure_events", [])
    latest_bos = next((e for e in reversed(all_evs) if e["label"] == "BOS"), None)
    latest_choch = next((e for e in reversed(all_evs) if e["label"] == "CHoCH"), None)
    active_evs = []
    if latest_bos and latest_choch:
        if latest_choch["pos"] > latest_bos["pos"]:
            # New CHoCH supersedes old BOS
            active_evs = [latest_choch]
        else:
            # New BOS formed; drop old CHoCH if BOS is strictly newer by >1 event
            bos_count_after = sum(1 for e in all_evs if e["label"] == "BOS" and e["pos"] > latest_choch["pos"])
            active_evs = [latest_bos] if bos_count_after >= 2 else [latest_choch, latest_bos]
    elif latest_bos:
        active_evs = [latest_bos]
    elif latest_choch:
        active_evs = [latest_choch]

    atr_now = float(df["ATR"].iloc[-1]) if "ATR" in df.columns else abs(last_px * 0.002)
    near_thresh = max(atr_now * 2.0, last_px * 0.0035)
    near_alerts = []

    markers = []
    if show_structure:
        for ev in active_evs:
            is_bull = ev["direction"] == "Bullish"
            markers.append({
                "time": int(ev["time"].timestamp()),
                "position": "aboveBar" if is_bull else "belowBar",
                "color": "#1D63DC" if ev["label"] == "BOS" else "#EAB308",
                "shape": "arrowUp" if is_bull else "arrowDown",
                "text": ev["label"],
            })
    if show_sweeps:
        for sw in smc["sweeps"][-4:]:
            is_bull = "Bullish" in sw["type"]
            markers.append({
                "time": int(sw["time"].timestamp()),
                "position": "belowBar" if is_bull else "aboveBar",
                "color": "#D97706",
                "shape": "circle",
                "text": "Sweep",
            })
    # Append Transparent Projected Next Candle ("Ghost Candle") for CALL/BUY or PUT/SELL
    diffs = df.index.to_series().diff().dropna().dt.total_seconds()
    step_sec = int(diffs.median()) if not diffs.empty and diffs.median() > 0 else 60
    next_t_sec = last_t_sec + step_sec
    atr_step = float(df["ATR"].iloc[-1]) if "ATR" in df.columns else abs(last_px * 0.001)
    atr_step = max(atr_step * 0.75, last_px * 0.0003)

    next_dir = None
    strength_pct = 70
    is_lean = False
    if binary_mode:
        bsig = smc["binary_signal"]
        strength_pct = bsig.get("strength_pct", 55)
        if bsig["side"] in ("CALL", "PUT"):
            next_dir = bsig["side"]
        else:
            next_dir = bsig.get("lean_side", "CALL")
            is_lean = True
    elif smc["setup"]:
        next_dir = "CALL" if "BUY" in smc["setup"]["direction"] else "PUT"

    scale_f = max(0.55, min(1.35, strength_pct / 75.0))
    proj_step = atr_step * scale_f
    alpha_fill = "0.18" if is_lean else "0.34"

    if next_dir == "CALL":
        g_open = round(last_px, decimals)
        g_close = round(last_px + proj_step, decimals)
        candles.append({
            "time": next_t_sec,
            "open": g_open,
            "high": round(g_close + proj_step * 0.22, decimals),
            "low": round(g_open - proj_step * 0.15, decimals),
            "close": g_close,
            "color": f"rgba(0, 168, 107, {alpha_fill})",
            "borderColor": "#059669",
            "wickColor": "rgba(5, 150, 105, 0.70)",
        })
        lbl = f"LEAN {strength_pct}% CALL" if is_lean else f"NEXT {strength_pct}% CALL"
        markers.append({
            "time": next_t_sec,
            "position": "aboveBar",
            "color": "#059669",
            "shape": "arrowUp",
            "text": lbl,
        })
    elif next_dir == "PUT":
        g_open = round(last_px, decimals)
        g_close = round(last_px - proj_step, decimals)
        candles.append({
            "time": next_t_sec,
            "open": g_open,
            "high": round(g_open + proj_step * 0.15, decimals),
            "low": round(g_close - proj_step * 0.22, decimals),
            "close": g_close,
            "color": f"rgba(225, 29, 72, {alpha_fill})",
            "borderColor": "#DC2626",
            "wickColor": "rgba(220, 38, 38, 0.70)",
        })
        lbl = f"LEAN {strength_pct}% PUT" if is_lean else f"NEXT {strength_pct}% PUT"
        markers.append({
            "time": next_t_sec,
            "position": "belowBar",
            "color": "#DC2626",
            "shape": "arrowDown",
            "text": lbl,
        })

    markers.sort(key=lambda m: m["time"])

    price_lines = []
    if show_structure:
        for ev in active_evs:
            ev_px = float(ev["price"])
            is_near = abs(last_px - ev_px) <= near_thresh
            if is_near:
                near_alerts.append(f"⚡ NEAR {ev['label']}")
            if ev["label"] == "CHoCH":
                price_lines.append({
                    "price": round(ev_px, decimals),
                    "color": "rgba(234, 179, 8, 0.96)" if is_near else "rgba(234, 179, 8, 0.62)",
                    "lineWidth": 3 if is_near else 1,
                    "lineStyle": 0 if is_near else 2,
                    "title": f"⚡ NEAR CHoCH ({ev['direction']})" if is_near else f"CHoCH ({ev['direction']})",
                })
            else:
                price_lines.append({
                    "price": round(ev_px, decimals),
                    "color": "rgba(29, 99, 220, 0.95)" if is_near else "rgba(29, 99, 220, 0.58)",
                    "lineWidth": 3 if is_near else 1,
                    "lineStyle": 0 if is_near else 2,
                    "title": f"⚡ NEAR BOS ({ev['direction']})" if is_near else f"BOS ({ev['direction']})",
                })

    if show_ob:
        for ob in [o for o in smc["order_blocks"] if not o["mitigated"]][-3:]:
            ob_mid = (float(ob["top"]) + float(ob["bottom"])) / 2.0
            if abs(last_px - ob_mid) <= near_thresh or (float(ob["bottom"]) <= last_px <= float(ob["top"])):
                near_alerts.append("⚡ NEAR RED OB")
                price_lines.append({
                    "price": round(float(ob["top"]), decimals),
                    "color": "rgba(220, 38, 38, 0.88)",
                    "lineWidth": 2,
                    "lineStyle": 0,
                    "title": "⚡ NEAR OB TOP",
                })
                price_lines.append({
                    "price": round(float(ob["bottom"]), decimals),
                    "color": "rgba(220, 38, 38, 0.88)",
                    "lineWidth": 2,
                    "lineStyle": 0,
                    "title": "⚡ NEAR OB LOW",
                })
                break
    roadmap = smc["roadmap"]
    if binary_mode:
        bp = smc["binary_psychology"]
        if bp["doji_high"] is not None and bp["doji_low"] is not None:
            price_lines.append({"price": bp["doji_high"], "color": "#7C3AED", "lineWidth": 1, "lineStyle": 2, "title": "Doji High"})
            price_lines.append({"price": bp["doji_low"], "color": "#7C3AED", "lineWidth": 1, "lineStyle": 2, "title": "Doji Low"})

    price_lines.extend([
        {"price": roadmap["bsl_target"], "color": "#64748B", "lineWidth": 1, "lineStyle": 3, "title": "BSL High"},
        {"price": roadmap["ssl_target"], "color": "#64748B", "lineWidth": 1, "lineStyle": 3, "title": "SSL Low"},
    ])

    chart_height = (620 if is_mobile else 820) if is_maximized else (400 if is_mobile else 560)
    initial_bars = 35 if is_mobile else 55

    html_code = f"""
    <!DOCTYPE html>
    <html>
    <head>
      <script src="https://unpkg.com/lightweight-charts@4.2.0/dist/lightweight-charts.standalone.production.js"></script>
      <style>
        body {{ margin: 0; padding: 0; background: #FFFFFF; font-family: Inter, -apple-system, sans-serif; }}
        .tv-toolbar {{
          display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 6px;
          padding: 8px 12px; background: #F8FAFC; border-bottom: 1px solid #DCE6F5;
          font-size: 12px; color: #0B2545;
        }}
        .tv-btns button {{
          background: #FFFFFF; border: 1px solid #CBD9EE; color: #0B2545;
          padding: 4px 10px; border-radius: 6px; cursor: pointer; font-weight: 600; margin-left: 4px;
        }}
        .tv-btns button.active {{ background: #1D63DC; color: #FFFFFF; border-color: #1D63DC; }}
        .tv-btns button:hover {{ border-color: #1D63DC; color: #1D63DC; }}
        .tv-btns button.active:hover {{ color: #FFFFFF; }}
        #chart-wrap {{ position: relative; width: 100%; height: {chart_height}px; }}
        #tv-chart {{ width: 100%; height: 100%; }}
        #draw-canvas {{ position: absolute; top: 0; left: 0; width: 100%; height: 100%; pointer-events: none; z-index: 10; }}
      </style>
    </head>
    <body>
      <div class="tv-toolbar">
        <span id="tool-hint"><b>Abhi TradingView</b> — {" &nbsp;|&nbsp; ".join(near_alerts) if near_alerts else "Active BOS/CHoCH Only • Shaded Red OB &amp; FVG"}</span>
        <div class="tv-btns">
          <button id="btn-rect" onclick="toggleRectTool()">▭ Rectangle Tool</button>
          <button onclick="clearRects()">🗑️ Clear</button>
          <button onclick="zoomBars(30)">Zoom In</button>
          <button onclick="zoomBars(80)">Zoom Out</button>
          <button onclick="chart.timeScale().fitContent()">Fit All</button>
        </div>
      </div>
      <div id="chart-wrap">
        <div id="tv-chart"></div>
        <canvas id="draw-canvas"></canvas>
      </div>
      <script>
        const candles = {json.dumps(candles)};
        const volumes = {json.dumps(volumes)};
        const ema20Pts = {json.dumps(ema20_pts)};
        const ema50Pts = {json.dumps(ema50_pts)};
        const showEma = {json.dumps(show_ema)};
        const markers = {json.dumps(markers)};
        const priceLines = {json.dumps(price_lines)};
        const autoRects = {json.dumps(auto_rects)};

        const chartEl = document.getElementById('tv-chart');
        const chart = LightweightCharts.createChart(chartEl, {{
          width: chartEl.clientWidth || window.innerWidth || 800,
          height: {chart_height},
          layout: {{ background: {{ color: '#FFFFFF' }}, textColor: '#0B2545' }},
          grid: {{ vertLines: {{ color: '#EBF1FA' }}, horzLines: {{ color: '#EBF1FA' }} }},
          crosshair: {{ mode: LightweightCharts.CrosshairMode.Normal }},
          rightPriceScale: {{
            borderColor: '#DCE6F5',
            autoScale: true,
            scaleMargins: {{ top: 0.12, bottom: 0.18 }},
          }},
          timeScale: {{
            borderColor: '#DCE6F5',
            timeVisible: true,
            secondsVisible: false,
            rightOffset: 5,
            barSpacing: 11,
            minBarSpacing: 4,
          }},
          kineticScroll: {{ touch: true, mouse: true }},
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
          priceFormat: {{ type: 'price', precision: {decimals}, minMove: {10 ** (-decimals)} }},
        }});
        candleSeries.setData(candles);

        if (showEma) {{
          const ema20Line = chart.addLineSeries({{ color: '#1D63DC', lineWidth: 1.5, title: 'EMA 20' }});
          ema20Line.setData(ema20Pts);
          const ema50Line = chart.addLineSeries({{ color: '#D97706', lineWidth: 1.5, title: 'EMA 50' }});
          ema50Line.setData(ema50Pts);
        }}

        if (volumes.length > 0) {{
          const volSeries = chart.addHistogramSeries({{
            priceFormat: {{ type: 'volume' }},
            priceScaleId: '',
          }});
          volSeries.priceScale().applyOptions({{ scaleMargins: {{ top: 0.85, bottom: 0 }} }});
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

        const canvas = document.getElementById('draw-canvas');
        const ctx = canvas.getContext('2d');
        let rectMode = false;
        let firstCorner = null;
        let customRects = [];

        function resizeCanvas() {{
          const wrap = document.getElementById('chart-wrap');
          canvas.width = wrap.clientWidth;
          canvas.height = wrap.clientHeight;
          redrawAll();
        }}

        function toggleRectTool() {{
          rectMode = !rectMode;
          firstCorner = null;
          document.getElementById('btn-rect').classList.toggle('active', rectMode);
          canvas.style.pointerEvents = rectMode ? 'auto' : 'none';
          document.getElementById('tool-hint').innerHTML = rectMode
            ? '<b>▭ Rectangle Mode ON:</b> Click 2 corners on the chart to draw a Rectangle box'
            : '<b>Abhi TradingView</b> — Scroll/Pinch Zoom • Drag Pan • Shaded OB &amp; FVG Rectangles';
        }}

        function clearRects() {{
          customRects = [];
          firstCorner = null;
          redrawAll();
        }}

        function redrawAll() {{
          ctx.clearRect(0, 0, canvas.width, canvas.height);

          autoRects.forEach(r => {{
            const x1 = chart.timeScale().timeToCoordinate(r.t1);
            const x2 = chart.timeScale().timeToCoordinate(r.t2);
            const y1 = candleSeries.priceToCoordinate(r.p1);
            const y2 = candleSeries.priceToCoordinate(r.p2);
            if (x1 === null || x2 === null || y1 === null || y2 === null) return;
            const left = Math.min(x1, x2);
            const width = Math.max(Math.abs(x2 - x1), 24);
            const top = Math.min(y1, y2);
            const height = Math.max(Math.abs(y2 - y1), 6);

            ctx.fillStyle = r.fill;
            ctx.fillRect(left, top, width, height);
            ctx.lineWidth = 1.4;
            ctx.strokeStyle = r.stroke;
            ctx.strokeRect(left, top, width, height);

            ctx.font = '600 11px Inter, sans-serif';
            ctx.fillStyle = r.stroke;
            ctx.fillText(r.label, left + 6, top + 13);
          }});

          customRects.forEach(r => {{
            const left = Math.min(r.x1, r.x2);
            const top = Math.min(r.y1, r.y2);
            const w = Math.abs(r.x2 - r.x1);
            const h = Math.abs(r.y2 - r.y1);
            ctx.fillStyle = 'rgba(29, 99, 220, 0.16)';
            ctx.fillRect(left, top, w, h);
            ctx.lineWidth = 2;
            ctx.strokeStyle = '#1D63DC';
            ctx.strokeRect(left, top, w, h);
          }});

          if (firstCorner) {{
            ctx.beginPath();
            ctx.arc(firstCorner.x, firstCorner.y, 4, 0, Math.PI * 2);
            ctx.fillStyle = '#1D63DC';
            ctx.fill();
          }}
        }}

        canvas.addEventListener('click', (e) => {{
          if (!rectMode) return;
          const rect = canvas.getBoundingClientRect();
          const pt = {{ x: e.clientX - rect.left, y: e.clientY - rect.top }};
          if (!firstCorner) {{
            firstCorner = pt;
          }} else {{
            customRects.push({{ x1: firstCorner.x, y1: firstCorner.y, x2: pt.x, y2: pt.y }});
            firstCorner = null;
            toggleRectTool();
          }}
          redrawAll();
        }});

        const storageKey = 'abhi_tv_zoom_{chart_key}';
        function zoomBars(count) {{
          const total = candles.length;
          if (total > count) {{
            chart.timeScale().setVisibleLogicalRange({{ from: total - count, to: total + 2 }});
          }} else {{
            chart.timeScale().fitContent();
          }}
          setTimeout(redrawAll, 30);
        }}

        // Restore saved zoom/pan position so auto-refresh never zooms out
        const savedRangeRaw = localStorage.getItem(storageKey);
        if (savedRangeRaw) {{
          try {{
            const saved = JSON.parse(savedRangeRaw);
            if (typeof saved.from === 'number' && typeof saved.to === 'number') {{
              chart.timeScale().setVisibleLogicalRange(saved);
            }} else {{
              zoomBars({initial_bars});
            }}
          }} catch (e) {{
            zoomBars({initial_bars});
          }}
        }} else {{
          zoomBars({initial_bars});
        }}

        chart.timeScale().subscribeVisibleLogicalRangeChange((range) => {{
          if (range) {{
            localStorage.setItem(storageKey, JSON.stringify(range));
          }}
          redrawAll();
        }});
        resizeCanvas();

        const ro = new ResizeObserver(() => {{
          if (chartEl.clientWidth > 0) {{
            chart.applyOptions({{ width: chartEl.clientWidth, height: {chart_height} }});
            resizeCanvas();
          }}
        }});
        ro.observe(document.getElementById('chart-wrap'));
      </script>
    </body>
    </html>
    """
    components.html(html_code, height=chart_height + 54, scrolling=False)



def render_gemini_news_assistant(
    ticker: str,
    label: str,
    feed_choice: str,
    news_lang: str,
    gemini_key: str,
    state_key: str,
    expanded: bool = False,
) -> list[dict]:
    news_items = fetch_news(ticker, feed_choice, limit=10, fallback_query=label)
    with st.expander(f"📰 Gemini AI News Assistant — {label}", expanded=expanded):
        na1, na2 = st.columns([2, 3])
        with na1:
            if st.button("🤖 Analyze News Impact with Gemini AI", key=f"btn_{state_key}", use_container_width=True, type="primary"):
                if not gemini_key and not free_key:
                    st.warning("Add `GEMINI_API_KEY` in Streamlit Secrets or the sidebar first.")
                elif news_items:
                    headlines_t = tuple(n["title"] for n in news_items)
                    with st.spinner("Gemini AI is reading live market news..."):
                        st.session_state[state_key] = summarize_news_with_gemini(headlines_t, f"{label} ({ticker})", gemini_key, news_lang, ai_provider, free_key, free_url)
                else:
                    st.info("No live headlines found for this symbol right now.")
        with na2:
            if st.session_state.get(state_key) and st.button("Clear News AI", key=f"clr_{state_key}"):
                st.session_state[state_key] = ""

        if st.session_state.get(state_key):
            st.markdown(
                f"<div class='ai-verdict-card'><b>🤖 Gemini AI News Impact ({label})</b><br>{st.session_state[state_key]}</div>",
                unsafe_allow_html=True,
            )

        bull_c = sum(1 for n in news_items if n["sentiment"] == "Bullish")
        bear_c = sum(1 for n in news_items if n["sentiment"] == "Bearish")
        st.markdown(f"**Headline Sentiment:** 🟢 {bull_c} Bullish | 🔴 {bear_c} Bearish | ⚪ {len(news_items) - bull_c - bear_c} Neutral")
        for item in news_items[:8]:
            badge = "🟢" if item["sentiment"] == "Bullish" else ("🔴" if item["sentiment"] == "Bearish" else "⚪")
            st.markdown(f"{badge} **[{item['title']}]({item['link']})** — *{item['published']}*")
    return news_items

# ---------------------------------------------------------------------------
# App State, Top 2-Mode Menu & Hero Header
# ---------------------------------------------------------------------------
if "active_label" not in st.session_state:
    st.session_state.active_label = "Nifty 50"
if "active_ticker" not in st.session_state:
    st.session_state.active_ticker = "^NSEI"
if "binary_label" not in st.session_state:
    st.session_state.binary_label = "EUR/USD"
if "binary_ticker" not in st.session_state:
    st.session_state.binary_ticker = "EURUSD=X"
if "ai_trade_verdict" not in st.session_state:
    st.session_state.ai_trade_verdict = ""
if "ai_binary_verdict" not in st.session_state:
    st.session_state.ai_binary_verdict = ""
if "global_cat" not in st.session_state:
    st.session_state.global_cat = list(GLOBAL_DERIVATIVES_CATALOG.keys())[0]
if "global_label" not in st.session_state:
    st.session_state.global_label = "Nifty 50 (Index / Gift Nifty Proxy)"
if "global_ticker" not in st.session_state:
    st.session_state.global_ticker = "^NSEI"
if "ai_global_verdict" not in st.session_state:
    st.session_state.ai_global_verdict = ""
if "ai_news_summary" not in st.session_state:
    st.session_state.ai_news_summary = ""
if "ai_bin_news_summary" not in st.session_state:
    st.session_state.ai_bin_news_summary = ""
if "ai_glob_news_summary" not in st.session_state:
    st.session_state.ai_glob_news_summary = ""
if "chart_maximized" not in st.session_state:
    st.session_state.chart_maximized = False

global_gemini_key, has_global_key = get_global_gemini_key()

st.markdown(
    """
    <div class="hero-banner">
        <p class="hero-title">💎 Abhi TradingView</p>
        <div class="hero-sub">Stocks &amp; SMC • 1-Min Binary Sureshot • Global &amp; Derivatives Pro • Gemini AI News &amp; Chart Assistant</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# Top Dropdown Menus: Workspace + Desktop/Mobile + Auto-Refresh
nav1, nav2, nav3 = st.columns([2.0, 1.3, 1.1])
app_mode = nav1.selectbox(
    "Workspace",
    ["📈 Stocks & SMC Terminal", "⚡ Binary Trading (1m Expiry)", "🌐 Global & Derivatives Pro"],
    index=0,
)
view_mode = nav2.selectbox("Layout Version", ["💻 Desktop Version", "📱 Mobile Version"], index=0)
is_mobile = "Mobile" in view_mode
refresh_sec = nav3.selectbox("Auto-Refresh", ["Off", "5 sec", "10 sec", "30 sec"], index=2)

with st.sidebar:
    st.header("⚙️ Chart & Strategy Settings")
    swing_lookback = st.slider("Swing Sensitivity", 3, 10, 5)
    rr_min = st.slider("Minimum R:R (Target 1)", 1.5, 4.0, 2.0, 0.5)
    atr_mult = st.slider("Stop-Loss ATR Buffer", 0.05, 0.50, 0.15, 0.05)

    show_ob = st.checkbox("Show Order Blocks (OB Rectangles)", value=True)
    show_fvg = st.checkbox("Show Fair Value Gaps (FVG Rectangles)", value=True)
    show_structure = st.checkbox("Show BOS / CHoCH Markers", value=True)
    show_sweeps = st.checkbox("Show IDM & Fake Breakouts", value=True)
    show_ema = st.checkbox("Show Price Action EMAs (20 & 50)", value=True)

    st.divider()
    st.subheader("💰 Position Size Calculator")
    capital = st.number_input("Trading Capital (₹ / $)", min_value=1000, value=50000, step=5000)
    risk_pct = st.slider("Risk per Trade (%)", 0.5, 5.0, 1.0, 0.5)

    st.divider()
    st.subheader("🤖 AI Provider (On-Demand)")
    ai_provider = st.selectbox("Select AI Engine", ["Auto (FreeLLMAPI -> Gemini)", "FreeLLMAPI (Local)", "Gemini API Only"])
    feed_choice = st.selectbox("News Feed", list(DEFAULT_RSS_FEEDS.keys()))
    news_lang = st.selectbox("AI Language", ["Tenglish (Telugu + English)", "English"])
    free_key = st.text_input("FreeLLMAPI Key (Optional Local Router)", type="password", value="")
    free_url = st.text_input("FreeLLMAPI Base URL", value="http://127.0.0.1:31415/v1")
    if has_global_key:
        st.success("✅ Gemini AI Ready for All Browsers (Secrets)")
        gemini_key = global_gemini_key
    else:
        gemini_key = st.text_input("Gemini Free API Key (or set in Streamlit Secrets)", type="password", value="")

run_every_map = {"Off": None, "5 sec": 5, "10 sec": 10, "30 sec": 30}
run_every_val = run_every_map[refresh_sec]


# ===========================================================================
# MODE 1: STOCKS & SMC TERMINAL (Unchanged, Separate Workspace)
# ===========================================================================
if app_mode == "📈 Stocks & SMC Terminal":
    stock_choices = {**CORE_MARKETS, **{name: t for name, t in TRENDING_UNIVERSE}}
    mc1, mc2, mc3, mc4 = st.columns([2.0, 1.0, 1.5, 0.9])
    sel_stock_name = mc1.selectbox("Select Market / Stock", list(stock_choices.keys()), label_visibility="collapsed")
    interval = mc2.selectbox("Timeframe", ["1m", "5m", "15m", "1h"], index=1, label_visibility="collapsed")
    m1_chart_view = mc3.selectbox("Chart View", ["⚡ Abhi SMC 60fps Chart", "📺 TradingView 60fps + SMC", "🔀 Both (SMC + TradingView 60fps)"], index=0, label_visibility="collapsed")
    with mc4:
        if st.button("🔄 Refresh", use_container_width=True):
            st.cache_data.clear()

    period_map = {"1m": "1d", "5m": "5d", "15m": "1mo", "1h": "3mo"}
    period = period_map[interval]

    custom_t = st.text_input("Or Type Custom Symbol", placeholder="e.g. TATAPOWER.NS, NVDA, SOL-USD", label_visibility="collapsed").strip().upper()
    if custom_t:
        st.session_state.active_label = custom_t
        st.session_state.active_ticker = custom_t
    else:
        st.session_state.active_label = sel_stock_name
        st.session_state.active_ticker = stock_choices[sel_stock_name]

    with st.expander("🏆 Auto-Analyze All Stocks & Show Best Ready Trade", expanded=False):
        if st.button("🔍 Scan Best Stock / Index Setup Now", type="primary", key="scan_m1"):
            st.session_state["m1_scan"] = scan_best_setups(stock_choices, interval, period, mode="smc")
        if st.session_state.get("m1_scan"):
            best = st.session_state["m1_scan"][0]
            st.success(f"**Best Ready Setup:** {best['Live']} **{best['Name']}** ({best['Ticker']}) — **{best['Signal']}** | Price: `{best['Price']}` | Confluence: `{best['Score']}/5`")
            st.dataframe(pd.DataFrame(st.session_state["m1_scan"]), use_container_width=True)

    def render_stocks_terminal() -> None:
        ticker = st.session_state.active_ticker
        label = st.session_state.active_label
        df = fetch_ohlcv(ticker, interval, period)
        if df.empty:
            st.warning(f"No live data returned for `{ticker}` on `{interval}` right now.")
            return

        smc = detect_smc(df, swing_lookback=swing_lookback, rr_min=rr_min, atr_mult=atr_mult)
        pa = smc["price_action"]
        news_items = fetch_news(ticker, feed_choice)
        last_price = float(df["Close"].iloc[-1])
        prev_price = float(df["Close"].iloc[-2]) if len(df) > 1 else last_price
        delta = last_price - prev_price

        mkt_status, is_live = get_market_status(df, ticker, interval)
        if is_mobile:
            m1, m2 = st.columns(2)
            m1.metric(f"{label}", f"{last_price:,.2f}", f"{delta:+,.2f}")
            m2.metric("Market Status", mkt_status)
            m3, m4 = st.columns(2)
            m3.metric("Order Flow", smc["trend"])
            m4.metric("PA Signal", pa["signal"])
        else:
            m1, m2, m3, m4 = st.columns(4)
            m1.metric(f"{label} ({ticker})", f"{last_price:,.2f}", f"{delta:+,.2f}")
            m2.metric("Market Status", mkt_status)
            m3.metric("Primary Trend", f"{pa.get('primary_trend', smc['trend'])}")
            m4.metric("Price Action", f"{pa['signal']} ({pa['pattern']})")

        setup = smc["setup"]
        roadmap = smc["roadmap"]
        wa_url = build_whatsapp_share_url(label, ticker, interval, last_price, smc)

        if setup:
            col_sig_m1, col_wa_m1 = st.columns([4.2, 1.2]) if not is_mobile else (st.container(), st.container())
            with col_sig_m1:
                st.markdown(
                    f"<div class='setup-card'><b>🎯 Market Bias: {setup['direction']}</b> — <b>{setup['status']}</b> "
                    f"&nbsp;|&nbsp; Confluence: <b>{setup['score']}/5</b> &nbsp;|&nbsp; Basis: <b>{setup['basis']}</b><br>"
                    f"📌 <b>SMC + PA Confluence:</b> {', '.join(setup['reasons'])}</div>",
                    unsafe_allow_html=True,
                )
            with col_wa_m1:
                st.markdown(f'<a class="wa-share-btn" href="{wa_url}" target="_blank">📲 Share on WhatsApp</a>', unsafe_allow_html=True)
        else:
            st.info("⏳ Neutral Order Flow right now. Use the Upcoming Market Roadmap below.")
            st.markdown(f'<a class="wa-share-btn" href="{wa_url}" target="_blank">📲 Share Update on WhatsApp</a>', unsafe_allow_html=True)

        st.markdown(
            f"<div class='pa-card'><b>📊 Price Action &amp; Trend:</b> <b>{pa.get('primary_trend', '↔️ SIDEWAYS')}</b> | <b>{pa['signal']}</b> | Body Ratio: <code>{pa.get('body_ratio_pct', 0)}% ({pa.get('body_wick_ratio', 0)}x)</code> "
            f"&nbsp;|&nbsp; Candle Pattern: <b>{pa['pattern']}</b> "
            f"&nbsp;|&nbsp; Trend: <b>{pa['ema_trend']}</b> "
            f"(EMA20: <code>{pa['ema20']:,.2f}</code> | EMA50: <code>{pa['ema50']:,.2f}</code>)</div>",
            unsafe_allow_html=True,
        )

        st.markdown(
            f"<div class='roadmap-card'><b>🔮 Upcoming Market Roadmap:</b><br>"
            f"🟢 <b>Next Buy Zone:</b> {roadmap['buy_zone']} &nbsp;<i>({roadmap['dist_buy_pct']}% below live price)</i><br>"
            f"🔴 <b>Next Sell Zone:</b> {roadmap['sell_zone']} &nbsp;<i>({roadmap['dist_sell_pct']}% above live price)</i><br>"
            f"🧲 <b>Liquidity Magnets:</b> Upper BSL <code>{roadmap['bsl_target']:,.2f}</code> &nbsp;|&nbsp; Lower SSL <code>{roadmap['ssl_target']:,.2f}</code></div>",
            unsafe_allow_html=True,
        )

        ai_col1, ai_col2 = st.columns([2, 3])
        with ai_col1:
            if st.button("🤖 Analyze Market with Gemini AI", use_container_width=True, type="primary"):
                if not gemini_key and not free_key:
                    st.warning("Add `GEMINI_API_KEY` in Streamlit Secrets or the sidebar first.")
                else:
                    with st.spinner("Gemini AI is analyzing SMC + Price Action..."):
                        headlines_t = tuple(n["title"] for n in news_items)
                        roadmap_str = json.dumps({"setup": setup, "roadmap": roadmap})
                        pa_summary = f"{pa['signal']} | {pa['pattern']} | {pa['ema_trend']} | Market: {mkt_status}"
                        st.session_state.ai_trade_verdict = analyze_upcoming_market_with_gemini(
                            label, ticker, interval, round(last_price, 2), smc["trend"], smc["zone"],
                            pa_summary, smc["live_candle_desc"], roadmap_str, headlines_t, gemini_key, news_lang,
                            is_binary=False, recent_candles_str=format_recent_candles(df, 10), ai_provider=ai_provider, free_key=free_key, free_url=free_url,
                        )
        with ai_col2:
            if st.session_state.ai_trade_verdict and st.button("Clear AI Analysis"):
                st.session_state.ai_trade_verdict = ""

        if st.session_state.ai_trade_verdict:
            st.markdown(
                f"<div class='ai-verdict-card'><b>🤖 Gemini AI Upcoming Trade Suggestion</b><br>{st.session_state.ai_trade_verdict}</div>",
                unsafe_allow_html=True,
            )

        chk_cols = st.columns(2 if is_mobile else 4)
        for idx, (cname, passed) in enumerate(smc["checks"].items()):
            chk_cols[idx % (2 if is_mobile else 4)].write(f"{'✅' if passed else '⏳'} **{cname}**")

        max_lbl = "🗕 Minimize Chart" if st.session_state.chart_maximized else "⛶ Maximize Chart"
        if st.button(max_lbl, key="max_btn_m1"):
            st.session_state.chart_maximized = not st.session_state.chart_maximized
            st.rerun()
        is_max = st.session_state.chart_maximized
        ck = f"m1_{ticker}_{interval}"
        if "Both" in m1_chart_view:
            c_a, c_b = (st.container(), st.container()) if (is_mobile or is_max) else st.columns(2)
            with c_a:
                render_tradingview_chart(smc, is_mobile, show_ob, show_fvg, show_sweeps, show_structure, show_ema, binary_mode=False, chart_key=ck, is_maximized=is_max)
            with c_b:
                render_tradingview_live_widget(ticker, is_mobile, is_maximized=is_max, smc=smc, interval=interval)
        elif "TradingView" in m1_chart_view:
            render_tradingview_live_widget(ticker, is_mobile, is_maximized=is_max, smc=smc, interval=interval)
        else:
            render_tradingview_chart(smc, is_mobile, show_ob, show_fvg, show_sweeps, show_structure, show_ema, binary_mode=False, chart_key=ck, is_maximized=is_max)

    if hasattr(st, "fragment") and run_every_val is not None:
        @st.fragment(run_every=run_every_val)
        def live_stocks() -> None:
            render_stocks_terminal()

        live_stocks()
    else:
        render_stocks_terminal()

    tab_trending, tab_news = st.tabs(["🔥 Today's Trending Stocks", "🤖 Gemini AI & Daily News"])

    with tab_trending:
        st.caption("Click any trending stock to load its live Abhi TradingView chart and upcoming SMC + Price Action zones.")
        if st.button("🔥 Load Trending Stocks Now", key="load_trend_btn"):
            st.session_state["trend_df_cache"] = scan_trending_stocks()
        trend_df = st.session_state.get("trend_df_cache", pd.DataFrame())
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
            if not gemini_key and not free_key:
                st.warning("Save `GEMINI_API_KEY` in Streamlit Secrets or the sidebar first.")
            elif news_items:
                headlines_t = tuple(n["title"] for n in news_items)
                with st.spinner("Gemini AI is reading today's market news..."):
                    st.session_state.ai_news_summary = summarize_news_with_gemini(
                        headlines_t, st.session_state.active_ticker, gemini_key, news_lang, ai_provider, free_key, free_url
                    )
        if st.session_state.ai_news_summary:
            st.success(st.session_state.ai_news_summary)

        bull_c = sum(1 for n in news_items if n["sentiment"] == "Bullish")
        bear_c = sum(1 for n in news_items if n["sentiment"] == "Bearish")
        st.markdown(f"**Headline Sentiment:** 🟢 {bull_c} Bullish | 🔴 {bear_c} Bearish | ⚪ {len(news_items) - bull_c - bear_c} Neutral")
        for item in news_items:
            badge = "🟢" if item["sentiment"] == "Bullish" else ("🔴" if item["sentiment"] == "Bearish" else "⚪")
            st.markdown(f"{badge} **[{item['title']}]({item['link']})** — *{item['published']}*")


# ===========================================================================
# MODE 2: DEDICATED BINARY TRADING (1-MINUTE CANDLES & 1-MINUTE EXPIRY ONLY)
# ===========================================================================
elif app_mode == "⚡ Binary Trading (1m Expiry)":
    st.subheader("⚡ Binary Trading — 1-Minute Candle & 1-Minute Expiry")

    bc1, bc2, bc3, bc4 = st.columns([1.6, 1.8, 1.4, 1.0])
    bin_cats = list(BINARY_ASSETS_BY_CAT.keys())
    sel_bin_cat = bc1.selectbox("Binary Category", bin_cats)
    bin_dict = BINARY_ASSETS_BY_CAT[sel_bin_cat]
    sel_bin_name = bc2.selectbox("Select Binary Asset", list(bin_dict.keys()))
    chart_engine = bc3.selectbox("Chart View", ["🔀 Both (SMC + TradingView 60fps)", "⚡ Abhi SMC 60fps Chart", "📺 TradingView 60fps + SMC"], index=0, label_visibility="collapsed")
    with bc4:
        if st.button("🔄 Refresh 1m", use_container_width=True):
            st.cache_data.clear()

    st.session_state.binary_label = sel_bin_name
    st.session_state.binary_ticker = bin_dict[sel_bin_name]

    custom_bin = st.text_input("Or Type Any Custom Symbol (Yahoo)", placeholder="e.g. NZDUSD=X, SOL-USD, ^GDAXI").strip().upper()
    if custom_bin:
        st.session_state.binary_label = custom_bin
        st.session_state.binary_ticker = custom_bin

    with st.expander("🏆 Auto-Analyze All Binary Pairs & Show Best 1m Signal", expanded=False):
        if st.button("🔍 Scan Best 1m Binary Setup Now", type="primary", key="scan_m2"):
            st.session_state["m2_scan"] = scan_best_setups(bin_dict, "1m", "5d", mode="binary")
        if st.session_state.get("m2_scan"):
            best = st.session_state["m2_scan"][0]
            st.success(f"**Best 1m Binary Next Candle:** {best['Live']} **{best['Name']}** — **{best['Signal']}** | Strength: **{best['Strength %']}**")
            st.dataframe(pd.DataFrame(st.session_state["m2_scan"]), use_container_width=True)

    def render_binary_terminal() -> None:
        ticker = st.session_state.binary_ticker
        label = st.session_state.binary_label
        df = fetch_ohlcv(ticker, "1m", "5d").tail(150)
        if df.empty:
            st.warning(f"No 1-minute live data returned for `{ticker}` right now (market may be closed).")
            return

        smc = detect_smc(df, swing_lookback=swing_lookback, rr_min=rr_min, atr_mult=atr_mult)
        pa = smc["price_action"]
        bin_sig = smc["binary_signal"]
        last_price = float(df["Close"].iloc[-1])
        prev_price = float(df["Close"].iloc[-2]) if len(df) > 1 else last_price
        delta = last_price - prev_price
        sec_left = 60 - dt.datetime.now().second

        mkt_status, is_live = get_market_status(df, ticker, "1m")
        if is_mobile:
            k1, k2 = st.columns(2)
            k1.metric(f"{label} (1m)", f"{last_price:,.5f}", f"{delta:+,.5f}")
            k2.metric("Market Status", mkt_status)
            k3, k4 = st.columns(2)
            k3.metric("Next 1m Candle", f"{sec_left}s")
            k4.metric("Primary Trend", pa.get("primary_trend", smc["trend"]))
        else:
            k1, k2, k3, k4 = st.columns(4)
            k1.metric(f"{label} ({ticker} • 1m)", f"{last_price:,.5f}", f"{delta:+,.5f}")
            k2.metric("Market Status", mkt_status)
            k3.metric("Next 1m Candle In", f"{sec_left} sec")
            k4.metric("Primary Trend (1m)", f"{pa.get('primary_trend', smc['trend'])}")

        # Binary Next-Candle Move & Strength % Banner (NO Entry/SL)
        wa_bin_url = build_binary_whatsapp_url(label, ticker, last_price, bin_sig, pa)
        strength_pct = bin_sig.get("strength_pct", 50)
        strength_lbl = bin_sig.get("strength_label", "⚠️ MODERATE")
        col_sig, col_wa = st.columns([4.2, 1.2]) if not is_mobile else (st.container(), st.container())
        with col_sig:
            card_cls = "binary-call-card" if bin_sig["side"] == "CALL" else ("binary-put-card" if bin_sig["side"] == "PUT" else "setup-card")
            icon = "🟢" if bin_sig["side"] == "CALL" else ("🔴" if bin_sig["side"] == "PUT" else "⏳")
            st.markdown(
                f"<div class='{card_cls}'><b>{icon} {bin_sig['call_put']}</b> "
                f"&nbsp;|&nbsp; Next Candle Strength: <b>{strength_pct}% ({strength_lbl})</b> "
                f"&nbsp;|&nbsp; <b>{bin_sig.get('trend_note', pa.get('primary_trend', ''))}</b><br>"
                f"📌 <b>SMC + Candle Confluence:</b> {', '.join(bin_sig['reasons']) if bin_sig['reasons'] else 'Waiting for clean 1m setup'}</div>",
                unsafe_allow_html=True,
            )
            st.progress(min(100, max(0, int(strength_pct))) / 100.0, text=f"Next 1m Candle Trade Strength: {strength_pct}% — {strength_lbl}")
        with col_wa:
            st.markdown(f'<a class="wa-share-btn" href="{wa_bin_url}" target="_blank">📲 Share 1m Signal</a>', unsafe_allow_html=True)

        bp = smc["binary_psychology"]
        ex_text = "⚠️ Exhaustion Candle (Avoid!)" if bp["is_exhaustion"] else "✅ Normal Candle Size"
        st.markdown(
            f"<div class='pa-card'><b>🔬 Advanced Candle Reading:</b> <b>Body Ratio:</b> <code>{bp.get('body_pct', 0)}%</code> "
            f"(<code>{bp.get('body_wick_ratio', 0)}x</code> vs Wicks) | "
            f"Upper Wick <code>{bp.get('upper_wick_pct', 0)}%</code> | Lower Wick <code>{bp.get('lower_wick_pct', 0)}%</code> | "
            f"<b>{bp.get('candle_pressure', 'Balanced')}</b><br>"
            f"⚡ <b>Momentum:</b> {bp.get('momentum_dir', 'Flat')} &nbsp;|&nbsp; 📍 <b>S&amp;R:</b> {bp.get('snr_pos', 'Mid-Range')} &nbsp;|&nbsp; "
            f"🧭 <b>Market:</b> {bp['market_type']} &nbsp;|&nbsp; 🕯️ <b>Candle Type:</b> {bp.get('masterclass_candle', 'Normal')}<br>"
            f"🎯 <b>Sureshot:</b> {bp['sureshot']} &nbsp;|&nbsp; 🕯️ <b>Doji:</b> {bp['doji_signal']} &nbsp;|&nbsp; 🔄 <b>FFLC:</b> {bp['fflc_signal']} &nbsp;|&nbsp; 2️⃣ <b>2nd Candle:</b> {bp['second_candle']} &nbsp;|&nbsp; {ex_text}</div>",
            unsafe_allow_html=True,
        )

        # On-Demand Gemini AI for 1m Binary Setup
        ai_b1, ai_b2 = st.columns([2, 3])
        with ai_b1:
            if st.button("🤖 Analyze 1m Binary Setup with Gemini AI", use_container_width=True, type="primary"):
                if not gemini_key and not free_key:
                    st.warning("Add `GEMINI_API_KEY` in Streamlit Secrets or the sidebar first.")
                else:
                    with st.spinner("Gemini AI is analyzing 1m Binary setup..."):
                        pa_summary = f"{pa['signal']} | {pa['pattern']} | {pa['ema_trend']} | Market: {mkt_status}"
                        st.session_state.ai_binary_verdict = analyze_upcoming_market_with_gemini(
                            label, ticker, "1m", round(last_price, 5), smc["trend"], smc["zone"],
                            pa_summary, smc["live_candle_desc"], json.dumps(bin_sig), (), gemini_key, news_lang,
                            is_binary=True, recent_candles_str=format_recent_candles(df, 10), ai_provider=ai_provider, free_key=free_key, free_url=free_url,
                        )
        with ai_b2:
            if st.session_state.ai_binary_verdict and st.button("Clear 1m AI Analysis"):
                st.session_state.ai_binary_verdict = ""

        if st.session_state.ai_binary_verdict:
            st.markdown(
                f"<div class='ai-verdict-card'><b>🤖 Gemini AI 1-Minute Binary Verdict</b><br>{st.session_state.ai_binary_verdict}</div>",
                unsafe_allow_html=True,
            )

        max_lbl_b = "🗕 Minimize Chart" if st.session_state.chart_maximized else "⛶ Maximize Chart"
        if st.button(max_lbl_b, key="max_btn_m2"):
            st.session_state.chart_maximized = not st.session_state.chart_maximized
            st.rerun()
        is_max_b = st.session_state.chart_maximized
        if "Both" in chart_engine:
            if is_mobile or is_max_b:
                st.caption("⚡ Abhi SMC 60fps + Transparent Ghost Next Candle (1m)")
                render_tradingview_chart(smc, is_mobile, show_ob, show_fvg, show_sweeps, show_structure, show_ema, binary_mode=True, chart_key=f"m2_{ticker}_1m", is_maximized=is_max_b)
                render_tradingview_live_widget(ticker, is_mobile, is_maximized=is_max_b, smc=smc, interval="1m")
            else:
                col_smc_c, col_tv_c = st.columns(2)
                with col_smc_c:
                    st.caption("⚡ Abhi SMC 60fps + Red OB / Blue BOS / Yellow CHoCH + Ghost Candle")
                    render_tradingview_chart(smc, False, show_ob, show_fvg, show_sweeps, show_structure, show_ema, binary_mode=True, chart_key=f"m2_{ticker}_1m", is_maximized=is_max_b)
                with col_tv_c:
                    render_tradingview_live_widget(ticker, False, is_maximized=is_max_b, smc=smc, interval="1m")
        elif "TradingView" in chart_engine:
            render_tradingview_live_widget(ticker, is_mobile, is_maximized=is_max_b, smc=smc, interval="1m")
        else:
            render_tradingview_chart(smc, is_mobile, show_ob, show_fvg, show_sweeps, show_structure, show_ema, binary_mode=True, chart_key=f"m2_{ticker}_1m", is_maximized=is_max_b)

        render_gemini_news_assistant(ticker, label, feed_choice, news_lang, gemini_key, "ai_bin_news_summary", expanded=False)

    if hasattr(st, "fragment") and run_every_val is not None:
        @st.fragment(run_every=run_every_val)
        def live_binary() -> None:
            render_binary_terminal()

        live_binary()
    else:
        render_binary_terminal()


# ===========================================================================
# MODE 3: GLOBAL & DERIVATIVES PRO (SMC PLAYLIST + PRICE ACTION + 50+ PTS + NEWS)
# ===========================================================================
else:
    st.subheader("🌐 Global & Derivatives Pro — SMC Playlist + Price Action")

    g_c1, g_c2, g_c3, g_c4 = st.columns([2.2, 2.0, 1.0, 1.0])
    cat_names = list(GLOBAL_DERIVATIVES_CATALOG.keys())
    selected_cat = g_c1.selectbox("Market Category", cat_names, index=cat_names.index(st.session_state.global_cat))
    cat_info = GLOBAL_DERIVATIVES_CATALOG[selected_cat]
    asset_dict = cat_info["assets"]
    asset_keys = list(asset_dict.keys())
    selected_asset_name = g_c2.selectbox("Select Instrument", asset_keys)
    g_interval = g_c3.selectbox("Timeframe", ["1m", "5m", "15m", "1h", "1d"], index=1, key="g_tf")
    g_period_map = {"1m": "5d", "5m": "5d", "15m": "1mo", "1h": "3mo", "1d": "1y"}
    g_period = g_period_map[g_interval]

    st.session_state.global_cat = selected_cat
    st.session_state.global_label = selected_asset_name
    st.session_state.global_ticker = asset_dict[selected_asset_name]

    with g_c4:
        st.write("")
        if st.button("🔄 Refresh Pro", use_container_width=True):
            st.cache_data.clear()

    g_sub1, g_sub2, g_sub3, g_sub4, g_sub5 = st.columns([1.4, 1.4, 1.1, 1.0, 1.0])
    g_chart_view = g_sub1.selectbox("Chart View", ["⚡ Abhi SMC 60fps Chart", "📺 TradingView 60fps + SMC", "🔀 Both (SMC + TradingView 60fps)"], index=0, key="g_cv")
    custom_g = g_sub2.text_input("Custom Symbol", placeholder="TSLA, EURUSD=X").strip().upper()
    if custom_g:
        st.session_state.global_label = custom_g
        st.session_state.global_ticker = custom_g
    min_pts_target = g_sub3.number_input("Min Pts", min_value=0.0, value=50.0, step=10.0)
    leverage = g_sub4.number_input(f"Lev ({cat_info['max_leverage'][:9]})", min_value=1, max_value=500, value=cat_info["default_lev"], step=5)
    margin_cap = g_sub5.number_input("Margin", min_value=100, value=10000, step=1000)

    with st.expander("🏆 Auto-Analyze Category & Show Best Ready Trade", expanded=False):
        if st.button("🔍 Scan Best Setup in This Category", type="primary", key="scan_m3"):
            st.session_state["m3_scan"] = scan_best_setups(asset_dict, g_interval, g_period, mode="playlist")
        if st.session_state.get("m3_scan"):
            best = st.session_state["m3_scan"][0]
            st.success(f"**Best Ready Setup:** {best['Live']} **{best['Name']}** — **{best['Signal']}** | Price: `{best['Price']}` | Confluence: `{best['Score']}/5`")
            st.dataframe(pd.DataFrame(st.session_state["m3_scan"]), use_container_width=True)

    def render_global_terminal() -> None:
        ticker = st.session_state.global_ticker
        label = st.session_state.global_label
        df = fetch_ohlcv(ticker, g_interval, g_period)
        if g_interval == "1m":
            df = df.tail(150)
        if df.empty:
            st.warning(f"No live data returned for `{ticker}` on `{g_interval}` right now.")
            return

        smc = detect_global_smc_pa(df, swing_lookback=swing_lookback, rr_min=rr_min, min_points=min_pts_target)
        pa = smc["price_action"]
        mkt_status, is_live = get_market_status(df, ticker, g_interval)
        news_items = fetch_news(ticker, feed_choice)
        last_price = float(df["Close"].iloc[-1])
        prev_price = float(df["Close"].iloc[-2]) if len(df) > 1 else last_price
        delta = last_price - prev_price
        usdinr = get_usdinr_rate()
        buying_power = margin_cap * leverage

        show_inr = ("MCX" in selected_cat or "Crypto" in selected_cat) and not ticker.endswith(".NS")
        inr_str = f" (≈ ₹{last_price * usdinr:,.2f})" if show_inr else ""

        if is_mobile:
            k1, k2 = st.columns(2)
            k1.metric(f"{label}", f"{last_price:,.4f}{inr_str}", f"{delta:+,.4f}")
            k2.metric("Market Status", mkt_status)
            k3, k4 = st.columns(2)
            k3.metric("Valid 50% BOS", smc["trend"])
            k4.metric("Exposure", f"{buying_power:,.0f}")
        else:
            k1, k2, k3, k4 = st.columns(4)
            k1.metric(f"{label} ({ticker})", f"{last_price:,.4f}{inr_str}", f"{delta:+,.4f}")
            k2.metric("Market Status", mkt_status)
            k3.metric("Primary Trend & BOS", f"{pa.get('primary_trend', smc['trend'])} | {smc['trend']}")
            k4.metric(f"Leveraged Exposure ({leverage}x)", f"{buying_power:,.0f}")

        setup = smc["setup"]
        roadmap = smc["roadmap"]
        wa_url = build_whatsapp_share_url(label, ticker, g_interval, last_price, smc)

        if setup:
            pts_move = setup["pts_move"]
            pts_badge = f"✅ {pts_move:,.2f} pts (50+ Ready)" if pts_move >= min_pts_target else f"⏳ {pts_move:,.2f} pts (< {min_pts_target:.0f} pts min)"
            live_note = mkt_status if is_live else f"{mkt_status} — Next Open Planning Only"
            st.markdown(
                f"<div class='setup-card'><b>🎯 Market Bias: {setup['direction']}</b> — <b>{pts_badge}</b> &nbsp;|&nbsp; <b>{live_note}</b> &nbsp;|&nbsp; Confluence: <b>{setup['score']}/5</b><br>"
                f"📌 <b>SMC + PA Rules:</b> {', '.join(setup['reasons'])}</div>",
                unsafe_allow_html=True,
            )
        else:
            st.info("⏳ Market is Sideways or waiting for a Valid 50% Retracement BOS + 4-Rule Order Block (Sweep + FVG + Unmitigated).")

        st.markdown(
            f"<div class='pa-card'><b>📊 Price Action &amp; Trend:</b> <b>{pa.get('primary_trend', '↔️ SIDEWAYS')}</b> | <b>{pa['signal']}</b> | Body Ratio: <code>{pa.get('body_ratio_pct', 0)}% ({pa.get('body_wick_ratio', 0)}x)</code> "
            f"&nbsp;|&nbsp; Pattern: <b>{pa['pattern']}</b> &nbsp;|&nbsp; <b>{pa['ema_trend']}</b> "
            f"(EMA20: <code>{pa['ema20']:,.4f}</code> | EMA50: <code>{pa['ema50']:,.4f}</code>)</div>",
            unsafe_allow_html=True,
        )

        st.markdown(
            f"<div class='roadmap-card'><b>📐 Strong High / Strong Low (CHoCH Levels):</b> "
            f"Strong High <code>{roadmap['strong_high']:,.4f}</code> &nbsp;|&nbsp; "
            f"Strong Low <code>{roadmap['strong_low']:,.4f}</code><br>"
            f"🟢 <b>Next Buy OB Zone:</b> <code>{roadmap['buy_zone']}</code> &nbsp;|&nbsp; "
            f"🔴 <b>Next Short OB Zone:</b> <code>{roadmap['sell_zone']}</code></div>",
            unsafe_allow_html=True,
        )

        c_ai, c_wa = st.columns([2, 1.2])
        with c_ai:
            if st.button("🤖 Analyze SMC + Price Action with Gemini AI", key="g_ai_btn", use_container_width=True, type="primary"):
                if not gemini_key and not free_key:
                    st.warning("Add `GEMINI_API_KEY` in Streamlit Secrets or the sidebar first.")
                else:
                    with st.spinner("Gemini AI is analyzing SMC + Price Action..."):
                        pa_summary = f"{pa['signal']} | {pa['pattern']} | {pa['ema_trend']} | Status: {mkt_status}"
                        st.session_state.ai_global_verdict = analyze_upcoming_market_with_gemini(
                            label, ticker, g_interval, round(last_price, 4), smc["trend"], smc["zone"],
                            pa_summary, smc["live_candle_desc"], json.dumps({"setup": setup, "roadmap": roadmap}),
                            tuple(n["title"] for n in news_items), gemini_key, news_lang,
                            is_binary=False, recent_candles_str=format_recent_candles(df, 10), ai_provider=ai_provider, free_key=free_key, free_url=free_url,
                        )
        with c_wa:
            st.markdown(f'<a class="wa-share-btn" href="{wa_url}" target="_blank">📲 Share on WhatsApp</a>', unsafe_allow_html=True)

        if st.session_state.ai_global_verdict:
            st.markdown(
                f"<div class='ai-verdict-card'><b>🤖 Gemini AI SMC + Price Action Analysis</b><br>{st.session_state.ai_global_verdict}</div>",
                unsafe_allow_html=True,
            )

        max_lbl_g = "🗕 Minimize Chart" if st.session_state.chart_maximized else "⛶ Maximize Chart"
        if st.button(max_lbl_g, key="max_btn_m3"):
            st.session_state.chart_maximized = not st.session_state.chart_maximized
            st.rerun()
        is_max_g = st.session_state.chart_maximized
        ck3 = f"m3_{ticker}_{g_interval}"
        if "Both" in g_chart_view:
            c_a, c_b = (st.container(), st.container()) if (is_mobile or is_max_g) else st.columns(2)
            with c_a:
                render_tradingview_chart(smc, is_mobile, show_ob, show_fvg, show_sweeps, show_structure, show_ema, binary_mode=False, chart_key=ck3, is_maximized=is_max_g)
            with c_b:
                render_tradingview_live_widget(ticker, is_mobile, is_maximized=is_max_g, smc=smc, interval=g_interval)
        elif "TradingView" in g_chart_view:
            render_tradingview_live_widget(ticker, is_mobile, is_maximized=is_max_g, smc=smc, interval=g_interval)
        else:
            render_tradingview_chart(smc, is_mobile, show_ob, show_fvg, show_sweeps, show_structure, show_ema, binary_mode=False, chart_key=ck3, is_maximized=is_max_g)

        render_gemini_news_assistant(ticker, label, feed_choice, news_lang, gemini_key, "ai_glob_news_summary", expanded=True)

        st.caption("Uses live Yahoo Finance spot/COMEX/index proxies with SMC Playlist + Price Action. High leverage (50x–500x) carries high risk.")

    if hasattr(st, "fragment") and run_every_val is not None:
        @st.fragment(run_every=run_every_val)
        def live_global() -> None:
            render_global_terminal()

        live_global()
    else:
        render_global_terminal()
