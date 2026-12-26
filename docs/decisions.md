# Decisions

## 2026-12-23: one old season, all of it

StatsBomb open data holds every event of Ligue 1 2015-16. No open source does so for a recent
season. The year is imposed by the data, the method is not. Premier League, Liga and Serie A of
the same season would only need new settings.

## 2026-12-23: source pinned to one commit

The source repository is still edited, so files are fetched at a fixed commit and stored under its
name. Two builds from the same commit read the same bytes. Moving to a newer commit is a one-line
change and a full download.

## 2026-12-23: minutes come from the events, in real time

A half lasts until its `Half End` event, stoppage included. Scaling to 90 minutes was dropped:
actions in stoppage time would count without their minutes.

Dead end: reading minutes from the line-up files. They keep a sent-off player on the pitch until
the final whistle, and lose some exits that follow treatment off the pitch. They are now only a
cross-check.

An exit flagged as permanent is cancelled if the player comes back. It happens once in the season.

Time spent off the pitch for treatment is not deducted. The quality report gives its weight.

## 2026-12-23: six position groups

Goalkeeper, centre back, full back, central midfielder, attacking midfielder or winger, striker.

Attacking midfielders and wingers were two groups at first. Only 10 players with 900 minutes were
mainly attacking midfielders, too few to rank, and 5 of them spent over 40% of their time
elsewhere. The cost: a central playmaker is compared with players who stay wide.

Splitting defensive from central midfielders was dropped. The source label follows the formation:
a move from 4-1-4-1 to 4-4-2 renames a player whose role may not have changed. A scout would find
the split more telling, but the ranking would be less reliable.

A player belongs to the group where they spent most minutes. Below 60% of their time there, they
are shown as mixed.

## 2026-12-23: 900 minutes to enter a ranking

About ten full matches. 450 was too unstable, 1,800 would remove the substitutes and young players
a scout looks for. Below 900 a player keeps a page, without ranks.

## 2026-12-23: a failed build never replaces a good base

Tables are written to a separate folder, checked there, and moved into place only if every check
passes.

## 2026-12-23: no adjustment for possession

The worry was that pressures and ball wins would only reward teams without the ball. Measured on
the season, the correlation with the team's share of passes is weak: between -0.3 and 0.1 depending
on the position. The strong bias is elsewhere, on progressive passes: 0.68 for centre backs, 0.64
for central midfielders. Indicators stay per 90 minutes, which anyone can recompute, and the
team's share of passes is shown next to them.

## 2026-12-23: 30 attempts to rank a rate

Below 30 attempts a rate has a value but no rank. It costs most on "dribblers
stopped": 47 players lose their rank there, 21 of them strikers, about whom it says little.

## 2026-12-23: the app only reads ready tables

Every figure is computed by the build, checked there, and read as it is by the app. A page cannot
show a number the checks have not seen, and it opens fast. The cost: a new minimum of minutes
needs a new build, not a slider.

## 2026-12-23: totals next to every value

A rate built on 38 shots looks as solid as one built on 140 once both are ranks. The rankings and
the player pages show the season totals behind each value. Players under 30 attempts are left out
of the ranking table, and their number is given below it.

## 2026-12-23: a team indicator is ranked only if it repeats

Nineteen candidates were measured on two random halves of the season, 300 times. Those that keep
the same order of teams describe the team; the others mostly describe luck. Goals minus xG repeats
at 0.16 and set-piece xG conceded at 0.15: they are shown as facts, without a rank. xG conceded, at
0.57, is the weakest one kept, because a team cannot be judged without its defence.

Dropped: passes per possession (0.91 with the share of passes) and the share of pressures in the
opposite half (-0.83 with passes per defensive action) as duplicates; counter-attacks (0.45) and xG
per shot conceded (0.27) as unstable.

## 2026-12-23: the style map shows long passes and pressing

One axis with the ball, one without. They overlap little (correlation 0.49), so the map separates
teams. Share of passes against pressing was dropped: at -0.74 the teams line up on a diagonal.
Share of passes against xG difference was dropped too: it shows who is strong, not how they play.
No families are drawn on the map.

## 2026-12-23: the league table includes the three matches without events

Their scores are known, so points and places are the official ones. The indicators only cover the
matches with events, and the page of the six teams concerned says so.

## 2026-12-23: before a match, the season to date

Measured on the 276 matches where both teams had played at least ten: the xG difference per match
since August correlates with the coming goal difference at 0.41, that of the last five matches at
0.32. Once the season is known, the last five add nothing measurable (0.03, with noise of 0.12).
Without the matches of Paris the link drops to 0.19 and 0.13, so the gap between the two is not
proven. The page rests on the season to date and lists the last five results as facts. A weighted
mix of the two was dropped: nothing in these figures would justify the weights.

## 2026-12-23: "before" is cut on the date, not on the match week

Five matches were played out of their week. A cut on the week would let later results in. The same
query builds the season table and every earlier one, and only its cutoff date changes. The dates
of the three matches without events come from a public results file, which has the same number of
matches as the base on every other date.

## 2026-12-23: no rank before ten matches

With less history the link with the result is weak: 0.21, then 0.10, on 40 and 51 matches. Values
are shown from the second match on, ranks only once both teams have ten matches with events.

## 2026-12-23: the page compares chances, it does not say who deserved to win

With 1 xG or more of advantage (110 matches), teams won 76% of the time and lost 8%. The page says
who had the better chances, clearly from 1 xG, slightly from 0.5, and puts the result next to it.
Penalties are left out of xG and listed on their own.

