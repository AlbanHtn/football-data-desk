import argparse

from football_desk.config import COMPETITIONS, LIGUE_1
from football_desk.download import download


def main() -> None:
    parser = argparse.ArgumentParser(prog="football-desk")
    parser.add_argument("command", choices=["download"])
    parser.add_argument("--competition", choices=sorted(COMPETITIONS), default=LIGUE_1.slug)
    args = parser.parse_args()
    competition = COMPETITIONS[args.competition]
    download(competition)
