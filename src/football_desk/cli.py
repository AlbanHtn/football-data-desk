import argparse
from pathlib import Path

from football_desk import case
from football_desk.build import build
from football_desk.config import COMPETITIONS, LIGUE_1
from football_desk.download import download
from football_desk.figure import write_figure
from football_desk.report import write_report


def main() -> None:
    parser = argparse.ArgumentParser(prog="football-desk")
    parser.add_argument("command", choices=["download", "build", "figure", "case"])
    parser.add_argument("--competition", choices=sorted(COMPETITIONS), default=LIGUE_1.slug)
    parser.add_argument("--page", type=Path, help="page of the recruitment case to check")
    args = parser.parse_args()
    competition = COMPETITIONS[args.competition]
    if args.command == "download":
        download(competition)
    elif args.command == "figure":
        print(f"Figure in {write_figure(competition)}")
    elif args.command == "case" and args.page:
        count, wrong = case.check_page(competition.base_dir, args.page.read_text("utf-8"))
        if wrong or not count:
            raise SystemExit("\n".join(wrong) or "No marked figure on this page")
        print(f"{count} figures checked, all as counted")
    elif args.command == "case":
        print(case.report(competition.base_dir))
    else:
        results = build(competition)
        print(f"{len(results)} checks passed, report in {write_report(results, competition)}")
