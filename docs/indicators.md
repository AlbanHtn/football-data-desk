# Indicators

## Players

Volumes are per 90 minutes played, stoppage time included. Rates are per 100 attempts. Ranks compare
players of the same position group with at least 900 minutes, and at least 30 attempts for a rate.

Distances are in yards on a 120 by 80 pitch. "Open play" leaves out corners, free kicks, throw-ins,
goal kicks and kick-offs.

| Indicator | Definition |
|---|---|
| Non-penalty xG | Sum of the xG of the player's shots, penalties left out |
| xG assisted, open play | Sum of the xG of the shots that follow the player's open-play passes |
| Passes into the box | Completed open-play passes from outside the box into it |
| Progressive passes | Completed open-play passes ending at least 10 yards closer to the goal, beyond the first 40% of the pitch |
| Progressive carries | Carries under the same rule |
| Passes completed under pressure | Completed / attempted open-play passes under pressure |
| Dribbles completed | Completed dribbles |
| Losses per 100 balls received | (Miscontrols + dispossessions + failed dribbles) / balls received. Lower is better |
| Pressures | Pressure events |
| Tackles and interceptions won | Tackles and interceptions with a winning outcome |
| Dribblers stopped | Tackles / (tackles + times dribbled past) |
| Aerial duels won | Won / (won + lost). Wins are recorded on the pass, shot, clearance or miscontrol |
| Shots saved | Goalkeepers. Saves / (saves + goals conceded), penalties and own goals left out |
| Actions off the line | Goalkeepers. Claims, punches, sweeps and smothers |
| Long passes completed | Goalkeepers. Completed / attempted passes of 35 yards or more |

## Teams

Per 90 minutes of match, stoppage time included. Shots, goals and xG leave out penalties and own
goals. Stability is the correlation between two random halves of the season, averaged over 300
draws; with 20 teams it is itself only a rough figure.

| Indicator | Definition | Stability |
|---|---|---|
| **Style, not ranked** | | |
| Share of passes | Passes of the team / passes of the match | 0.90 |
| Passes per defensive action | Opponent passes in the first 60% of their pitch / tackles, interceptions, fouls and times dribbled past in that area. Lower means more pressing | 0.77 |
| Long passes | Share of open-play passes of 35 yards or more | 0.93 |
| Crosses | Share of crosses among open-play passes attempted into the box | 0.75 |
| **Quality, ranked** | | |
| xG created | xG of the team's shots | 0.77 |
| xG conceded | xG of the opponents' shots. Lower is better | 0.57 |
| Shots | Shots of the team | 0.62 |
| Shots conceded | Shots of the opponents. Lower is better | 0.69 |
| xG per shot | xG created / shots | 0.68 |
| **Facts, not ranked** | | |
| Goals minus xG | Over the season | 0.16 |
| xG conceded minus goals conceded | Over the season | 0.11 |
| Set-piece xG, created and conceded | Shots in possessions that start from a corner or a free kick | 0.57 and 0.15 |

## Matches

The team indicators above, computed twice more with the same formulas.

| Table | Covers | Rank |
|---|---|---|
| `before_indicators` | Matches played on an earlier date than this one | Among the teams at that date, once both sides have ten matches with events |
| `match_indicators` | This match alone | None |

`before_matches` holds the league table on the eve of the match: matches, points, goals and place.

## Probabilities

`probabilities` holds one row per match and source. The three probabilities add up to one.

| Source | Definition |
|---|---|
| `model` | Expected goals = league average at home or away x attack of the team x defence of the opponent, from the matches of the five previous years. Two independent Poisson distributions then give every score up to 10 goals |
| `odds` | Inverse of the Bet365 odds, scaled to add up to one. Taken before the match, not at kick-off |
| `naive` | Share of home wins, draws and away wins in Ligue 1 from 2010-11 to 2014-15 |

Log loss is the average of -ln(probability given to the actual result).
