import io
import datetime
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.markdown import Markdown
from rich.text import Text
from rich import box
from rich.rule import Rule

console = Console()

_GRADE_STYLE = {
    "VS": "bold bright_green",
    "S": "green",
    "M": "yellow",
    "N": "dim yellow",
    "F": "bold red",
}

_FINAL_STYLE = {
    "S": "bold bright_magenta",
    "A++": "bold bright_cyan",
    "A+": "bold bright_green",
    "A": "bright_green",
    "B": "yellow",
    "불합격": "bold red",
}


def _g(grade: str) -> Text:
    return Text(grade, style=_GRADE_STYLE.get(grade, "white"))


def _pct(v, suffix="%") -> str:
    if v is None or (isinstance(v, float) and v != v):
        return "N/A"
    return f"{v:+.1f}{suffix}"


def _num(v, fmt=".2f") -> str:
    if v is None or (isinstance(v, float) and v != v):
        return "N/A"
    return f"{v:{fmt}}"


def _mc(cap) -> str:
    if not cap:
        return "N/A"
    if cap >= 1e12:
        return f"${cap/1e12:.2f}T"
    if cap >= 1e9:
        return f"${cap/1e9:.2f}B"
    return f"${cap/1e6:.2f}M"


# ─────────────────────────────────────────────────────────────────────────────
def print_header(ticker: str, info: dict):
    name = info.get("longName", ticker)
    sector = info.get("sector", "N/A")
    industry = info.get("industry", "N/A")
    mc = _mc(info.get("marketCap"))
    price = info.get("currentPrice") or info.get("regularMarketPrice") or 0

    body = (
        f"[bold bright_cyan]SEPA Master AI Engine[/bold bright_cyan]\n"
        f"[bold white]{name}[/bold white]  [cyan]({ticker.upper()})[/cyan]\n"
        f"[dim]섹터:[/dim] [white]{sector}[/white]  "
        f"[dim]산업:[/dim] [white]{industry}[/white]  "
        f"[dim]시총:[/dim] [white]{mc}[/white]  "
        f"[dim]현재가:[/dim] [white]${price:.2f}[/white]"
    )
    console.print(Panel(body, border_style="bright_cyan", expand=True))
    console.print()


# ─────────────────────────────────────────────────────────────────────────────
def print_checklist(analysis: dict):
    t = analysis["trend"]
    e = analysis["earnings"]
    p = analysis["catalyst"]
    a = analysis["timing"]

    tbl = Table(
        title="[bold]>> SEPA 체크리스트[/bold]",
        box=box.DOUBLE_EDGE,
        border_style="cyan",
        show_lines=True,
        expand=True,
    )
    tbl.add_column("항목", style="bold", width=22)
    tbl.add_column("지표", width=26)
    tbl.add_column("수치", justify="right", width=22)
    tbl.add_column("등급", justify="center", width=8)
    tbl.add_column("코멘트", width=48)

    # ── S rows ──────────────────────────────────────────────────────────────
    tbl.add_row(
        "[bold bright_blue]S - 추세 (Trend)[/bold bright_blue]",
        "현재가 vs MA50",
        f"${t['current_price']:.2f} / ${t['ma50']:.2f}",
        _g(t["grade"]),
        f"MA50 대비 {_pct(t['pct_above_ma50'])}  |  {'상위' if t['above_ma50'] else '하위'}",
    )
    tbl.add_row(
        "",
        "현재가 vs MA200",
        f"${t['current_price']:.2f} / ${t['ma200']:.2f}",
        Text(""),
        f"MA200 대비 {_pct(t['pct_above_ma200'])}  |  {'상위' if t['above_ma200'] else '하위'}",
    )
    tbl.add_row(
        "",
        "RS 지수 (12M vs S&P 500)",
        _pct(t["rs_12m"]),
        Text(""),
        f"종목 {_pct(t['stock_return_12m'])}  /  S&P500 {_pct(t['spy_return_12m'])}",
    )
    tbl.add_row(
        "",
        "Stage 2 여부",
        "Yes" if t["is_stage2"] else "No",
        Text(""),
        "가격 > MA50 > MA200 + MA200 상승 추세" if t["is_stage2"] else "Stage 2 조건 미충족",
    )

    # ── E rows ──────────────────────────────────────────────────────────────
    eps_g = e.get("latest_eps_growth")
    rev_g = e.get("latest_rev_growth")
    tbl.add_row(
        "[bold bright_yellow]E - 실적 (Earnings)[/bold bright_yellow]",
        "EPS 성장률 (최근)",
        f"{eps_g:.1f}%" if eps_g is not None else "N/A",
        _g(e["grade"]),
        f"EPS 가속화: {'Yes' if e.get('eps_acceleration') else 'No'}",
    )
    tbl.add_row(
        "",
        "매출 성장률 (최근)",
        f"{rev_g:.1f}%" if rev_g is not None else "N/A",
        Text(""),
        f"매출 가속화: {'Yes' if e.get('rev_acceleration') else 'No'}",
    )

    # ── P rows ──────────────────────────────────────────────────────────────
    pm = (p.get("profit_margins") or 0) * 100
    gm = (p.get("gross_margins") or 0) * 100
    roe = (p.get("return_on_equity") or 0) * 100
    rd = p.get("rd_ratio", 0)
    tbl.add_row(
        "[bold bright_green]P - 촉매 (Catalyst)[/bold bright_green]",
        "R&D 비율 (매출 대비)",
        f"{rd:.1f}%",
        _g(p["grade"]),
        f"R&D 집중도: {'높음 (혁신 기업)' if p.get('rd_intensive') else '보통'}",
    )
    tbl.add_row(
        "",
        "순이익률 / 매출총이익률",
        f"{pm:.1f}% / {gm:.1f}%",
        Text(""),
        f"ROE: {roe:.1f}%  |  기관 보유: {(p.get('institutional_hold') or 0)*100:.1f}%",
    )

    # ── A rows ──────────────────────────────────────────────────────────────
    r1, r2, r3 = a["range_period1"], a["range_period2"], a["range_period3"]
    tbl.add_row(
        "[bold bright_magenta]A - 타이밍 (Timing)[/bold bright_magenta]",
        "VCP 가격 변동폭",
        f"{r1:.1f}% ->{r2:.1f}% ->{r3:.1f}%",
        _g(a["grade"]),
        f"축소: {'Yes' if a['price_contracting'] else '부분' if a['price_partially_contracting'] else 'No'}",
    )
    tbl.add_row(
        "",
        "거래량 비율 (20일/60일)",
        f"{a['volume_ratio']:.2f}x",
        Text(""),
        f"거래량 감소: {'Yes' if a['volume_declining'] else 'No'}",
    )
    tbl.add_row(
        "",
        "52주 고점 대비",
        _pct(a["pct_from_52w_high"]),
        Text(""),
        f"고점 근접: {'Yes' if a['near_52w_high'] else 'No'}  |  ATR: {a['atr_pct']:.2f}%",
    )

    console.print(tbl)
    console.print()


