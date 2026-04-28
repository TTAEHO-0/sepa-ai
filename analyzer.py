import time
import threading
import concurrent.futures
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/124.0.0.0 Safari/537.36"
)

# SPY 데이터는 모든 종목 분석에 공통 → 프로세스 내 캐시
_spy_cache: dict = {}
_spy_lock = threading.Lock()


def _make_session() -> requests.Session:
    session = requests.Session()
    retry = Retry(
        total=3,
        backoff_factor=1,          # 1s, 2s, 3s
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.mount("http://",  adapter)
    session.headers.update({"User-Agent": _UA})
    return session


def _safe(fn):
    """한 번만 시도, 실패 시 None 반환 (병렬 실행용)."""
    try:
        return fn()
    except Exception:
        return None


def _get_fast_info(ticker: str) -> dict:
    """fast_info — 가벼운 엔드포인트, rate limit 영향 적음."""
    try:
        fi = yf.Ticker(ticker).fast_info
        return {
            "last_price":         getattr(fi, "last_price",              None),
            "fifty_day_avg":      getattr(fi, "fifty_day_average",       None),
            "two_hundred_day_avg":getattr(fi, "two_hundred_day_average", None),
            "year_high":          getattr(fi, "year_high",               None),
            "year_low":           getattr(fi, "year_low",                None),
            "market_cap":         getattr(fi, "market_cap",              None),
            "three_month_avg_vol":getattr(fi, "three_month_average_volume", None),
        }
    except Exception:
        return {}


def _get_spy() -> pd.DataFrame:
    with _spy_lock:
        if "hist" not in _spy_cache:
            try:
                _spy_cache["hist"] = yf.Ticker("SPY").history(period="1y")
            except Exception:
                _spy_cache["hist"] = pd.DataFrame()
        return _spy_cache["hist"]


def _try_hist(ticker: str) -> tuple[pd.DataFrame, str]:
    """히스토리 시도 — 실패해도 예외 없이 (df, error_msg) 반환."""
    # 1차: history()
    try:
        df = yf.Ticker(ticker).history(period="1y")
        if df is not None and not df.empty:
            return df, ""
    except Exception as e:
        if "Rate" in str(e) or "429" in str(e) or "RateLimit" in type(e).__name__:
            return pd.DataFrame(), "rate_limit"

    # 2차: download() 폴백
    try:
        time.sleep(1)
        df = yf.download(ticker, period="1y", progress=False,
                         auto_adjust=True, threads=False)
        if df is not None and not df.empty:
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)
            return df, ""
    except Exception:
        pass

    return pd.DataFrame(), "empty"


def fetch_data(ticker: str) -> dict:
    stock = yf.Ticker(ticker)

    # 모든 소스 병렬 실행 (hist 실패해도 나머지는 계속)
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
        f_fast   = pool.submit(_get_fast_info, ticker)
        f_hist   = pool.submit(_try_hist, ticker)
        f_spy    = pool.submit(_get_spy)
        f_info   = pool.submit(_safe, lambda: stock.info)
        f_income = pool.submit(_safe, lambda: stock.quarterly_income_stmt)
        f_news   = pool.submit(_safe, lambda: stock.news)

        fast_info        = f_fast.result()   or {}
        hist, hist_err   = f_hist.result()
        _spy             = f_spy.result()
        _info            = f_info.result()
        _income          = f_income.result()
        _news            = f_news.result()

        spy_hist         = _spy    if _spy    is not None else pd.DataFrame()
        info             = _info   if _info   is not None else {}
        quarterly_income = _income if _income is not None else pd.DataFrame()
        news             = _news   if _news   is not None else []

    # fast_info로 info 빈 값 보완
    if not info.get("currentPrice") and fast_info.get("last_price"):
        info["currentPrice"] = fast_info["last_price"]
    if not info.get("marketCap") and fast_info.get("market_cap"):
        info["marketCap"] = fast_info["market_cap"]

    return {
        "hist": hist,
        "spy_hist": spy_hist,
        "fast_info": fast_info,
        "info": info,
        "quarterly_income": quarterly_income,
        "news": news,
        "ticker": ticker,
        "hist_error": hist_err,
    }


def _last(series: pd.Series, default=float("nan")):
    """NaN 제외 마지막 유효값, 없으면 default."""
    s = series.dropna()
    return s.iloc[-1] if not s.empty else default


