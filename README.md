# football-data-desk

**Can one season of open event data be turned into player figures a scout can trust?**

## The answer, so far

Partly. The counts hold together: the base covers 377 of the 380 matches of Ligue 1 2015-16, with
1,358,593 events and 574 players, and the goals counted in the events give back the official score
of every match. The ranks need more care. Fifteen indicators rank the 345 players with at least 900
minutes inside each position group, which makes 63 rankings. In 37 of them the order of players
holds from one random half of the season to the other. The 26 others, among them the shots saved by
goalkeepers, are marked as fragile and never called a strength or a weakness.

A local app, in French, shows the rankings, a map of team styles and one page per player, per team
and per match, and sets two players side by side. A report sums up each match week. Twelve more
measures describe how a player plays, whatever the level.

The map puts Paris and Lyon together, short passes and high pressing, and shows how far results can
stray from play: Toulouse finished 17th with the 5th best xG created and the 7th best xG conceded,
after conceding 54 goals from chances worth 37, penalties aside. Each match has two views: what was
known the day before, and what the match showed.

[One recruitment case](https://albanhtn.github.io/recrutement/), in French, shows the base at work: who
could replace Djibril Sidibé at Lille in the summer of 2016.

Before each match, a small goals model gives the chances of a win, a draw and a loss. Over the season
it clearly beats fixed frequencies (log loss 1.026 against 1.084) and stays behind the bookmaker's
odds (1.016), by a gap that one season is too short to prove.

![Sofiane Boufal against the attacking midfielders and wingers of Ligue 1 2015-16 on twelve
indicators: first of 71 for dribbles completed, 65th for losses](docs/player.png)

## How I know

- Twenty checks run at every build. If one fails, the previous base stays in place.
- The three missing matches are named, and found again by listing every fixture two teams should
  have played.
- Minutes are read from the events, then compared with the team sheets of the source. The gaps
  come from the team sheets, which keep 115 of the 116 players sent off on the pitch.
- Every indicator is tested on an invented match counted by hand. Four surprising names were
  recounted from the source files, outside the base, with the same result. So were the figures of
  six teams.
- A ranking of players is solid when the ranks of the two halves correlate at 0.5 or more, on average
  over 300 random splits. Six indicators were recounted from the source files with another draw: the
  largest gap is 0.03.
- A team indicator is ranked only if it keeps the same order of teams from one random half of the
  season to the other. Goals minus xG do not: they are shown, never called a strength.
- What is shown before a match only uses earlier dates. A test rewrites the later matches and expects
  the same page. A separate script walked through the calendar and found the same league places,
  goals and xG in all 734 pre-match situations of the season.
- The report of a match week stops on its last evening. League tables, streaks and moves of the 38
  reports were recounted from the source files by a separate script, with no difference; so were the
  best players of 13 match weeks in three domains out of four.
- The model was set on the five seasons before 2015-16. Its forecasts were solved again with another
  method on 59 matches: the largest gap is below one billionth. A second source gives the same date
  and score for all 380 matches.
- Style families were tried and dropped: with three groups, 24% to 44% of the players changed group
  between two random halves of the season. Resemblances hold better, so a player page names the ones
  that come back in at least half of the 1,000 half-seasons drawn: three names on average, none for
  nine players out of 318. All twelve measures were recounted from the source files.
- The app is run on the same kind of invented season, down to the page of every player in it.
- The page [reports/quality.md](reports/quality.md) is rewritten by the build itself.

## Where it breaks

- The events are taken as the source recorded them. Nothing here compares them with video or with
  another provider.
- Six teams have one match fewer, so their totals are not the official ones.
- The season is old. Open data imposes the year, not the method. With a single season, nothing here
  shows that a rank would repeat the year after.
- A solid rank may still owe something to the team, which is the same in both halves. Near 0.5 the
  verdict is uncertain: with a few dozen players, these correlations are known within about 0.1.
- Position labels follow the formation, not the role. Attacking midfielders are ranked with
  wingers, because only ten players with 900 minutes are mainly attacking midfielders.
- Playing for a team that keeps the ball inflates progressive passes: among centre backs and
  central midfielders the correlation with the team's share of passes is 0.68 and 0.64. Indicators
  are per 90 minutes and not adjusted for it.
- Twenty teams over one season are enough for a map, not for families of styles. Among the ranked
  team indicators, xG conceded is the least stable.
- What is known before a match says little about it: the xG difference to date correlates with the
  coming goal difference at 0.41, and at 0.19 without the matches of Paris.
- The goals model knows nothing of injuries, transfers or stakes. On the last day it made Angers the
  favourite against Toulouse, who were playing to stay up and won. It is no betting tool.
- What a match week report calls worth telling follows fixed thresholds chosen by reading, not
  tuned. Streaks ignore the season before.
- Similar players are similar for one season and inside one position group. Centre backs are the
  hardest to tell apart. A name close to the 50% line can enter or leave with another draw.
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

`uv run football-desk figure` draws the figure above, once the StatsBomb logo from their
[media pack](https://statsbomb.com/media-pack/) is saved in `data/brand/`.

`uv run football-desk case` prints the figures of the recruitment case. With `--page`, it checks the
marked figures of a saved copy of the page.

The download takes one file at a time, resumes where it stopped, and stores about 110 MB. The build
writes Parquet tables to `data/base/ligue1-2015-16/`: `matches`, `teams`, `players`, `squads`,
`appearances`, `stints`, `events`, `shots`, `passes`, `player_seasons`, `indicators`,
`rank_stability`, `player_styles`, `similar_players`, `team_seasons`, `team_indicators`, `results`,
`team_matches`, `match_indicators`, `before_matches`, `before_indicators`, `past_results`,
`probabilities`, `rounds`, `round_matches`, `round_tables`, `round_facts`, `round_players`.

The probabilities need past results and odds from
[football-data.co.uk](https://www.football-data.co.uk/francem.php). The site keeps them for private
individuals and refuses bots, so nothing here downloads them: save by hand the Ligue 1 and Ligue 2
files from 2010-11 to 2015-16 in `data/raw/football-data/`, under any names, then build. Without them
the app works and leaves the probabilities out.

## Notes

Data: [StatsBomb open data](https://github.com/statsbomb/open-data) and
[football-data.co.uk](https://www.football-data.co.uk), under their own terms. No data
file is stored in this repository, and the tests use an invented match. Definitions are in
[docs/indicators.md](docs/indicators.md). Choices and dead ends are in
[docs/decisions.md](docs/decisions.md). Code under the MIT licence.
