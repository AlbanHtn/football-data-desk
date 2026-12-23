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

A ranking is fragile when the ranks of two random halves of the season correlate below 0.5. The
values are in `rank_stability` and on the method page of the app.

## Playing style

Outfield players with at least 900 minutes, compared inside their position group. High is neither
good nor bad.

| Measure | Definition |
|---|---|
| Height of balls received | Average distance from the own goal line, as a share of the pitch |
| Distance from the axis | Average distance from the middle of the pitch, 100 on the touchline |
| Pass length | Average length of open-play passes |
| Progressive passes, crosses | Share of open-play passes, completed or not |
| Progressive carries, dribbles tried, shots | Per 100 balls received, penalties left out |
| Pressures, tackles and interceptions | Per 100 opponent passes while on the pitch. Times dribbled past count as attempts |
| Pressures in the opposite half | Share of the pressures |
| Aerial duels | Won or lost, per 90 minutes |

Two players are close when the average gap over the twelve measures is small, each counted in
standard deviations of the group. `similar_players` holds every pair, with its place and how often
it is among the five nearest on random halves of the season.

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

## Match weeks

| Table | Holds |
|---|---|
| `rounds` | First and last day of each match week |
| `round_matches` | Every match, with the report it belongs to and the chance the model gave to its result |
| `round_tables` | The league table on the last evening, and the place in the report before |
| `round_facts` | What is worth telling, in order |
| `round_players` | The highest total of the match week: chances (xG shot or set up in open play), balls won, dribbles completed, progressive passes and carries |

A match played more than three days after the middle date of its week was put back. It joins the
first report that closes after it, and the last report closes the season.

| Fact, in order | Rule | Count over the season |
|---|---|---|
| Unexpected result | The model gave it less than 20% | 23 |
| Result against the chances | At least 1 xG more than the opponent, without winning | 26 |
| Streak that starts or ends | 4 wins, 4 defeats, 8 without defeat, 7 without a win. One per team | 90 |
| Move in the table | 3 places since the report before, from match week 10 | 48 |

## Probabilities

`probabilities` holds one row per match and source. The three probabilities add up to one.

| Source | Definition |
|---|---|
| `model` | Expected goals = league average at home or away x attack of the team x defence of the opponent, from the matches of the five previous years. Two independent Poisson distributions then give every score up to 10 goals |
| `odds` | Inverse of the Bet365 odds, scaled to add up to one. Taken before the match, not at kick-off |
| `naive` | Share of home wins, draws and away wins in Ligue 1 from 2010-11 to 2014-15 |

Log loss is the average of -ln(probability given to the actual result).