# ─────────────────────────────────────────────────────────────────────────────
def print_final_grade(final: dict):
    grade = final["grade"]
    style = _FINAL_STYLE.get(grade, "white")
    body = (
        f"[{style}]최종 등급: {grade}[/{style}]\n"
        f"[white]{final['verdict']}[/white]\n"
        f"[dim]가중 점수: {final['weighted_score']:.2f} / 5.00[/dim]"
    )
    console.print(
        Panel(body, title="[bold]>> 최종 투자 등급[/bold]", border_style="bright_yellow", expand=False)
    )
    console.print()


# ─────────────────────────────────────────────────────────────────────────────
def print_report(analysis: dict):
    tk = analysis["ticker"]
    info = analysis["info"]
    t = analysis["trend"]
    e = analysis["earnings"]
    p = analysis["catalyst"]
    a = analysis["timing"]
    final = analysis["final"]
    news = analysis.get("news", [])

    name = info.get("longName", tk)
    sector = info.get("sector", "N/A")
    industry = info.get("industry", "N/A")
    price = t["current_price"]
    pm = (p.get("profit_margins") or 0) * 100
    gm = (p.get("gross_margins") or 0) * 100
    roe = (p.get("return_on_equity") or 0) * 100
    rd = p.get("rd_ratio", 0)
    eps_g = e.get("latest_eps_growth")
    rev_g = e.get("latest_rev_growth")

    lines = [
        f"## {name} ({tk.upper()}) -SEPA 심층 분석 리포트",
        f"*분석일: 2026년 4월 28일  |  SEPA Master AI Engine*",
        "",
        "### 개요 및 투자 의견",
        (
            f"{name}은(는) {sector} 섹터의 {industry} 산업에 속하는 기업으로, "
            f"현재 주가 ${price:.2f}를 기준으로 마크 미너비니의 SEPA(Specific Entry Point Analysis) "
            f"방법론에 따라 분석한 결과 **{final['grade']}** 등급을 획득했습니다. "
            f"가중 점수는 5.00 만점에 **{final['weighted_score']:.2f}점**으로, "
            f"본 시스템은 해당 종목을 '{final['verdict']}'으로 평가합니다. "
            f"SEPA 프레임워크는 추세(Trend), 실적(Earnings), 촉매(Catalyst), 타이밍(Timing)의 네 축이 "
            f"동시에 정렬될 때 비로소 '초수익' 기회가 형성된다는 미너비니의 핵심 철학을 반영합니다."
        ),
        "",
        "---",
        "",
        "### S (Trend) -기술적 추세 분석",
        (
            f"기술적 구조 측면에서 {name}은(는) "
            f"{'현재 Stage 2 상승 추세에 완전히 진입하여' if t['is_stage2'] else 'Stage 2 조건을 일부 미충족하고 있으나'}, "
            f"50일 이동평균(MA50) 대비 **{t['pct_above_ma50']:+.1f}%**, "
            f"200일 이동평균(MA200) 대비 **{t['pct_above_ma200']:+.1f}%** 위치에 있습니다. "
            f"S&P 500 대비 12개월 상대강도(RS)는 **{t['rs_12m']:+.1f}%포인트**로, "
        ),
        (
            "시장 대비 탁월한 모멘텀을 보유하고 있어 슈퍼 퍼포머 기준을 충족합니다. "
            "미너비니 연구에 따르면 슈퍼 퍼포머는 본격 상승 전 RS 지수가 이미 상위 10%에 진입해 있는 경우가 대부분입니다. "
            if t["rs_12m"] > 20 else
            "시장 평균 수준이거나 소폭 상회하고 있습니다. RS 지수의 추가 개선 여부가 핵심 관찰 포인트입니다. "
            if t["rs_12m"] > 0 else
            "시장 대비 부진한 수익률을 나타내고 있어 기술적 추세 측면에서 주의가 필요합니다. "
            "RS 지수가 플러스 전환 및 지속적 개선을 보이기 전까지 적극적 진입은 자제하는 것이 원칙에 부합합니다. "
        ),
        (
            f"MA200의 기울기는 {'우상향으로 장기 매수세 유입을 반영합니다' if t['ma200_trending_up'] else '아직 하향 또는 횡보 중으로 추세 전환 확인이 필요합니다'}. "
            f"미너비니는 MA200이 최소 1-2개월간 우상향을 유지하는 주식만을 Stage 2로 분류하며, "
            f"이를 '스테이지 분석'의 핵심 필터로 활용합니다."
        ),
        "",
        "---",
        "",
        "### E (Earnings) -실적 성장 분석",
        (
            "실적 분석에서 미너비니가 가장 강조하는 요소는 성장률의 절대값이 아닌 '가속화(acceleration)'입니다. "
            "1분기보다 2분기, 2분기보다 3분기 EPS 성장률이 높아질 때 기관 투자자들의 관심이 집중되고, "
            "이것이 주가 급등의 연료가 됩니다."
        ),
        (
            f"최근 분기 EPS 성장률은 **{eps_g:.1f}%**로, "
            f"성장 가속화 여부는 {'확인됩니다' if e.get('eps_acceleration') else '아직 미확인'}. "
            if eps_g is not None else
            "EPS 데이터를 충분히 확보하지 못했습니다. 직접 SEC 공시 또는 Bloomberg를 통한 검증을 권고합니다. "
        ),
        (
            f"매출 성장률은 **{rev_g:.1f}%**로, "
            f"매출 가속화는 {'뚜렷합니다' if e.get('rev_acceleration') else '다소 미흡합니다'}. "
            if rev_g is not None else ""
        ),
        (
            "SEPA 이상적 기준: EPS 성장 3분기 연속 가속화, 최소 25% 이상 성장, 매출 성장 15% 이상. "
            "어닝 서프라이즈 발생 시 기관 매수 유입이 급격히 증가하므로, 다음 어닝 발표일을 반드시 캘린더에 기록해 두십시오."
        ),
        "",
        "---",
        "",
        "### P (Catalyst) -촉매 및 혁신성 분석",
        (
            f"수익성 지표: 순이익률 **{pm:.1f}%**, 매출총이익률 **{gm:.1f}%**, ROE **{roe:.1f}%**. "
        ),
        (
            f"R&D 비율은 매출 대비 **{rd:.1f}%**로, "
            f"{'높은 연구개발 투자를 통해 미래 성장 동력을 구축 중임을 시사합니다. ' if rd > 15 else '업계 평균 수준의 R&D 투자를 유지하고 있습니다. '}"
            "진정한 혁신 기업의 특징은 R&D 절대 지출보다 비즈니스 모델의 지속적 진화와 신제품·서비스의 시장 확장성에 있습니다."
        ),
        (
            f"기관 투자자 보유 비율 **{(p.get('institutional_hold') or 0)*100:.1f}%**는 "
            f"{'전문 투자자들의 강한 확신을 반영합니다.' if (p.get('institutional_hold') or 0) > 0.6 else '아직 기관의 본격 진입 전 단계로, 수급 개선 여지가 있습니다.'}"
        ),
    ]

    if news:
        lines += ["", "**최근 뉴스 헤드라인:**"]
        for item in news[:4]:
            if isinstance(item, dict) and item.get("title"):
                lines.append(f"- {item['title']}")

    lines += [
        "",
        "---",
        "",
        "### A (Timing) -VCP 타이밍 분석",
        (
            f"변동성 축소 패턴(VCP) 분석에서 최근 60일을 3구간으로 분할한 가격 변동폭은 "
            f"**{a['range_period1']:.1f}% ->{a['range_period2']:.1f}% ->{a['range_period3']:.1f}%**입니다. "
            f"가격 축소 패턴은 {'3구간 모두 수축 확인' if a['price_contracting'] else '부분적 수축 확인' if a['price_partially_contracting'] else '미확인'}."
        ),
        (
            f"거래량 비율(최근 20일 / 60일 평균)은 **{a['volume_ratio']:.2f}x**로 "
            f"{'건강한 거래량 감소 -VCP의 핵심 조건 충족.' if a['volume_declining'] else '아직 충분한 거래량 감소 미확인.'}  "
            f"52주 고점 대비 **{a['pct_from_52w_high']:+.1f}%** 위치에 있으며, "
            f"{'고점 근접 구간으로 돌파 준비 완료 단계에 가깝습니다.' if a['near_52w_high'] else '52주 고점에서 상당히 이격되어 있어 추가 시간이 필요합니다.'}"
        ),
        (
            "미너비니의 VCP는 통상 3-4회의 수축 사이클을 거친 후 마지막 저거래량 구간에서 돌파가 발생할 때 매수 시점이 됩니다. "
            "피벗 포인트(Pivot Point)를 정확히 설정하고, 당일 종가가 피벗을 상향 돌파 + 거래량 급증이 동반될 때 진입하는 것이 원칙입니다."
        ),
        "",
        "---",
        "",
        "### 주요 리스크 요인",
        (
            f"1. **기술적 리스크**: {'MA200 하향 이탈 시 추세 전환 -즉각 손절 고려.' if t['pct_above_ma200'] < 5 else 'MA50 이탈 시 조정 심화 가능성.'}\n"
            f"2. **실적 리스크**: 다음 분기 실적 발표에서 성장 둔화 또는 가이던스 하향 시 급락 위험.\n"
            f"3. **시장 리스크**: 섹터 로테이션 및 금리·환율 변동에 따른 변동성 확대.\n"
            f"4. **밸류에이션 리스크**: {'고PER 구간으로 성장 기대치가 이미 반영됐을 가능성. 미스 시 하락폭 확대.' if (p.get('forward_pe') or 0) > 30 else '밸류에이션이 상대적으로 부담스럽지 않아 안전 마진이 존재.'}  \n"
            f"5. **손절 기준**: 진입가 대비 -7~8% 철저 준수. 미너비니의 핵심 원칙 -'Cut your losses short.'"
        ),
    ]

    report_text = "\n".join(line for line in lines if line is not None)
    console.print(
        Panel(Markdown(report_text), title="[bold]>> 심층 분석 리포트[/bold]", border_style="green", expand=True)
    )
    console.print()


