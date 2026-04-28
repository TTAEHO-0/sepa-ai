import streamlit as st
import json
import os
import pandas as pd
from datetime import datetime

# ── Page config ────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="SEPA Master AI Engine",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Custom CSS ─────────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* Base */
[data-testid="stAppViewContainer"] { background: #0d1117; }
[data-testid="stHeader"] { background: #0d1117; }
.block-container { padding-top: 1.5rem; padding-bottom: 2rem; }

/* Stock info card */
.info-card {
    background: #161b22;
    border: 1px solid #30363d;
    border-radius: 10px;
    padding: 18px 20px;
    margin-bottom: 14px;
}
.info-card .company-name { font-size: 18px; font-weight: 700; color: #e6edf3; }
.info-card .price { font-size: 32px; font-weight: 800; color: #58a6ff; }
.info-card .change-pos { color: #3fb950; font-size: 15px; }
.info-card .change-neg { color: #f85149; font-size: 15px; }
.info-card .meta { color: #8b949e; font-size: 12px; margin-top: 4px; }

/* Grade badge */
.grade-pill {
    display: inline-block;
    padding: 3px 14px;
    border-radius: 20px;
    font-weight: 800;
    font-size: 13px;
}
.g-VS { background:#033a16; color:#4ae168; border:1px solid #2ea043; }
.g-S  { background:#0a2d0a; color:#7ee787; border:1px solid #3fb950; }
.g-M  { background:#2d2200; color:#e3a820; border:1px solid #9e6a03; }
.g-N  { background:#1e2530; color:#b0bec8; border:1px solid #4a5568; }
.g-F  { background:#3d0000; color:#ff6b6b; border:1px solid #da3633; }

/* Final grade banner */
.final-banner {
    border-radius: 10px;
    padding: 14px 20px;
    margin: 10px 0;
    border: 2px solid;
    text-align: center;
}
.final-S    { border-color:#bc8cff; background:#1a0a2e; color:#bc8cff; }
.final-App  { border-color:#39d353; background:#0a1a0a; color:#39d353; }
.final-Ap   { border-color:#3fb950; background:#051a05; color:#3fb950; }
.final-A    { border-color:#56d364; background:#0a1a0a; color:#56d364; }
.final-B    { border-color:#d29922; background:#1a1500; color:#d29922; }
.final-fail { border-color:#f85149; background:#200a0a; color:#f85149; }

/* Accordion (past analyses) */
.acc-header {
    background: #161b22;
    border: 1px solid #30363d;
    border-radius: 8px;
    padding: 12px 16px;
    margin-bottom: 6px;
    cursor: pointer;
}

/* SEPA 4-pillar row */
.pillar-row {
    display: flex;
    gap: 8px;
    margin: 8px 0;
}
.pillar {
    flex: 1;
    background: #1c2128;
    border-radius: 8px;
    padding: 10px 8px;
    text-align: center;
    border: 1px solid #30363d;
}
.pillar-label { font-size: 11px; color: #8b949e; margin-bottom: 4px; }

/* Metric strip */
.metric-row {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 8px;
    margin: 8px 0;
}
.metric-box {
    background: #1c2128;
    border: 1px solid #30363d;
    border-radius: 8px;
    padding: 10px 12px;
    text-align: center;
}
.metric-box .mval { font-size: 18px; font-weight: 700; color: #e6edf3; }
.metric-box .mlabel { font-size: 11px; color: #8b949e; }

/* Trade table */
.trade-buy  { color: #3fb950; font-weight: 700; }
.trade-sell { color: #f85149; font-weight: 700; }
.pnl-pos { color: #3fb950; }
.pnl-neg { color: #f85149; }

/* Tab styling */
.stTabs [data-baseweb="tab-list"] {
    gap: 6px;
    background: #161b22;
    padding: 6px 8px;
    border-radius: 10px;
    border: 1px solid #30363d;
    width: fit-content;
}
.stTabs [data-baseweb="tab"] {
    padding: 10px 28px !important;
    border-radius: 7px;
    color: #8b949e;
    font-weight: 600;
    font-size: 15px !important;
    white-space: nowrap;
    min-width: 130px;
    text-align: center;
    height: auto !important;
    line-height: 1.4 !important;
}
.stTabs [aria-selected="true"] {
    background: #21262d !important;
    color: #58a6ff !important;
}

/* Section title */
.sec-title {
    font-size: 13px;
    font-weight: 700;
    letter-spacing: 2px;
    text-transform: uppercase;
    color: #58a6ff;
    margin: 16px 0 10px;
    padding-bottom: 6px;
    border-bottom: 1px solid #21262d;
}
</style>
""", unsafe_allow_html=True)

# ── Data helpers ───────────────────────────────────────────────────────────────
DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
ANALYSES_FILE = os.path.join(DATA_DIR, "analyses.json")
TRADES_FILE   = os.path.join(DATA_DIR, "trades.json")


def _load(path, default):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return default


def _save(path, data):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, default=str)


def load_analyses():  return _load(ANALYSES_FILE, [])
def load_trades():    return _load(TRADES_FILE,   [])


def save_analysis(rec):
    data = load_analyses()
    data.append(rec)
    _save(ANALYSES_FILE, data)


def save_trade(rec):
    data = load_trades()
    data.append(rec)
    _save(TRADES_FILE, data)


def delete_trade(idx):
    data = load_trades()
    data.pop(idx)
    _save(TRADES_FILE, data)


# ── Serialise analysis for storage ────────────────────────────────────────────
def serialise(analysis: dict) -> dict:
    t = analysis["trend"]
    e = analysis["earnings"]
    p = analysis["catalyst"]
    a = analysis["timing"]
    f = analysis["final"]
    info = analysis["info"]
    fi = analysis.get("fast_info", {})
    return {
        "ticker":   analysis["ticker"],
        "date":     datetime.now().strftime("%Y-%m-%d %H:%M"),
        "name":     info.get("longName", analysis["ticker"]),
        "sector":   info.get("sector", "N/A"),
        "industry": info.get("industry", "N/A"),
        "market_cap": info.get("marketCap") or fi.get("market_cap") or 0,
        "price":    t["current_price"],
        "change_pct": info.get("regularMarketChangePercent", 0) or 0,
        "week52_high": info.get("fiftyTwoWeekHigh") or fi.get("year_high") or 0,
        "week52_low":  info.get("fiftyTwoWeekLow")  or fi.get("year_low")  or 0,
        "pe_trailing": info.get("trailingPE", 0) or 0,
        "pe_forward":  info.get("forwardPE",  0) or 0,
        "volume":   info.get("regularMarketVolume") or fi.get("three_month_avg_vol") or 0,
        "avg_volume": info.get("averageVolume") or fi.get("three_month_avg_vol") or 0,
        "beta":     info.get("beta", 0) or 0,
        "dividend_yield": (info.get("dividendYield") or 0) * 100,
        "hist_error": analysis.get("hist_error", ""),
        "trend": {
            "grade": t["grade"],
            "ma50": t["ma50"], "ma200": t["ma200"],
            "pct_above_ma50": t["pct_above_ma50"],
            "pct_above_ma200": t["pct_above_ma200"],
            "rs_12m": t["rs_12m"],
            "is_stage2": t["is_stage2"],
            "stock_return_12m": t["stock_return_12m"],
            "spy_return_12m": t["spy_return_12m"],
        },
        "earnings": {
            "grade": e["grade"],
            "latest_eps_growth": e.get("latest_eps_growth"),
            "latest_rev_growth": e.get("latest_rev_growth"),
            "eps_acceleration": e.get("eps_acceleration", False),
            "rev_acceleration": e.get("rev_acceleration", False),
            "quarter_labels": e.get("quarter_labels", []),
            "latest_quarter": e.get("latest_quarter", ""),
        },
        "catalyst": {
            "grade": p["grade"],
            "rd_ratio": p.get("rd_ratio", 0),
            "profit_margins": (p.get("profit_margins") or 0) * 100,
            "gross_margins":  (p.get("gross_margins")  or 0) * 100,
            "return_on_equity": (p.get("return_on_equity") or 0) * 100,
            "institutional_hold": (p.get("institutional_hold") or 0) * 100,
            "insider_hold": (p.get("insider_hold") or 0) * 100,
            "forward_pe": p.get("forward_pe", 0),
            "news_headlines": p.get("news_headlines", []),
        },
        "timing": {
            "grade": a["grade"],
            "range_period1": a["range_period1"],
            "range_period2": a["range_period2"],
            "range_period3": a["range_period3"],
            "volume_ratio": a["volume_ratio"],
            "pct_from_52w_high": a["pct_from_52w_high"],
            "near_52w_high": a["near_52w_high"],
            "volume_declining": a["volume_declining"],
            "price_contracting": a["price_contracting"],
            "price_partially_contracting": a["price_partially_contracting"],
            "atr_pct": a["atr_pct"],
        },
        "final": {
            "grade": f["grade"],
            "verdict": f["verdict"],
            "weighted_score": f["weighted_score"],
        },
    }


# ── Cached analysis runner ─────────────────────────────────────────────────────
@st.cache_data(ttl=180, show_spinner=False)
def _run_analysis(ticker: str) -> dict:
    from analyzer import analyze
    return analyze(ticker)


# ── UI helpers ─────────────────────────────────────────────────────────────────
def _badge(g: str) -> str:
    return f'<span class="grade-pill g-{g}">{g}</span>'


def _mc(cap) -> str:
    if not cap: return "N/A"
    if cap >= 1e12: return f"${cap/1e12:.2f}T"
    if cap >= 1e9:  return f"${cap/1e9:.2f}B"
    return f"${cap/1e6:.0f}M"


def _yn(v):  return "✅" if v else "❌"
def _pct(v): return f"{v:+.1f}%" if v is not None else "N/A"


FINAL_CSS = {
    "S": "final-S", "A++": "final-App", "A+": "final-Ap",
    "A": "final-A", "B": "final-B", "불합격": "final-fail",
}

GRADE_COLORS = {
    "S": "#bc8cff", "A++": "#39d353", "A+": "#3fb950",
    "A": "#56d364", "B": "#d29922", "불합격": "#f85149",
}


def render_stock_info(rec: dict):
    """Left panel: stock info card."""
    chg = rec.get("change_pct", 0) or 0
    chg_cls = "change-pos" if chg >= 0 else "change-neg"
    chg_arrow = "▲" if chg >= 0 else "▼"

    st.markdown(f"""
    <div class="info-card">
      <div class="company-name">{rec['name']}</div>
      <div style="color:#8b949e;font-size:12px">{rec['ticker']} · {rec.get('sector','N/A')} · {rec.get('industry','N/A')}</div>
      <div style="margin-top:10px">
        <span class="price">${rec['price']:.2f}</span>
        &nbsp;<span class="{chg_cls}">{chg_arrow} {abs(chg):.2f}%</span>
      </div>
      <div class="meta" style="margin-top:8px">
        시총 {_mc(rec.get('market_cap'))} &nbsp;|&nbsp;
        PER {rec.get('pe_trailing',0) or 0:.1f} &nbsp;|&nbsp;
        선행PER {rec.get('pe_forward',0) or 0:.1f} &nbsp;|&nbsp;
        베타 {rec.get('beta',0) or 0:.2f}
      </div>
      <div class="meta">
        52주 고점 ${rec.get('week52_high',0):.2f} &nbsp;|&nbsp;
        52주 저점 ${rec.get('week52_low',0):.2f} &nbsp;|&nbsp;
        배당 {rec.get('dividend_yield',0):.2f}%
      </div>
    </div>
    """, unsafe_allow_html=True)


def render_sepa_summary(rec: dict):
    """SEPA 4-pillar + final grade."""
    t = rec["trend"]; e = rec["earnings"]
    p = rec["catalyst"]; a = rec["timing"]; f = rec["final"]

    css = FINAL_CSS.get(f["grade"], "final-fail")
    color = GRADE_COLORS.get(f["grade"], "#8b949e")

    st.markdown(f"""
    <div class="final-banner {css}">
      <div style="font-size:28px;font-weight:900">{f['grade']}</div>
      <div style="font-size:14px">{f['verdict']}</div>
      <div style="font-size:12px;opacity:0.7">가중점수 {f['weighted_score']:.2f} / 5.00</div>
    </div>
    <div class="pillar-row">
      <div class="pillar">
        <div class="pillar-label">S 추세</div>
        {_badge(t['grade'])}
      </div>
      <div class="pillar">
        <div class="pillar-label">E 실적</div>
        {_badge(e['grade'])}
      </div>
      <div class="pillar">
        <div class="pillar-label">P 촉매</div>
        {_badge(p['grade'])}
      </div>
      <div class="pillar">
        <div class="pillar-label">A 타이밍</div>
        {_badge(a['grade'])}
      </div>
    </div>
    """, unsafe_allow_html=True)


def render_full_analysis(rec: dict):
    """Detailed SEPA table + report in expanders."""
    t = rec["trend"]; e = rec["earnings"]
    p = rec["catalyst"]; a = rec["timing"]

    # ── S: Trend ──────────────────────────────────────────────────────────────
    with st.expander("📈  S — 추세 (Trend)", expanded=True):
        c1, c2, c3 = st.columns(3)
        c1.metric("현재가 vs MA50",   f"${t['ma50']:.2f}",  f"{t['pct_above_ma50']:+.1f}%")
        c2.metric("현재가 vs MA200",  f"${t['ma200']:.2f}", f"{t['pct_above_ma200']:+.1f}%")
        c3.metric("RS 지수 (12M)",    f"{t['rs_12m']:+.1f}%")
        st.markdown(f"""
        | 항목 | 값 |
        |------|-----|
        | Stage 2 여부 | {'Yes ✅' if t['is_stage2'] else 'No ❌'} |
        | MA200 상승 추세 | {'Yes ✅' if t.get('ma200_trending_up', t['is_stage2']) else 'No ❌'} |
        | 12M 수익률 (종목) | {t['stock_return_12m']:+.1f}% |
        | 12M 수익률 (S&P500) | {t['spy_return_12m']:+.1f}% |
        """)

    # ── E: Earnings ───────────────────────────────────────────────────────────
    with st.expander("💰  E — 실적 (Earnings)"):
        qlabels = e.get("quarter_labels", [])
        latest_q = e.get("latest_quarter", "")
        if qlabels:
            ql_str = " → ".join(qlabels)
            st.markdown(
                f'<div style="color:#8b949e;font-size:12px;margin-bottom:8px">'
                f'분기 데이터: <span style="color:#c9d1d9">{ql_str}</span>'
                f' &nbsp;|&nbsp; 최신 분기: <span style="color:#58a6ff;font-weight:700">{latest_q}</span>'
                f' 기준 성장률</div>',
                unsafe_allow_html=True,
            )
        c1, c2 = st.columns(2)
        eps = e.get("latest_eps_growth")
        rev = e.get("latest_rev_growth")
        c1.metric("EPS 성장률", f"{eps:.1f}%" if eps else "N/A",
                  "가속화 ✅" if e.get("eps_acceleration") else "미확인 ❌")
        c2.metric("매출 성장률", f"{rev:.1f}%" if rev else "N/A",
                  "가속화 ✅" if e.get("rev_acceleration") else "미확인 ❌")

    # ── P: Catalyst ───────────────────────────────────────────────────────────
    with st.expander("🔬  P — 촉매 (Catalyst)"):
        c1, c2, c3 = st.columns(3)
        c1.metric("순이익률",     f"{p['profit_margins']:.1f}%")
        c2.metric("매출총이익률", f"{p['gross_margins']:.1f}%")
        c3.metric("ROE",          f"{p['return_on_equity']:.1f}%")
        c1, c2, c3 = st.columns(3)
        c1.metric("R&D 비율",   f"{p['rd_ratio']:.1f}%")
        c2.metric("기관 보유",  f"{p['institutional_hold']:.1f}%")
        c3.metric("내부자 보유", f"{p['insider_hold']:.1f}%")
        if p.get("news_headlines"):
            st.markdown("**최근 뉴스**")
            for h in p["news_headlines"][:4]:
                st.markdown(f"- {h}")

    # ── A: Timing / VCP ───────────────────────────────────────────────────────
    with st.expander("⏱️  A — 타이밍 / VCP"):
        c1, c2, c3 = st.columns(3)
        c1.metric("가격 변동폭 (20일)",  f"{a['range_period3']:.1f}%")
        c2.metric("거래량 비율",         f"{a['volume_ratio']:.2f}x",
                  "감소 ✅" if a["volume_declining"] else "미감소 ❌")
        c3.metric("52주 고점 대비",      f"{a['pct_from_52w_high']:+.1f}%")
        st.markdown(f"""
        | 항목 | 값 |
        |------|-----|
        | VCP 3구간 변동폭 | {a['range_period1']:.1f}% → {a['range_period2']:.1f}% → {a['range_period3']:.1f}% |
        | 가격 수축 패턴 | {'전체 ✅' if a['price_contracting'] else '부분 ⚠️' if a['price_partially_contracting'] else '미확인 ❌'} |
        | 52주 고점 근접 | {'Yes ✅' if a['near_52w_high'] else 'No ❌'} |
        | ATR | {a['atr_pct']:.2f}% |
        """)


def render_accordion_history(analyses: list, filter_ticker: str | None = None):
    """Date-grouped accordion of past analyses."""
    if filter_ticker:
        analyses = [r for r in analyses if r["ticker"] == filter_ticker.upper()]

    if not analyses:
        st.info("저장된 분석 기록이 없습니다.")
        return

    # Group by date (YYYY-MM-DD)
    from collections import defaultdict
    by_date = defaultdict(list)
    for rec in reversed(analyses):
        date_key = rec["date"][:10]
        by_date[date_key].append(rec)

    for date_key in sorted(by_date.keys(), reverse=True):
        recs = by_date[date_key]
        tickers_str = "  ".join(r["ticker"] for r in recs)
        with st.expander(f"📅  {date_key}  —  {tickers_str}  ({len(recs)}건)", expanded=False):
            for rec in recs:
                color = GRADE_COLORS.get(rec["final"]["grade"], "#8b949e")
                toggle_key = f"detail_{rec['ticker']}_{rec['date']}"
                if toggle_key not in st.session_state:
                    st.session_state[toggle_key] = False

                # ── 요약 카드 + 상세 토글 버튼 ─────────────────────────────
                card_col, btn_col = st.columns([8, 2])
                with card_col:
                    st.markdown(f"""
                    <div style="background:#1c2128;border:1px solid #30363d;border-radius:8px;
                                padding:12px 16px;margin-bottom:4px;border-left:3px solid {color}">
                      <span style="font-weight:700;color:#e6edf3;font-size:15px">{rec['ticker']}</span>
                      &nbsp;<span style="color:#8b949e;font-size:13px">{rec['name']}</span>
                      &nbsp;&nbsp;
                      <span style="color:{color};font-weight:800;font-size:16px">{rec['final']['grade']}</span>
                      &nbsp;<span style="color:#8b949e;font-size:12px">{rec['final']['verdict']}</span>
                      &nbsp;|&nbsp;
                      <span style="color:#58a6ff;font-size:13px">${rec['price']:.2f}</span>
                      <div style="margin-top:8px">
                        S {_badge(rec['trend']['grade'])} &nbsp;
                        E {_badge(rec['earnings']['grade'])} &nbsp;
                        P {_badge(rec['catalyst']['grade'])} &nbsp;
                        A {_badge(rec['timing']['grade'])}
                        &nbsp;&nbsp;
                        <span style="color:#8b949e;font-size:12px">
                          점수 {rec['final']['weighted_score']:.2f}/5.00 &nbsp;|&nbsp;
                          분석시각 {rec['date'][11:]}
                        </span>
                      </div>
                    </div>
                    """, unsafe_allow_html=True)

                with btn_col:
                    label = "접기 ▲" if st.session_state[toggle_key] else "상세 ▼"
                    if st.button(label, key=f"btn_{toggle_key}", use_container_width=True):
                        st.session_state[toggle_key] = not st.session_state[toggle_key]
                        st.rerun()

                # ── 상세 분석 (토글 열림 시) ────────────────────────────────
                if st.session_state[toggle_key]:
                    with st.container():
                        st.markdown(
                            '<div style="background:#0d1117;border:1px solid #30363d;'
                            'border-radius:8px;padding:16px;margin-bottom:8px">',
                            unsafe_allow_html=True,
                        )
                        render_full_analysis(rec)
                        st.markdown("</div>", unsafe_allow_html=True)


# ── TAB 1: 전체 분석 ───────────────────────────────────────────────────────────
def tab_analysis():
    st.markdown("### SEPA Master AI Engine")

    # ── Input row ─────────────────────────────────────────────────────────────
    col_input, col_btn, col_filter = st.columns([3, 1, 2])
    with col_input:
        ticker_input = st.text_input(
            "종목 티커", placeholder="AAPL / NVDA / TSLA ...",
            label_visibility="collapsed"
        )
    with col_btn:
        run_btn = st.button("분석하기", type="primary", use_container_width=True)
    with col_filter:
        filter_input = st.text_input(
            "기록 필터", placeholder="티커로 기록 필터링 (선택)",
            label_visibility="collapsed"
        )

    # ── Run analysis ──────────────────────────────────────────────────────────
    if run_btn and ticker_input.strip():
        ticker = ticker_input.strip().upper()
        with st.spinner(f"[{ticker}] SEPA 분석 중... (10~30초 소요)"):
            try:
                analysis = _run_analysis(ticker)
                rec = serialise(analysis)
                save_analysis(rec)
                st.session_state["current_rec"] = rec
                st.session_state["analyses"] = load_analyses()
                hist_err = analysis.get("hist_error", "")
                if hist_err == "rate_limit":
                    st.warning(
                        "⚠️ **Yahoo Finance 속도 제한** — 히스토리 없이 부분 분석입니다. "
                        "S(추세)·A(타이밍) 점수는 fast_info 기반이며 정확도가 낮을 수 있습니다. "
                        "15~30분 후 다시 시도하면 완전한 분석이 가능합니다."
                    )
                elif hist_err == "empty":
                    st.warning(
                        "⚠️ **주가 데이터 조회 실패** — 부분 분석입니다. "
                        "티커를 다시 확인하거나 잠시 후 다시 시도해주세요."
                    )
                else:
                    st.success(f"✅ {ticker} 분석 완료!")
            except Exception as ex:
                err = str(ex)
                if "Too Many Requests" in err or "Rate" in err or "429" in err:
                    st.error(
                        "⏳ **Yahoo Finance 일시 제한** — 잠시 후 다시 시도하세요.\n\n"
                        "같은 티커를 반복 조회하거나 짧은 시간에 여러 종목을 분석하면 "
                        "30~60초 정도 차단됩니다. 잠깐 기다렸다가 다시 누르시면 됩니다."
                    )
                else:
                    st.error(f"오류: {err}")
                return

    # ── Main two-column layout ─────────────────────────────────────────────────
    left, right = st.columns([4, 6], gap="large")

    with left:
        rec = st.session_state.get("current_rec")
        if rec:
            if rec.get("hist_error"):
                st.markdown(
                    '<div style="background:#2d2200;border:1px solid #9e6a03;border-radius:8px;'
                    'padding:8px 14px;margin-bottom:8px;color:#d29922;font-size:13px">'
                    '⚠️ 부분 분석 (히스토리 없음) — 점수 참고용</div>',
                    unsafe_allow_html=True,
                )
            render_stock_info(rec)
            render_sepa_summary(rec)
        else:
            st.markdown("""
            <div style="background:#161b22;border:1px solid #30363d;border-radius:10px;
                        padding:40px;text-align:center;color:#8b949e">
              <div style="font-size:40px;margin-bottom:12px">📊</div>
              <div style="font-size:16px;font-weight:600;color:#e6edf3">분석을 시작하세요</div>
              <div style="font-size:13px;margin-top:6px">
                위에 티커 입력 후 분석하기 클릭
              </div>
            </div>
            """, unsafe_allow_html=True)

    with right:
        st.markdown('<div class="sec-title">분석 기록 (일자별)</div>', unsafe_allow_html=True)
        analyses = st.session_state.get("analyses", load_analyses())
        st.session_state["analyses"] = analyses
        render_accordion_history(analyses, filter_input.strip() or None)

    # ── Detailed report below ─────────────────────────────────────────────────
    rec = st.session_state.get("current_rec")
    if rec:
        st.divider()
        st.markdown(f'<div class="sec-title">상세 분석 — {rec["ticker"]}</div>',
                    unsafe_allow_html=True)
        render_full_analysis(rec)


# ── TAB 2: 매매일지 ────────────────────────────────────────────────────────────
def tab_journal():
    st.markdown("### 매매일지")

    # ── Add trade form ────────────────────────────────────────────────────────
    with st.expander("➕  새 매매 기록 추가", expanded=True):
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            j_ticker  = st.text_input("종목", placeholder="AAPL", key="j_ticker")
            j_type    = st.selectbox("매수/매도", ["매수", "매도"], key="j_type")
        with c2:
            j_date    = st.date_input("날짜", value=datetime.today(), key="j_date")
            j_price   = st.number_input("가격 ($)", min_value=0.0, step=0.01, key="j_price")
        with c3:
            j_qty     = st.number_input("수량 (주)", min_value=0, step=1, key="j_qty")
            j_fee     = st.number_input("수수료 ($)", min_value=0.0, step=0.01, key="j_fee")
        with c4:
            j_reason  = st.text_area("매매 이유", placeholder="SEPA 등급, VCP 돌파 등...",
                                     height=68, key="j_reason")
            j_memo    = st.text_input("메모", placeholder="손절가 / 목표가 등", key="j_memo")

        if st.button("기록 저장", type="primary"):
            if not j_ticker.strip():
                st.warning("종목 티커를 입력하세요.")
            elif j_price <= 0 or j_qty <= 0:
                st.warning("가격과 수량을 입력하세요.")
            else:
                record = {
                    "id": datetime.now().strftime("%Y%m%d%H%M%S"),
                    "ticker":  j_ticker.strip().upper(),
                    "type":    j_type,
                    "date":    str(j_date),
                    "price":   j_price,
                    "qty":     j_qty,
                    "fee":     j_fee,
                    "amount":  round(j_price * j_qty, 2),
                    "reason":  j_reason,
                    "memo":    j_memo,
                }
                save_trade(record)
                st.session_state["trades"] = load_trades()
                st.success(f"{j_type} 기록 저장 완료: {j_ticker.upper()} {j_qty}주 @ ${j_price:.2f}")

    # ── Trade list ────────────────────────────────────────────────────────────
    trades = st.session_state.get("trades", load_trades())
    st.session_state["trades"] = trades

    if not trades:
        st.info("매매 기록이 없습니다.")
        return

    st.markdown(f'<div class="sec-title">매매 기록 ({len(trades)}건)</div>',
                unsafe_allow_html=True)

    # ── P&L calculation ───────────────────────────────────────────────────────
    # Build P&L per ticker using FIFO
    from collections import defaultdict
    buy_stacks = defaultdict(list)  # ticker -> [(qty, price)]
    pnl_total = 0.0
    realized = {}

    rows = []
    for tr in trades:
        tk = tr["ticker"]
        t_type = tr["type"]
        price  = tr["price"]
        qty    = tr["qty"]
        fee    = tr.get("fee", 0)
        amount = price * qty

        if t_type == "매수":
            buy_stacks[tk].append({"qty": qty, "price": price})
            pnl_cell = ""
        else:  # 매도 - FIFO P&L
            remaining = qty
            cost = 0.0
            while remaining > 0 and buy_stacks[tk]:
                lot = buy_stacks[tk][0]
                take = min(lot["qty"], remaining)
                cost += take * lot["price"]
                lot["qty"] -= take
                remaining  -= take
                if lot["qty"] == 0:
                    buy_stacks[tk].pop(0)
            pnl = amount - cost - fee
            pnl_total += pnl
            pnl_cell = f"+${pnl:.2f}" if pnl >= 0 else f"-${abs(pnl):.2f}"

        rows.append({
            "날짜":   tr["date"],
            "종목":   tk,
            "구분":   t_type,
            "가격":   f"${price:.2f}",
            "수량":   qty,
            "금액":   f"${amount:,.2f}",
            "수수료": f"${fee:.2f}",
            "실현손익": pnl_cell,
            "이유":   tr.get("reason", ""),
            "메모":   tr.get("memo", ""),
        })

    df = pd.DataFrame(rows)

    # Colour rows
    def style_row(row):
        color = "#0a2d0a" if row["구분"] == "매수" else "#2d0a0a"
        return [f"background-color: {color}"] * len(row)

    st.dataframe(
        df.style.apply(style_row, axis=1),
        use_container_width=True,
        hide_index=True,
    )

    # ── P&L summary ───────────────────────────────────────────────────────────
    pnl_color = "#3fb950" if pnl_total >= 0 else "#f85149"
    buy_total  = sum(t["price"] * t["qty"] for t in trades if t["type"] == "매수")
    sell_total = sum(t["price"] * t["qty"] for t in trades if t["type"] == "매도")

    st.markdown(f"""
    <div style="display:flex;gap:12px;margin-top:12px">
      <div class="metric-box" style="flex:1">
        <div class="mval">${buy_total:,.0f}</div>
        <div class="mlabel">총 매수금액</div>
      </div>
      <div class="metric-box" style="flex:1">
        <div class="mval">${sell_total:,.0f}</div>
        <div class="mlabel">총 매도금액</div>
      </div>
      <div class="metric-box" style="flex:1;border-color:{pnl_color}">
        <div class="mval" style="color:{pnl_color}">${pnl_total:+,.2f}</div>
        <div class="mlabel">실현 손익 합계</div>
      </div>
      <div class="metric-box" style="flex:1">
        <div class="mval">{len(trades)}</div>
        <div class="mlabel">총 매매 횟수</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Delete entry ──────────────────────────────────────────────────────────
    st.divider()
    with st.expander("🗑️  기록 삭제"):
        del_idx = st.number_input("삭제할 행 번호 (0부터)", min_value=0,
                                   max_value=max(0, len(trades)-1), step=1)
        if st.button("삭제 확인", type="secondary"):
            delete_trade(int(del_idx))
            st.session_state["trades"] = load_trades()
            st.rerun()


# ── App entry ──────────────────────────────────────────────────────────────────
def main():
    tab1, tab2 = st.tabs(["📊  전체 분석", "📒  매매일지"])
    with tab1:
        tab_analysis()
    with tab2:
        tab_journal()


if __name__ == "__main__":
    main()