## 2026-12-23: a goals model for the probabilities

Three simple models were set on 2010-11 to 2014-15 (1,900 matches), then compared on 2015-16 (379
matches with odds). Log loss, lower is better:

| Source | 2010-15 | 2015-16 |
|---|---|---|
| Fixed frequencies | 1.071 | 1.088 |
| Elo | 1.023 | 1.032 |
| Goals, one attack and one defence rate per team | 1.023 | 1.026 |
| Average of the two | 1.021 | 1.026 |
| Odds, margin removed | 1.003 | 1.016 |

No gap between the three models is larger than the noise. The goals model was kept because it also
gives expected goals, which can be set against the xG after the match. The app shows 1.084 for fixed
frequencies: it only uses the seasons since 2010, the comparison above used all those since 2000.

## 2026-12-23: a match loses half its weight every 365 days

Chosen on 2010-11 to 2014-15 among 180, 365 and 730 days (1.026, 1.023, 1.025). Ligue 1 and Ligue 2
are fitted together, so promoted teams arrive with a history. Rates are pulled towards the average
by 1.5 goals, which only matters for teams with few matches.

## 2026-12-23: no xG in the probabilities

No earlier season in the data has xG, so their weight cannot be learned before the season starts.
Tried inside the season on 276 matches, on top of Elo, they add nothing measurable (-0.003 ± 0.008).

## 2026-12-23: past results are saved by hand

football-data.co.uk is free for private individuals but its robots file and its data page refuse
bots and automated collection. A download command was dropped. The build reads the files if they are
there and does without them otherwise.

## 2026-12-23: no style families

Tested on 318 outfield players and thirteen measures, one more than kept below, by splitting the
matches of each one into two random halves. With two groups per position, 14% to 20% of the players
changed group from one half to the other; with three, 24% to 44%. The groups were no better
separated than those found in a shapeless cloud with the same spread, except two groups of centre
backs, on which the halves agreed poorly (0.29, where 1 is perfect and 0 is chance).

Profiles are real all the same. In 54% of the cases, the profile closest to a half-season of a
player was their own other half, against 1% to 3% by chance. Centre backs are the weakest, at 37%.

## 2026-12-23: only the similar players that come back

The first name of the season comes back in 78% of the half-seasons, the fifth in 39%. A fixed list
of five would show names known to be fragile. The app keeps those of the five that come back at least
half of the time, with the share next to each. These shares flatter a little: each half is part of
the season it is compared with. With another draw of 120 half-seasons, 100 of the 1,590 pairs
crossed the line; the build uses 1,000.

## 2026-12-23: twelve measures of style

They count habits, never success. Bases are balls received, passes and opponent passes rather than
minutes, to lower the weight of possession. Passes into the box were dropped, as they mostly repeat
crosses (0.81). Teammates are 7% of the five nearest players, against 4% by chance.

## 2026-12-23: fragile ranks are marked, not removed

Teams were only ranked on indicators that repeat; players had never been put to the same test. The
matches of each player were split into two random halves, 300 times. The ranks correlate at 0.5 or
more in 37 of the 63 rankings. The others say more about the season than about the player:

- shots saved by goalkeepers: 0.05;
- xG assisted: 0.11 to 0.37, central midfielders apart (0.58);
- dribblers stopped: 0.15 to 0.40 in every group;
- nine of the twelve indicators of centre backs.

0.5 sits between the weakest team indicator kept (0.57) and the best one dropped (0.45). By the
Spearman-Brown formula it means that two thirds of the differences over a full season are real.

A fragile rank stays visible, because it did happen, but it is no longer picked as a strength or a
weakness. This changed 237 of the 345 ranked pages, and 16 have nothing left to highlight. Removing
the ranks, as for teams, would have left centre backs with three rankings. Giving a range for every
rank was more precise but heavier to read.

Four other draws of 2,000 splits give the same 26 fragile rankings. One of them, passes into the box
for wingers, is just below the line (0.495 to 0.499).

## 2026-12-23: a match week report, with players as plain facts

The report holds the facts worth telling, the results, the league table and the best players. Facts
come from fixed rules, listed in [indicators.md](indicators.md), and the page shows six at most.

The place of players was the open question. From one match to the next, the totals of a player
correlate at 0.29 to 0.42 depending on the domain (7,395 pairs of matches of 60 minutes or more). A
great match says little about the following one. So the report gives the highest raw total in four
domains, without a mark. A team of the week was set aside: it needs weights nobody can justify, and
the project gives no overall mark to players. Leaving players out was the third option.

A streak is told when it starts and when it ends, not every week: Paris went 27 matches without
defeat and would have filled most reports. Match week 2 has nothing to tell and the page says so.

Five matches were put back. The report of their own week lists them as not played yet, and they
count in the next one. Reading the table of a week from the match week number would have used
results that came up to a month later.

## 2026-12-26: a recruitment case, with the side of the full backs

The similar players of Djibril Sidibé, a left back, are mostly right backs: Rafael, Hamari Traoré and
Jérémy Pied, against Layvin Kurzawa alone on the left. The groups ignore the side. Splitting full
backs in two would halve every ranking, so the side is only used as a filter in the case.

The rule was written before the list was computed, though some ranks had been seen earlier. Eight
variants change one thing at a time. Issiaga Sylla is first in eight lists out of nine and leaves the
last one, which asks for 80% of the time on the left. Players level with the third place are all kept:
in one variant, third place is shared by two players.

The figures carry a mark in the page and `football-desk case --page` counts them again. Figures written
in words, ages and contract dates are not covered.