def analyze_trend(hist: pd.DataFrame, spy_hist: pd.DataFrame,
                  fast_info: dict | None = None) -> dict:
    fast_info = fast_info or {}

    # hist 없으면 fast_info로 대체
    if hist.empty or len(hist) < 10:
        price = fast_info.get("last_price") or 0.0
        ma50  = fast_info.get("fifty_day_avg")  or price
        ma200 = fast_info.get("two_hundred_day_avg") or price
        if not price:
            return {
                "grade": "N", "current_price": 0.0, "ma50": 0.0, "ma200": 0.0,
                "pct_above_ma50": 0.0, "pct_above_ma200": 0.0,
                "above_ma50": False, "above_ma200": False,
                "ma50_above_ma200": False, "ma200_trending_up": False,
                "is_stage2": False, "rs_12m": 0.0,
                "stock_return_12m": 0.0, "spy_return_12m": 0.0,
            }
        pct_ma50  = (price - ma50)  / ma50  * 100 if ma50  else 0.0
        pct_ma200 = (price - ma200) / ma200 * 100 if ma200 else 0.0
        above_ma50  = price > ma50
        above_ma200 = price > ma200
        if above_ma50 and above_ma200 and pct_ma50 > 0:
            grade = "S"
        elif above_ma200:
            grade = "M"
        elif above_ma50:
            grade = "N"
        else:
            grade = "F"
        return {
            "grade": grade, "current_price": price, "ma50": ma50, "ma200": ma200,
            "pct_above_ma50": pct_ma50, "pct_above_ma200": pct_ma200,
            "above_ma50": above_ma50, "above_ma200": above_ma200,
            "ma50_above_ma200": ma50 > ma200, "ma200_trending_up": False,
            "is_stage2": False, "rs_12m": 0.0,
            "stock_return_12m": 0.0, "spy_return_12m": 0.0,
        }

    hist = hist.copy()
    hist["MA50"]  = hist["Close"].rolling(50).mean()
    hist["MA200"] = hist["Close"].rolling(200).mean()

    price  = _last(hist["Close"],  0.0)
    ma50   = _last(hist["MA50"],   price)
    ma200  = _last(hist["MA200"],  price)

    pct_ma50  = (price - ma50)  / ma50  * 100 if ma50  else 0.0
    pct_ma200 = (price - ma200) / ma200 * 100 if ma200 else 0.0

    n  = len(hist)
    ns = len(spy_hist) if not spy_hist.empty else 0
    lookback = min(n, ns, 252)
    if lookback >= 30 and not spy_hist.empty:
        try:
            stock_ret = (hist["Close"].iloc[-1] / hist["Close"].iloc[-lookback] - 1) * 100
            spy_ret   = (spy_hist["Close"].iloc[-1] / spy_hist["Close"].iloc[-lookback] - 1) * 100
            rs_12m    = stock_ret - spy_ret
        except Exception:
            stock_ret = spy_ret = rs_12m = 0.0
    else:
        stock_ret = spy_ret = rs_12m = 0.0

    # MA200 방향: 현재 vs 절반 시점
    try:
        half = max(1, n // 2)
        ma200_prev = _last(hist["MA200"].iloc[:-half], ma200)
        ma200_up = float(ma200) > float(ma200_prev)
    except Exception:
        ma200_up = False

    try:
        is_stage2 = bool(price > ma50 > ma200) and ma200_up
    except Exception:
        is_stage2 = False

    if is_stage2 and rs_12m > 20:
        grade = "VS"
    elif price > ma50 and price > ma200 and rs_12m > 0:
        grade = "S"
    elif price > ma200:
        grade = "M"
    elif price > ma50:
        grade = "N"
    else:
        grade = "F"

    return {
        "grade": grade,
        "current_price": price,
        "ma50": ma50,
        "ma200": ma200,
        "pct_above_ma50": pct_ma50,
        "pct_above_ma200": pct_ma200,
        "above_ma50": price > ma50,
        "above_ma200": price > ma200,
        "ma50_above_ma200": ma50 > ma200,
        "ma200_trending_up": ma200_up,
        "is_stage2": is_stage2,
        "rs_12m": rs_12m,
        "stock_return_12m": stock_ret,
        "spy_return_12m": spy_ret,
    }


def _yoy_growth(series: pd.Series) -> list[float]:
    s = series.sort_index(ascending=False)
    vals = s.values
    result = []
    for i in range(min(4, len(vals) - 4)):
        base = vals[i + 4]
        if base and not np.isnan(base) and base != 0:
            result.append((vals[i] - base) / abs(base) * 100)
    return result


def _qoq_growth(series: pd.Series) -> list[float]:
    s = series.sort_index(ascending=False)
    vals = s.values
    result = []
    for i in range(min(3, len(vals) - 1)):
        base = vals[i + 1]
        if base and not np.isnan(base) and base != 0:
            result.append((vals[i] - base) / abs(base) * 100)
    return result


def _quarter_label(ts) -> str:
    """Timestamp → '25Q1' 형식."""
    try:
        y, m = int(str(ts)[:4]), int(str(ts)[5:7])
        q = (m - 1) // 3 + 1
        return f"{y % 100:02d}Q{q}"
    except Exception:
        return str(ts)[:7]


def analyze_earnings(quarterly_income: pd.DataFrame) -> dict:
    results = {"grade": "N", "quarter_labels": []}
    try:
        # 분기 날짜 레이블 추출 (최신순 최대 4개)
        try:
            qlabels = [_quarter_label(c) for c in quarterly_income.columns[:4]]
            results["quarter_labels"] = qlabels
            results["latest_quarter"] = qlabels[0] if qlabels else ""
        except Exception:
            pass

        eps_row = next(
            (quarterly_income.loc[f] for f in ["Diluted EPS", "Basic EPS", "EPS"]
             if f in quarterly_income.index), None
        )
        rev_row = next(
            (quarterly_income.loc[f] for f in ["Total Revenue", "Revenue"]
             if f in quarterly_income.index), None
        )

        def process(row):
            if row is None or len(row) < 2:
                return None, None, False
            growth = _yoy_growth(row) if len(row) >= 8 else _qoq_growth(row)
            latest = growth[0] if growth else None
            accel = len(growth) >= 2 and growth[0] > growth[1]
            return growth, latest, accel

        eps_growth, eps_latest, eps_accel = process(eps_row)
        rev_growth, rev_latest, rev_accel = process(rev_row)

        results.update({
            "eps_yoy_growth": eps_growth,
            "latest_eps_growth": eps_latest,
            "eps_acceleration": eps_accel,
            "rev_yoy_growth": rev_growth,
            "latest_rev_growth": rev_latest,
            "rev_acceleration": rev_accel,
        })

        eg = eps_latest or 0
        rg = rev_latest or 0
        if eg > 50 and rg > 25 and eps_accel and rev_accel:
            grade = "VS"
        elif eg > 25 and rg > 15 and (eps_accel or rev_accel):
            grade = "S"
        elif eg > 10 and rg > 5:
            grade = "M"
        elif eg > 0:
            grade = "N"
        else:
            grade = "F"
        results["grade"] = grade
    except Exception as e:
        results["error"] = str(e)
    return results


def analyze_catalyst(info: dict, quarterly_income: pd.DataFrame, news: list) -> dict:
    results = {}

    try:
        rd_row = next(
            (quarterly_income.loc[f] for f in ["Research And Development", "Research & Development"]
             if f in quarterly_income.index), None
        )
        rev_row = next(
            (quarterly_income.loc[f] for f in ["Total Revenue", "Revenue"]
             if f in quarterly_income.index), None
        )
        if rd_row is not None and rev_row is not None:
            rd_s = rd_row.sort_index(ascending=False)
            rv_s = rev_row.sort_index(ascending=False)
            rd_ratio = abs(rd_s.values[0]) / abs(rv_s.values[0]) * 100 if rv_s.values[0] else 0
        else:
            rd_ratio = 0.0
    except Exception:
        rd_ratio = 0.0

    headlines = [
        item.get("title", "") for item in (news or [])[:5]
        if isinstance(item, dict) and item.get("title")
    ]

    pm = info.get("profitMargins") or 0
    gm = info.get("grossMargins") or 0
    roe = info.get("returnOnEquity") or 0
    inst = info.get("institutionPercentHeld") or 0
    insider = info.get("heldPercentInsiders") or 0

    score = 0
    if rd_ratio > 15:
        score += 2
    if headlines:
        score += 1
    if pm > 0.15:
        score += 2
    if gm > 0.40:
        score += 1
    if roe > 0.15:
        score += 2
    if inst > 0.60:
        score += 1

    if score >= 7:
        grade = "VS"
    elif score >= 5:
        grade = "S"
    elif score >= 3:
        grade = "M"
    elif score >= 1:
        grade = "N"
    else:
        grade = "F"

    results.update({
        "grade": grade,
        "catalyst_score": score,
        "rd_ratio": rd_ratio,
        "rd_intensive": rd_ratio > 15,
        "news_headlines": headlines,
        "has_recent_news": bool(headlines),
        "sector": info.get("sector", "N/A"),
        "industry": info.get("industry", "N/A"),
        "market_cap": info.get("marketCap", 0),
        "profit_margins": pm,
        "gross_margins": gm,
        "return_on_equity": roe,
        "forward_pe": info.get("forwardPE") or 0,
        "peg_ratio": info.get("pegRatio") or 0,
        "institutional_hold": inst,
        "insider_hold": insider,
    })
    return results


def analyze_timing(hist: pd.DataFrame) -> dict:
    if hist.empty or len(hist) < 20:
        return {
            "grade": "F", "range_period1": 0.0, "range_period2": 0.0, "range_period3": 0.0,
            "avg_vol_60": 0, "avg_vol_20": 0, "volume_ratio": 1.0,
            "volume_declining": False, "atr_14": 0.0, "atr_pct": 0.0,
            "high_52w": 0.0, "pct_from_52w_high": 0.0,
            "near_52w_high": False, "price_contracting": False,
            "price_partially_contracting": False, "vcp_tight": False,
        }

    recent60 = hist.tail(60)
    recent20 = hist.tail(20)

    def price_range(df):
        lo = df["Low"].min()
        return (df["High"].max() - lo) / lo * 100 if lo and lo > 0 else 0.0

    p1 = price_range(recent60.head(20))
    p2 = price_range(recent60.iloc[20:40])
    p3 = price_range(recent60.tail(20))

    vol60 = recent60["Volume"].mean()
    vol20 = recent20["Volume"].mean()
    vol_ratio = vol20 / vol60 if vol60 > 0 else 1.0

    atr14 = (hist["High"] - hist["Low"]).tail(14).mean()
    price_now = _last(hist["Close"], 0.0)
    high52 = hist["High"].tail(252).max()
    pct_52 = (price_now - high52) / high52 * 100 if high52 and high52 > 0 else 0.0

    near_52 = pct_52 > -10
    vol_down = vol_ratio < 0.85
    contracting = p1 > p2 > p3
    partial_contract = p1 > p3
    tight = p3 < 10

    if contracting and vol_down and tight and near_52:
        grade = "VS"
    elif partial_contract and (vol_down or tight):
        grade = "S"
    elif partial_contract or tight:
        grade = "M"
    elif near_52:
        grade = "N"
    else:
        grade = "F"

    return {
        "grade": grade,
        "range_period1": p1,
        "range_period2": p2,
        "range_period3": p3,
        "avg_vol_60": vol60,
        "avg_vol_20": vol20,
        "volume_ratio": vol_ratio,
        "volume_declining": vol_down,
        "atr_14": atr14,
        "atr_pct": atr14 / price_now * 100,
        "high_52w": high52,
        "pct_from_52w_high": pct_52,
        "near_52w_high": near_52,
        "price_contracting": contracting,
        "price_partially_contracting": partial_contract,
        "vcp_tight": tight,
    }


def calculate_final_grade(s: str, e: str, p: str, a: str) -> dict:
    gmap = {"VS": 5, "S": 4, "M": 3, "N": 2, "F": 1}
    ws = (
        gmap.get(s, 0) * 0.30
        + gmap.get(e, 0) * 0.30
        + gmap.get(p, 0) * 0.20
        + gmap.get(a, 0) * 0.20
    )
    if ws >= 4.5:
        grade, verdict = "S", "초수익 후보 (슈퍼 퍼포머)"
    elif ws >= 4.0:
        grade, verdict = "A++", "최우수 투자 후보"
    elif ws >= 3.5:
        grade, verdict = "A+", "우수 투자 후보"
    elif ws >= 3.0:
        grade, verdict = "A", "유망 투자 후보"
    elif ws >= 2.5:
        grade, verdict = "B", "관망 필요"
    else:
        grade, verdict = "불합격", "SEPA 기준 미달"
    return {"grade": grade, "verdict": verdict, "weighted_score": ws}


def analyze(ticker: str) -> dict:
    data = fetch_data(ticker)
    trend    = analyze_trend(data["hist"], data["spy_hist"], data.get("fast_info"))
    earnings = analyze_earnings(data["quarterly_income"])
    catalyst = analyze_catalyst(data["info"], data["quarterly_income"], data["news"])
    timing   = analyze_timing(data["hist"])
    final    = calculate_final_grade(
        trend["grade"], earnings["grade"], catalyst["grade"], timing["grade"]
    )
    return {
        "ticker":    ticker,
        "info":      data["info"],
        "fast_info": data.get("fast_info", {}),
        "hist_error": data.get("hist_error", ""),
        "trend":     trend,
        "earnings":  earnings,
        "catalyst":  catalyst,
        "timing":    timing,
        "final":     final,
        "news":      data["news"],
    }
