import sys
import os

# Windows: switch console to UTF-8
if sys.platform == "win32":
    os.system("chcp 65001 > nul 2>&1")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, TimeElapsedColumn

console = Console()

HELP = """
[bold cyan]SEPA Master AI Engine[/bold cyan]

[bold]사용법:[/bold]
  python main.py [dim]<티커>[/dim]            터미널 출력
  python main.py [dim]<티커>[/dim] --html     HTML 리포트 저장
  python main.py [dim]<티커>[/dim] --html [dim]<파일명>[/dim]  파일명 지정

[bold]예시:[/bold]
  python main.py AAPL
  python main.py NVDA --html
  python main.py TSLA --html TSLA_report.html
"""


def main():
    args = sys.argv[1:]

    if not args or args[0] in ("-h", "--help"):
        console.print(HELP)
        sys.exit(0)

    ticker = args[0].strip().upper()
    save_html = "--html" in args

    html_path = None
    if save_html:
        idx = args.index("--html")
        if idx + 1 < len(args) and not args[idx + 1].startswith("-"):
            html_path = args[idx + 1]
        else:
            html_path = f"{ticker}_SEPA_report.html"

    from analyzer import analyze
    from formatter import print_full_report, export_html

    with Progress(
        SpinnerColumn(),
        TextColumn("[bold cyan]{task.description}"),
        TimeElapsedColumn(),
        console=console,
        transient=True,
    ) as progress:
        progress.add_task(f"[{ticker}] SEPA 분석 중...", total=None)
        try:
            analysis = analyze(ticker)
        except Exception as exc:
            console.print(f"\n[bold red]오류:[/bold red] {exc}")
            sys.exit(1)

    print_full_report(analysis)

    if save_html:
        export_html(analysis, html_path)
        console.print(f"\n[bold green]HTML 리포트 저장 완료:[/bold green] [cyan]{html_path}[/cyan]")
        console.print(f"[dim]브라우저에서 열려면: start {html_path}[/dim]")


if __name__ == "__main__":
    main()