# ─────────────────────────────────────────────────────────────────────────────
def print_insights(analysis: dict):
    tk = analysis["ticker"]
    info = analysis["info"]
    t = analysis["trend"]
    e = analysis["earnings"]
    p = analysis["catalyst"]
    a = analysis["timing"]

    name = info.get("longName", tk)
    rs = t["rs_12m"]
    eps_g = e.get("latest_eps_growth") or 0
    rev_g = e.get("latest_rev_growth") or 0
    pm = (p.get("profit_margins") or 0) * 100
    gm = (p.get("gross_margins") or 0) * 100
    roe = (p.get("return_on_equity") or 0) * 100
    rd = p.get("rd_ratio", 0)
    vol_r = a["volume_ratio"]
    pct_52 = a["pct_from_52w_high"]
    inst = (p.get("institutional_hold") or 0) * 100
    insider = (p.get("insider_hold") or 0) * 100
    fpe = p.get("forward_pe") or 0

    insights = [
        (
            "RS 모멘텀의 선행 지표 효과",
            f"RS {rs:+.1f}%는 단순 수익률 비교를 넘어, 대형 기관의 축적이 이미 진행 중임을 암시합니다. "
            "역사적으로 최대 상승주의 90% 이상이 돌파 직전 RS 지수 80 이상(S&P 500 상위 20%)을 기록했습니다. "
            "이 수치의 방향성 변화가 매수 타이밍의 최초 신호입니다.",
        ),
        (
            "VCP 거래량 건조화의 심리적 의미",
            f"거래량 비율 {vol_r:.2f}x는 매도 세력이 소진되고 있음을 나타냅니다. "
            "시장이 무관심해질 때 오히려 '스마트 머니'가 저가 매집을 완료하는 구간이며, "
            "이후 작은 호재에도 폭발적 반응이 나타날 수 있습니다.",
        ),
        (
            "EPS 가속화와 기관 매수 사이클",
            f"EPS {eps_g:.1f}% 성장은 애널리스트 컨센서스 상향을 유발하고, "
            "이는 기관의 목표 보유 비중 재설정 ->매수 압력으로 이어집니다. "
            "3분기 연속 가속화가 확인되는 순간 기관의 '강제 매수' 사이클이 시작됩니다.",
        ),
        (
            f"매출총이익률 {gm:.1f}%가 말해주는 가격 결정력",
            f"{'50% 이상의 매출총이익률은 진정한 경제적 해자의 증거입니다. ' if gm > 50 else ''}"
            "가격 인상에도 고객이 이탈하지 않는 브랜드 파워 또는 스위칭 비용이 존재하며, "
            "인플레이션 환경에서 마진이 오히려 확대되는 '역인플레이션 수혜주' 가능성을 내포합니다.",
        ),
        (
            f"ROE {roe:.1f}%와 내재 성장률의 함수 관계",
            f"배당을 지급하지 않는다면 내재 성장률 ~ ROE × 유보율입니다. "
            f"ROE {roe:.1f}%는 외부 자본 조달 없이도 상당한 유기적 성장이 가능함을 시사하며, "
            "이는 주식 희석 없는 EPS 성장 지속성의 근거가 됩니다.",
        ),
        (
            "R&D 투자의 비가시적 자산 가치",
            f"R&D 비율 {rd:.1f}%는 회계상 비용으로 처리되지만 경제적으로는 자산입니다. "
            "현재 이익을 억제하는 R&D 지출이 미래 특허·기술 장벽을 쌓고 있다면, "
            "DCF 모델에서 가장 과소평가되는 항목이 바로 이 부분입니다.",
        ),
        (
            "52주 고점 돌파의 심리적 저항과 모멘텀",
            f"현재 52주 고점 대비 {pct_52:+.1f}% 위치에서, "
            "신고점 돌파는 단순 가격 수준을 넘어 손절 매물 소화 완료를 의미합니다. "
            "오버헤드 서플라이(과거 매수자들의 손익분기 매물)가 사라진 신고점 구간에서 "
            "매물 부재로 인해 상승 속도가 급격히 빨라지는 경향이 있습니다.",
        ),
        (
            "포워드 PE와 성장 프리미엄의 재해석",
            f"포워드 PE {fpe:.1f}배는 "
            f"{'시장이 높은 성장을 이미 반영한 구간이지만, 성장이 지속될 경우 PE 확장이 아닌 E 성장으로 정당화됩니다. ' if fpe > 30 else '합리적 밸류에이션 수준으로 성장 대비 저평가 여지가 존재합니다. '}"
            "PEG 비율(PE ÷ 성장률)이 1.0 이하면 성장 대비 저평가, 2.0 이상이면 고평가로 해석할 수 있습니다.",
        ),
        (
            "기관 수급의 이중성 -수요와 정보의 동시 신호",
            f"기관 보유 {inst:.1f}%는 단순 수요 이상의 정보를 담고 있습니다. "
            "대형 기관이 포지션을 구축한다는 것은 수개월의 기업 실사(Due Diligence)를 완료했음을 의미하며, "
            "개인 투자자에게 검증 비용 없이 전문가 판단을 활용할 수 있는 역할을 합니다.",
        ),
        (
            "내부자 지분과 경영진의 스킨 인 더 게임",
            f"내부자 보유 {insider:.1f}%는 경영진이 주주와 동일한 위험을 공유하고 있음을 나타냅니다. "
            f"{'높은 내부자 지분은 경영진이 단기 수익보다 장기 기업 가치 창출에 집중할 강력한 인센티브를 부여합니다. ' if insider > 10 else '낮은 내부자 보유는 스톡옵션 행사 계획 및 최근 내부자 매매 동향과 함께 분석이 필요합니다. '}"
            "내부자 매수는 '기업의 미래를 가장 잘 아는 사람의 돈'이라는 점에서 가장 신뢰도 높은 촉매 신호 중 하나입니다.",
        ),
    ]

    text = "\n\n".join(
        f"**{i + 1}. {title}**\n{body}" for i, (title, body) in enumerate(insights)
    )
    console.print(
        Panel(
            Markdown(text),
            title="[bold]>> 시장이 간과하는 숨겨진 인사이트 10가지[/bold]",
            border_style="magenta",
            expand=True,
        )
    )
    console.print()


