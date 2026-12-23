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
