# football-data-desk

**Can one season of open event data be turned into player figures a scout can trust?**

## The answer, so far

The foundation holds. The base covers 377 of the 380 matches of Ligue 1 2015-16: 1,358,593 events
and 574 players, 345 of them with at least 900 minutes. The goals counted in the events give back
the official score of every match. Fifteen indicators are computed per player and ranked inside each
position group. A local app, in French, shows the rankings and one page per player.

## How I know

- Twelve checks run at every build. If one fails, the previous base stays in place.
- The three missing matches are named, and found again by listing every fixture two teams should
  have played.
- Minutes are read from the events, then compared with the team sheets of the source. The gaps
  come from the team sheets, which keep 115 of the 116 players sent off on the pitch.
- Every indicator is tested on an invented match counted by hand. Four surprising names were
  recounted from the source files, outside the base, with the same result.
- The app is run on the same kind of invented season, down to the page of every player in it.
- The page [reports/quality.md](reports/quality.md) is rewritten by the build itself.

## Where it breaks

- Six teams have one match fewer, so their totals are not the official ones.
- The season is old. Open data imposes the year, not the method.
- Position labels follow the formation, not the role. Attacking midfielders are ranked with
  wingers, because only ten players with 900 minutes are mainly attacking midfielders.
- Playing for a team that keeps the ball inflates progressive passes: among centre backs and
  central midfielders the correlation with the team's share of passes is 0.68 and 0.64. Indicators
  are per 90 minutes and not adjusted for it.
- Goals prevented by a goalkeeper cannot be measured: the open data has no post-shot expected
  goals.

## Run it

Needs [uv](https://docs.astral.sh/uv/).

```
uv sync
uv run football-desk download
uv run football-desk build
uv run streamlit run app/streamlit_app.py
uv run pytest
```

The download takes one file at a time, resumes where it stopped, and stores about 110 MB. The build
writes Parquet tables to `data/base/ligue1-2015-16/`: `matches`, `teams`, `players`, `squads`,
`appearances`, `stints`, `events`, `shots`, `passes`, `player_seasons`, `indicators`.

## Notes

Data: [StatsBomb open data](https://github.com/statsbomb/open-data), under its own terms. No data
file is stored in this repository, and the tests use an invented match. Definitions are in
[docs/indicators.md](docs/indicators.md). Choices and dead ends are in
[docs/decisions.md](docs/decisions.md). Code under the MIT licence.