# ─────────────────────────────────────────────────────────────────────────────
def print_conclusion(analysis: dict):
    tk = analysis["ticker"]
    info = analysis["info"]
    t = analysis["trend"]
    e = analysis["earnings"]
    p = analysis["catalyst"]
    a = analysis["timing"]
    final = analysis["final"]

    name = info.get("longName", tk)
    stars = {"S": "[S]", "A++": "[A++]", "A+": "[A+]", "A": "[A]", "B": "[B]", "불합격": "[FAIL]"}.get(
        final["grade"], "★★★"
    )

    strengths = []
    weaknesses = []
    for label, grade in [("강력한 추세", t["grade"]), ("실적 가속화", e["grade"]),
                         ("우수한 펀더멘털", p["grade"]), ("VCP 패턴 성숙", a["grade"])]:
        (strengths if grade in ("VS", "S") else weaknesses).append(label)

    s_str = " /".join(strengths) if strengths else "현재 두드러진 강점 없음"
    w_str = " /".join(weaknesses) if weaknesses else "특이 약점 없음"

    md = (
        f"## {name} ({tk.upper()})  {stars}\n\n"
        f"SEPA Master AI Engine은 **{final['grade']}** 등급을 부여합니다 -*{final['verdict']}*  \n"
        f"가중 점수: **{final['weighted_score']:.2f} / 5.00**\n\n"
        f"**핵심 강점:** {s_str}  \n"
        f"**개선 필요:** {w_str}\n\n"
        f"미너비니의 SEPA 원칙은 4개 요소의 **동시 정렬**을 요구합니다. "
        f"{'현재 조건이 우호적이며, VCP 피벗 포인트 돌파 + 거래량 급증 시 진입을 검토하십시오.' if final['grade'] in ('S', 'A++', 'A+') else '조건이 일부 미충족 상태이므로 관망하며 개선 신호를 기다리십시오.'}  \n\n"
        "**리스크 관리 원칙:** 진입가 대비 -7~8% 손절 철저 준수 /포지션 규모 총자산 10-25% 이내 /"
        "어닝 발표일 전 포지션 축소 검토."
    )
    console.print(
        Panel(Markdown(md), title="[bold]>> 결론[/bold]", border_style="bright_yellow", expand=True)
    )


