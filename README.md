# football-data-desk

**Can one season of open event data be turned into player figures a scout can trust?**

## The answer, so far

The foundation holds. The base covers 377 of the 380 matches of Ligue 1 2015-16: 1,358,593 events
and 574 players, 345 of them with at least 900 minutes. The goals counted in the events give back
the official score of every match. Fifteen indicators are computed per player and ranked inside each
position group, and nine per team. A local app, in French, shows the rankings, a map of team styles
and one page per player, per team and per match.

The map puts Paris and Lyon together, short passes and high pressing, and shows how far results can
stray from play: Toulouse finished 17th with the 5th best xG created and the 7th best xG conceded,
after conceding 54 goals from chances worth 37, penalties aside. Each match has two views: what was
known the day before, and what the match showed.

## How I know

- Fifteen checks run at every build. If one fails, the previous base stays in place.
- The three missing matches are named, and found again by listing every fixture two teams should
  have played.
- Minutes are read from the events, then compared with the team sheets of the source. The gaps
  come from the team sheets, which keep 115 of the 116 players sent off on the pitch.
- Every indicator is tested on an invented match counted by hand. Four surprising names were
  recounted from the source files, outside the base, with the same result. So were the figures of six teams.
- A team indicator is ranked only if it keeps the same order of teams from one random half of the
  season to the other. Goals minus xG do not: they are shown, never called a strength.
- What is shown before a match only uses earlier dates. A test rewrites the later matches and expects
  the same page. A separate script walked through the calendar and found the same league places,
  goals and xG in all 734 pre-match situations of the season.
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
- Twenty teams over one season are enough for a map, not for families of styles. Among the ranked
  team indicators, xG conceded is the least stable.
- What is known before a match says little about it: the xG difference to date correlates with the
  coming goal difference at 0.41, and at 0.19 without the matches of Paris.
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
`appearances`, `stints`, `events`, `shots`, `passes`, `player_seasons`, `indicators`,
`team_seasons`, `team_indicators`, `results`, `team_matches`, `match_indicators`, `before_matches`,
`before_indicators`.

## Notes

Data: [StatsBomb open data](https://github.com/statsbomb/open-data), under its own terms. No data
file is stored in this repository, and the tests use an invented match. Definitions are in
[docs/indicators.md](docs/indicators.md). Choices and dead ends are in
[docs/decisions.md](docs/decisions.md). Code under the MIT licence.
