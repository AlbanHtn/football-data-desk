import argparse

from football_desk.build import build
from football_desk.config import COMPETITIONS, LIGUE_1
from football_desk.download import download
from football_desk.figure import write_figure
from football_desk.report import write_report


def main() -> None:
    parser = argparse.ArgumentParser(prog="football-desk")
    parser.add_argument("command", choices=["download", "build", "figure"])
    parser.add_argument("--competition", choices=sorted(COMPETITIONS), default=LIGUE_1.slug)
    args = parser.parse_args()
    competition = COMPETITIONS[args.competition]
    if args.command == "download":
        download(competition)
    elif args.command == "figure":
        print(f"Figure in {write_figure(competition)}")
    else:
        results = build(competition)
        print(f"{len(results)} checks passed, report in {write_report(results, competition)}")
