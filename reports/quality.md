# Data quality: Ligue 1 2015-16

Source: StatsBomb open data, `statsbomb/open-data` at commit `4b73468fc5b0`, fetched 2026-12-23.
The base holds 1,358,593 events and 574 players who took part in at least one match.
This page is written by `football-desk build`.

## What passes

The build stops, and keeps the previous base, if any of these fails.

| Check | Result |
|---|---|
| 377 matches | pass |
| The fixtures without a match are the ones named in the settings | pass |
| No duplicated key in any table | pass |
| Goals counted in the events equal the official score | pass |
| Eleven starters per team | pass |
| Two teams per match, both from the fixture | pass |
| Every player with an event is on the team sheet | pass |
| Team minutes equal eleven times the match, less the players lost | pass |
| Spells by position add up to the minutes played | pass |
| No player acts before coming on or after going off | pass |
| Every assisted shot points back to its pass | pass |
| Season totals per player add up to the shots and passes of the base | pass |
| Season totals per team add up to the shots and passes of the base | pass |
| The league table holds every scheduled match of every team | pass |
| Every ranking of players says whether it repeats | pass |
| Every ranked outfield player is compared with the rest of the position | pass |
| The past results give every match of the season the same date and score | pass |
| Every match has a probability from the model, and each source adds up to one | pass |
| What is known before a match stops the day before | pass |
| The report of a match week holds the matches played by its last evening, and no other | pass |

## What is missing

3 of the 380 scheduled matches are not in the source:

- Bastia – Gazélec Ajaccio, match week 14, 2015-11-22, 1-2
- Saint-Étienne – Paris Saint-Germain, match week 23, 2016-01-31, 0-2
- Troyes – Bordeaux, match week 36, 2016-04-30, 2-4

6 teams therefore have one match fewer: Bastia, Bordeaux, Gazélec Ajaccio, Paris Saint-Germain, Saint-Étienne, Troyes.
1 match carries no data version. Its events pass the same checks as the others.

## Minutes

Time is real playing time, stoppage included: 90.5 to 105.6 minutes per match, 94.9 on average.

- Minutes come from the events, because the team sheet of the source keeps players on the pitch after they left: 115 of the 116 players sent off, 8 substituted right after treatment and 2 injured for good.
- Everywhere else the two agree within three seconds, once treatment is set aside. Exceptions: 1.
- 7 players left injured without being replaced.
- Treatment off the pitch is not deducted: 489 cases, 448 minutes, 0.06% of the total.

## Players with at least 900 minutes

"Mixed" players spent less than 60% of their time in their main group.

| Position group | Players | Mixed |
|---|---|---|
| goalkeeper | 27 | 0 |
| centre back | 67 | 3 |
| full back | 65 | 4 |
| central midfielder | 77 | 6 |
| attacking midfielder or winger | 71 | 5 |
| striker | 38 | 5 |

Every group holds at least 15 players.

## What this rules out

- Season totals of the 6 teams above, and of their players, are not the official totals.
- "After match week N" and "on that date" differ. Matches played after the usual date of the next week: week 7 (1), week 9 (1), week 27 (1), week 28 (1), week 35 (1). Anything computed "as of" a moment must filter on the date.
- Position labels follow the formation, not the role, so defensive and central midfielders share one group.
- The open data has no post-shot expected goals, so goals prevented by a goalkeeper cannot be measured.