# ─────────────────────────────────────────────────────────────────────────────
def _render_all(con: Console, analysis: dict):
    con.print()
    con.rule("[bold bright_cyan]SEPA Master AI Engine[/bold bright_cyan]", style="bright_cyan")
    con.print()
    # temporarily swap global console
    global console
    _orig = console
    console = con
    print_header(analysis["ticker"], analysis["info"])
    print_checklist(analysis)
    print_final_grade(analysis["final"])
    print_report(analysis)
    print_insights(analysis)
    print_conclusion(analysis)
    con.print()
    con.rule("[dim]분석 완료[/dim]", style="dim")
    con.print()
    console = _orig


def print_full_report(analysis: dict):
    _render_all(console, analysis)


# ─────────────────────────────────────────────────────────────────────────────
_HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>SEPA Report - {ticker}</title>
<style>
  :root {{
    --bg: #0d1117;
    --surface: #161b22;
    --border: #30363d;
    --text: #e6edf3;
    --accent: #58a6ff;
    --green: #3fb950;
    --yellow: #d29922;
    --red: #f85149;
    --magenta: #bc8cff;
    --cyan: #39d353;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    background: var(--bg);
    color: var(--text);
    font-family: 'Segoe UI', 'Apple SD Gothic Neo', sans-serif;
    font-size: 15px;
    line-height: 1.6;
    padding: 24px;
  }}
  .wrapper {{ max-width: 1100px; margin: 0 auto; }}

  /* Header */
  .header {{
    background: linear-gradient(135deg, #1a2332 0%, #0d1b2a 100%);
    border: 1px solid var(--accent);
    border-radius: 12px;
    padding: 28px 32px;
    margin-bottom: 24px;
  }}
  .header h1 {{ color: var(--accent); font-size: 13px; letter-spacing: 3px; text-transform: uppercase; margin-bottom: 8px; }}
  .header h2 {{ font-size: 26px; font-weight: 700; margin-bottom: 4px; }}
  .header .meta {{ color: #8b949e; font-size: 13px; }}
  .header .meta span {{ margin-right: 20px; }}

  /* Final grade banner */
  .grade-banner {{
    border-radius: 10px;
    padding: 20px 28px;
    margin-bottom: 24px;
    display: flex;
    align-items: center;
    gap: 24px;
    border: 1px solid var(--border);
  }}
  .grade-s    {{ background: linear-gradient(90deg,#1a0a2e,#0d1117); border-color: var(--magenta); }}
  .grade-app  {{ background: linear-gradient(90deg,#0a1a2e,#0d1117); border-color: var(--cyan); }}
  .grade-ap   {{ background: linear-gradient(90deg,#0a2010,#0d1117); border-color: var(--green); }}
  .grade-a    {{ background: linear-gradient(90deg,#0a1a10,#0d1117); border-color: #2ea043; }}
  .grade-b    {{ background: linear-gradient(90deg,#1a1500,#0d1117); border-color: var(--yellow); }}
  .grade-fail {{ background: linear-gradient(90deg,#200a0a,#0d1117); border-color: var(--red); }}
  .grade-badge {{
    font-size: 42px;
    font-weight: 900;
    min-width: 80px;
    text-align: center;
  }}
  .grade-info .verdict {{ font-size: 18px; font-weight: 600; }}
  .grade-info .score {{ color: #8b949e; font-size: 13px; margin-top: 4px; }}

  /* Section cards */
  .card {{
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 24px;
    margin-bottom: 20px;
  }}
  .card h3 {{
    font-size: 14px;
    letter-spacing: 2px;
    text-transform: uppercase;
    color: var(--accent);
    margin-bottom: 16px;
    padding-bottom: 10px;
    border-bottom: 1px solid var(--border);
  }}

  /* Checklist table */
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th {{
    background: #1c2128;
    color: #8b949e;
    text-align: left;
    padding: 10px 12px;
    font-weight: 600;
    font-size: 11px;
    letter-spacing: 1px;
    text-transform: uppercase;
  }}
  td {{ padding: 10px 12px; border-bottom: 1px solid #21262d; vertical-align: top; }}
  tr:last-child td {{ border-bottom: none; }}
  tr:hover td {{ background: #1c2128; }}
  .section-label {{
    font-weight: 700;
    font-size: 13px;
    white-space: nowrap;
  }}
  .s-label {{ color: #79c0ff; }}
  .e-label {{ color: #e3b341; }}
  .p-label {{ color: #56d364; }}
  .a-label {{ color: #bc8cff; }}

  /* Grade badges */
  .badge {{
    display: inline-block;
    padding: 2px 10px;
    border-radius: 20px;
    font-weight: 700;
    font-size: 12px;
    text-align: center;
    min-width: 36px;
  }}
  .badge-VS {{ background: #033a16; color: #3fb950; border: 1px solid #2ea043; }}
  .badge-S  {{ background: #0a2d0a; color: #56d364; border: 1px solid #3fb950; }}
  .badge-M  {{ background: #2d2200; color: #d29922; border: 1px solid #9e6a03; }}
  .badge-N  {{ background: #1a1a1a; color: #8b949e; border: 1px solid #30363d; }}
  .badge-F  {{ background: #3d0000; color: #f85149; border: 1px solid #da3633; }}

  /* Report prose */
  .prose {{ font-size: 14px; line-height: 1.8; color: #c9d1d9; }}
  .prose h3 {{ color: var(--accent); margin: 20px 0 8px; font-size: 15px; }}
  .prose h4 {{ color: #e6edf3; margin: 16px 0 6px; font-size: 14px; }}
  .prose p {{ margin-bottom: 12px; }}
  .prose strong {{ color: #e6edf3; }}
  .prose hr {{ border: none; border-top: 1px solid var(--border); margin: 20px 0; }}
  .prose ul {{ padding-left: 20px; margin-bottom: 12px; }}
  .prose li {{ margin-bottom: 6px; }}

  /* Insights */
  .insight-item {{
    padding: 14px 16px;
    border-left: 3px solid var(--magenta);
    background: #1a1225;
    border-radius: 0 6px 6px 0;
    margin-bottom: 12px;
  }}
  .insight-item .insight-title {{ font-weight: 700; color: var(--magenta); margin-bottom: 6px; font-size: 14px; }}
  .insight-item .insight-body {{ font-size: 13px; color: #c9d1d9; line-height: 1.7; }}

  /* Footer */
  .footer {{
    text-align: center;
    color: #484f58;
    font-size: 12px;
    margin-top: 32px;
    padding-top: 16px;
    border-top: 1px solid var(--border);
  }}

  /* Responsive */
  @media (max-width: 768px) {{
    body {{ padding: 12px; font-size: 14px; }}
    .header {{ padding: 16px; }}
    table {{ font-size: 12px; }}
    th, td {{ padding: 8px; }}
    .grade-badge {{ font-size: 32px; }}
  }}
</style>
</head>
<body>
<div class="wrapper">
{body}
<div class="footer">
  SEPA Master AI Engine &nbsp;|&nbsp; 분석일: {date} &nbsp;|&nbsp;
  본 리포트는 투자 참고용이며 투자 손실에 대한 책임은 투자자 본인에게 있습니다.
</div>
</div>
</body>
</html>"""


def _grade_color_class(grade: str) -> str:
    return {"S": "s", "A++": "app", "A+": "ap", "A": "a", "B": "b"}.get(grade, "fail")


def _badge(grade: str) -> str:
    cls = {"VS": "VS", "S": "S", "M": "M", "N": "N", "F": "F"}.get(grade, "N")
    return f'<span class="badge badge-{cls}">{grade}</span>'


def _build_html_body(analysis: dict) -> str:
    tk = analysis["ticker"]
    info = analysis["info"]
    t = analysis["trend"]
    e = analysis["earnings"]
    p = analysis["catalyst"]
    a = analysis["timing"]
    final = analysis["final"]
    news = analysis.get("news", [])

    name = info.get("longName", tk)
    sector = info.get("sector", "N/A")
    industry = info.get("industry", "N/A")
    mc = _mc(info.get("marketCap"))
    price = t["current_price"]
    pm = (p.get("profit_margins") or 0) * 100
    gm = (p.get("gross_margins") or 0) * 100
    roe = (p.get("return_on_equity") or 0) * 100
    rd = p.get("rd_ratio", 0)
    eps_g = e.get("latest_eps_growth")
    rev_g = e.get("latest_rev_growth")
    rs = t["rs_12m"]
    r1, r2, r3 = a["range_period1"], a["range_period2"], a["range_period3"]

    gc = _grade_color_class(final["grade"])
    grade_colors = {"S": "#bc8cff", "A++": "#39d353", "A+": "#3fb950", "A": "#56d364", "B": "#d29922", "불합격": "#f85149"}
    gc_color = grade_colors.get(final["grade"], "#8b949e")

    html = []

    # ── Header ────────────────────────────────────────────────────────────────
    html.append(f"""
<div class="header">
  <h1>SEPA Master AI Engine</h1>
  <h2>{name} <span style="color:#8b949e;font-size:20px">({tk.upper()})</span></h2>
  <div class="meta">
    <span>섹터: <strong style="color:#e6edf3">{sector}</strong></span>
    <span>산업: <strong style="color:#e6edf3">{industry}</strong></span>
    <span>시총: <strong style="color:#e6edf3">{mc}</strong></span>
    <span>현재가: <strong style="color:#58a6ff">${price:.2f}</strong></span>
  </div>
</div>""")

    # ── Final Grade ────────────────────────────────────────────────────────────
    html.append(f"""
<div class="grade-banner grade-{gc}">
  <div class="grade-badge" style="color:{gc_color}">{final['grade']}</div>
  <div class="grade-info">
    <div class="verdict" style="color:{gc_color}">{final['verdict']}</div>
    <div class="score">가중 점수: {final['weighted_score']:.2f} / 5.00 &nbsp;|&nbsp; S(추세):{t['grade']} &nbsp; E(실적):{e['grade']} &nbsp; P(촉매):{p['grade']} &nbsp; A(타이밍):{a['grade']}</div>
  </div>
</div>""")

    # ── Checklist Table ────────────────────────────────────────────────────────
    def yn(v): return '<span style="color:#3fb950">Yes</span>' if v else '<span style="color:#f85149">No</span>'
    def pct_td(v): return f"{v:+.1f}%" if v is not None and v == v else "N/A"

    html.append("""
<div class="card">
  <h3>SEPA 체크리스트</h3>
  <table>
    <thead>
      <tr>
        <th>항목</th><th>지표</th><th style="text-align:right">수치</th>
        <th style="text-align:center">등급</th><th>코멘트</th>
      </tr>
    </thead>
    <tbody>""")

    rows = [
        ("S - 추세", "s-label", "S",
         [
            ("현재가 vs MA50",       f"${price:.2f} / ${t['ma50']:.2f}",   _badge(t["grade"]), f"MA50 대비 {pct_td(t['pct_above_ma50'])}"),
            ("현재가 vs MA200",      f"${price:.2f} / ${t['ma200']:.2f}",  "",                  f"MA200 대비 {pct_td(t['pct_above_ma200'])}"),
            ("RS 지수 (12M vs S&P)", pct_td(t["rs_12m"]),                  "",                  f"종목 {pct_td(t['stock_return_12m'])} / S&P500 {pct_td(t['spy_return_12m'])}"),
            ("Stage 2 여부",         "Yes" if t["is_stage2"] else "No",    "",                  "가격>MA50>MA200 + MA200 상승" if t["is_stage2"] else "Stage 2 미충족"),
         ]),
        ("E - 실적", "e-label", "E",
         [
            ("EPS 성장률",  f"{eps_g:.1f}%" if eps_g is not None else "N/A", _badge(e["grade"]), f"EPS 가속화: {yn(e.get('eps_acceleration'))}"),
            ("매출 성장률", f"{rev_g:.1f}%" if rev_g is not None else "N/A", "",                  f"매출 가속화: {yn(e.get('rev_acceleration'))}"),
         ]),
        ("P - 촉매", "p-label", "P",
         [
            ("R&D / 매출",          f"{rd:.1f}%",              _badge(p["grade"]), f"혁신 집중도: {'높음' if p.get('rd_intensive') else '보통'}"),
            ("순이익률 / 매출총이익률", f"{pm:.1f}% / {gm:.1f}%", "",                  f"ROE: {roe:.1f}% | 기관 보유: {(p.get('institutional_hold') or 0)*100:.1f}%"),
         ]),
        ("A - 타이밍", "a-label", "A",
         [
            ("VCP 변동폭",        f"{r1:.1f}% -> {r2:.1f}% -> {r3:.1f}%", _badge(a["grade"]), f"수축: {'전체' if a['price_contracting'] else '부분' if a['price_partially_contracting'] else '미확인'}"),
            ("거래량 비율 (20/60일)", f"{a['volume_ratio']:.2f}x",         "",                  f"감소: {yn(a['volume_declining'])}"),
            ("52주 고점 대비",    pct_td(a["pct_from_52w_high"]),          "",                  f"고점 근접: {yn(a['near_52w_high'])} | ATR: {a['atr_pct']:.2f}%"),
         ]),
    ]

    for section_name, label_cls, _, subrows in rows:
        for i, (indicator, value, badge, comment) in enumerate(subrows):
            label_cell = f'<span class="section-label {label_cls}">{section_name}</span>' if i == 0 else ""
            html.append(f"""      <tr>
        <td>{label_cell}</td>
        <td>{indicator}</td>
        <td style="text-align:right;font-family:monospace">{value}</td>
        <td style="text-align:center">{badge}</td>
        <td style="color:#8b949e;font-size:13px">{comment}</td>
      </tr>""")

    html.append("    </tbody>\n  </table>\n</div>")

    # ── Report ─────────────────────────────────────────────────────────────────
    news_html = ""
    if news:
        items = [f"<li>{item['title']}</li>" for item in news[:4] if isinstance(item, dict) and item.get("title")]
        if items:
            news_html = "<h4>최근 뉴스 헤드라인</h4><ul>" + "".join(items) + "</ul>"

    stage_str = "Stage 2 상승 추세 진입" if t["is_stage2"] else "Stage 2 조건 일부 미충족"
    rs_comment = (
        "시장 대비 탁월한 모멘텀 - 슈퍼 퍼포머 기준 충족." if rs > 20 else
        "시장 소폭 상회 - RS 추가 개선 여부 관찰 필요." if rs > 0 else
        "시장 대비 부진 - RS 플러스 전환 확인 후 진입 검토."
    )
    eps_str = f"최근 EPS 성장률 <strong>{eps_g:.1f}%</strong>, 가속화 {'확인' if e.get('eps_acceleration') else '미확인'}." if eps_g is not None else "EPS 데이터 부족."
    rev_str = f"매출 성장률 <strong>{rev_g:.1f}%</strong>, 가속화 {'확인' if e.get('rev_acceleration') else '미확인'}." if rev_g is not None else ""

    html.append(f"""
<div class="card">
  <h3>심층 분석 리포트</h3>
  <div class="prose">
    <h3>개요 및 투자 의견</h3>
    <p>{name}은(는) {sector} 섹터 {industry} 산업 기업으로, 현재가 <strong>${price:.2f}</strong> 기준
    SEPA 분석 결과 <strong style="color:{gc_color}">{final['grade']}</strong> 등급을 획득했습니다.
    가중 점수 <strong>{final['weighted_score']:.2f}/5.00</strong>으로 '{final['verdict']}'으로 평가됩니다.</p>

    <hr>
    <h3>S (Trend) - 기술적 추세</h3>
    <p>{stage_str} 상태이며, MA50 대비 <strong>{t['pct_above_ma50']:+.1f}%</strong>,
    MA200 대비 <strong>{t['pct_above_ma200']:+.1f}%</strong> 위치.
    S&P500 대비 12개월 RS <strong>{rs:+.1f}%p</strong>.
    {rs_comment}
    MA200 기울기는 {'우상향 - 장기 매수세 유입 반영.' if t['ma200_trending_up'] else '하향/횡보 - 추세 전환 확인 필요.'}</p>

    <hr>
    <h3>E (Earnings) - 실적 성장</h3>
    <p>{eps_str} {rev_str}
    미너비니 이상 기준: EPS 3분기 연속 가속화, 최소 25% 이상 성장, 매출 15% 이상.</p>
    {news_html}

    <hr>
    <h3>P (Catalyst) - 촉매 및 혁신성</h3>
    <p>순이익률 <strong>{pm:.1f}%</strong>, 매출총이익률 <strong>{gm:.1f}%</strong>, ROE <strong>{roe:.1f}%</strong>.
    R&D 비율 <strong>{rd:.1f}%</strong> - {'높은 혁신 투자로 미래 성장 동력 구축 중.' if rd > 15 else '업계 평균 수준의 R&D 투자.'}
    기관 보유 <strong>{(p.get('institutional_hold') or 0)*100:.1f}%</strong>.</p>

    <hr>
    <h3>A (Timing) - VCP 타이밍</h3>
    <p>60일 가격 변동폭: <strong>{r1:.1f}% -> {r2:.1f}% -> {r3:.1f}%</strong>.
    {'3구간 전체 수축 확인.' if a['price_contracting'] else '부분 수축 확인.' if a['price_partially_contracting'] else '수축 미확인.'}
    거래량 비율 <strong>{a['volume_ratio']:.2f}x</strong> -
    {'건강한 거래량 감소 확인.' if a['volume_declining'] else '거래량 감소 불충분.'}
    52주 고점 대비 <strong>{a['pct_from_52w_high']:+.1f}%</strong>.</p>

    <hr>
    <h3>주요 리스크</h3>
    <ul>
      <li><strong>기술적 리스크:</strong> {'MA200 이탈 시 즉각 손절 고려' if t['pct_above_ma200'] < 5 else 'MA50 이탈 시 조정 심화 가능'}</li>
      <li><strong>실적 리스크:</strong> 다음 분기 가이던스 하향 시 급락 위험</li>
      <li><strong>시장 리스크:</strong> 섹터 로테이션 및 금리 변동</li>
      <li><strong>밸류에이션:</strong> {'고PER - 미스 시 하락폭 확대' if (p.get('forward_pe') or 0) > 30 else '합리적 밸류에이션 - 안전마진 존재'}</li>
      <li><strong>손절 기준:</strong> 진입가 대비 -7~8% 철저 준수</li>
    </ul>
  </div>
</div>""")

    # ── Insights ────────────────────────────────────────────────────────────────
    inst = (p.get("institutional_hold") or 0) * 100
    insider = (p.get("insider_hold") or 0) * 100
    fpe = p.get("forward_pe") or 0
    vol_r = a["volume_ratio"]
    pct_52 = a["pct_from_52w_high"]

    insights = [
        ("RS 모멘텀의 선행 지표 효과",
         f"RS {rs:+.1f}%는 대형 기관의 축적이 이미 진행 중임을 암시합니다. "
         "역사적으로 최대 상승주의 90% 이상이 돌파 직전 RS 상위 20%를 기록했습니다."),
        ("VCP 거래량 건조화의 심리적 의미",
         f"거래량 비율 {vol_r:.2f}x는 매도 세력이 소진되고 있음을 나타냅니다. "
         "스마트 머니가 저가 매집을 완료하는 구간이며, 이후 작은 호재에도 폭발적 반응이 가능합니다."),
        ("EPS 가속화와 기관 매수 사이클",
         f"EPS {eps_g:.1f}% 성장은 애널리스트 컨센서스 상향을 유발하고, "
         "기관의 목표 보유 비중 재설정 -> 매수 압력으로 이어집니다." if eps_g else
         "EPS 가속화가 확인되는 순간 기관의 강제 매수 사이클이 시작됩니다."),
        (f"매출총이익률 {gm:.1f}%의 가격 결정력",
         f"{'50% 이상 매출총이익률은 진정한 경제적 해자의 증거입니다. ' if gm > 50 else ''}"
         "가격 인상에도 고객이 이탈하지 않는 브랜드 파워가 인플레이션 환경에서 역설적 수혜를 만듭니다."),
        (f"ROE {roe:.1f}%와 내재 성장률",
         f"내재 성장률 ~ ROE x 유보율. ROE {roe:.1f}%는 외부 자본 없이 유기적 성장이 가능함을 의미합니다."),
        ("R&D 투자의 비가시적 자산 가치",
         f"R&D {rd:.1f}%는 회계상 비용이지만 경제적으로는 자산입니다. "
         "현재 이익을 억제하는 R&D가 미래 특허 장벽을 쌓고 있다면 DCF에서 가장 과소평가된 항목입니다."),
        ("52주 고점 돌파와 오버헤드 서플라이 소멸",
         f"현재 52주 고점 대비 {pct_52:+.1f}%. 신고점 돌파는 손절 매물 소화 완료를 의미하며, "
         "매물 부재 구간에서 상승 속도가 급격히 빨라지는 경향이 있습니다."),
        ("포워드 PE와 성장 프리미엄",
         f"포워드 PE {fpe:.1f}배. "
         f"{'성장 지속 시 PE 확장이 아닌 E 성장으로 정당화됩니다. ' if fpe > 30 else '합리적 밸류에이션 - 성장 대비 저평가 여지. '}"
         "PEG 1.0 이하면 성장 대비 저평가입니다."),
        ("기관 수급 - 수요와 정보의 동시 신호",
         f"기관 보유 {inst:.1f}%는 수개월 기업 실사를 완료한 전문가들의 판단입니다. "
         "개인 투자자에게 검증 비용 없이 전문가 판단을 활용할 기회입니다."),
        ("내부자 지분과 경영진의 스킨 인 더 게임",
         f"내부자 보유 {insider:.1f}%. "
         f"{'높은 내부자 지분은 장기 기업 가치 창출에 집중할 인센티브입니다. ' if insider > 10 else '내부자 매매 동향과 함께 분석이 필요합니다. '}"
         "내부자 매수는 기업의 미래를 가장 잘 아는 사람의 신뢰 신호입니다."),
    ]

    items_html = "".join(
        f'<div class="insight-item">'
        f'<div class="insight-title">{i+1}. {title}</div>'
        f'<div class="insight-body">{body}</div>'
        f'</div>'
        for i, (title, body) in enumerate(insights)
    )
    html.append(f"""
<div class="card">
  <h3>시장이 간과하는 숨겨진 인사이트 10가지</h3>
  {items_html}
</div>""")

    # ── Conclusion ─────────────────────────────────────────────────────────────
    strengths = [lbl for lbl, g in [("강력한 추세", t["grade"]), ("실적 가속화", e["grade"]),
                                     ("우수한 펀더멘털", p["grade"]), ("VCP 패턴 성숙", a["grade"])]
                 if g in ("VS", "S")]
    weaknesses = [lbl for lbl, g in [("추세 개선 필요", t["grade"]), ("실적 모멘텀 부족", e["grade"]),
                                      ("촉매 미흡", p["grade"]), ("타이밍 미성숙", a["grade"])]
                  if g not in ("VS", "S")]

    html.append(f"""
<div class="card" style="border-color:{gc_color}">
  <h3>결론</h3>
  <div class="prose">
    <p style="font-size:16px">
      <strong style="color:{gc_color}">{name} ({tk.upper()}) - {final['grade']} 등급</strong>
      &nbsp; 가중 점수 {final['weighted_score']:.2f}/5.00
    </p>
    <p><strong>핵심 강점:</strong> {' / '.join(strengths) if strengths else '현재 두드러진 강점 없음'}</p>
    <p><strong>개선 필요:</strong> {' / '.join(weaknesses) if weaknesses else '특이 약점 없음'}</p>
    <p>{'현재 조건이 우호적입니다. VCP 피벗 포인트 돌파 + 거래량 급증 시 진입을 검토하십시오.' if final['grade'] in ('S','A++','A+') else '일부 조건이 미충족 상태입니다. 개선 신호를 기다리며 관망하십시오.'}</p>
    <p style="color:#8b949e;font-size:13px">
      리스크 관리: 진입가 대비 -7~8% 손절 준수 / 포지션 총자산 10-25% 이내 / 어닝 전 포지션 축소 검토
    </p>
  </div>
</div>""")

    return "\n".join(html)


def export_html(analysis: dict, path: str):
    body = _build_html_body(analysis)
    date_str = datetime.date.today().strftime("%Y년 %m월 %d일")
    html = _HTML_TEMPLATE.format(
        ticker=analysis["ticker"],
        body=body,
        date=date_str,
    )
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)

