# Fight simulator

The fight simulator lets armies fight thousands of battles against each other without any graphics, sound or delays, and tells how strong they are. It uses the same
rules and the same computer player as the game. It does not need any files of the original game.

It can also play [whole games](#whole-games) from the first day until only one player is left, to see which factions win when money, buildings and growth matter too.

## Quick start

Run it without any options to compare all factions with each other at every stage of the game:

```sh
fight_simulator
```

It takes about a minute on a computer with 4 cores. The most important results are shown right away, and the full report is in the file `fight-report.md`.

Other examples:

```sh
# Only two factions, late in the game, with more battles for a better precision
fight_simulator --factions "Duskmarch,Knight" --stage late --battles 500

# Your own armies
fight_simulator --army "Riders: 10 Champion, 25 Pikeman" --army "Dragons: 3 Black Dragon"

# Your own armies with heroes: write the class after the name
fight_simulator --army "Riders (Knight): 10 Champion" --army "Dragons (Warlock): 3 Black Dragon" --hero-level 10

# Include attacks on castles
fight_simulator --siege

# Try new stats of creatures without changing the game
fight_simulator --stats new-stats.txt
```

The file with new stats has one change per line: a creature, a stat and its new value.

```text
# Everything after this sign is a comment
Veteran Pikeman health 21
Champion gold 400
```

The stats are `attack`, `defense`, `damage-min`, `damage-max`, `health`, `speed`, `shots`, `growth` and `gold`. To see all factions and creatures with their current
stats, use `--list`. To see all options, use `--help`.

## How to read the report

**Strength of factions.** The average of the six original factions is 100. A faction with 120 is as strong as an average faction with an army that is 20% bigger.
The original factions are far from being equal, so a new faction is fine as long as it is within their range. The report lists every faction and creature that is outside
of this range.

**Win rates.** How often one faction wins against another. These numbers look more dramatic than they are: an army that is only 10% stronger can win almost all battles
when no heroes and no luck are involved. Use the strength to decide about the balance.

**Creatures.** Equal groups of creatures of the same level fight against each other. _Each_ is the worth of one creature, _per week_ takes the weekly growth into account,
and _per gold_ the price. A creature that is stronger than all the others of its level is not a problem if its growth or its price make up for it.

## How it works

* **Armies.** Every faction gets the creatures that grow in its castle within a few weeks: only basic creatures early in the game, upgraded ones later. In a half of the
  tests there is not enough gold to hire everyone. The simulator tries different armies for every faction and picks the best one.
* **Heroes.** Heroes have the level 3 (early), 8 (middle) or 15 (late). They gain skills in the same way as heroes of computer players do, and learn random spells from
  their mage guild. They have no artifacts. Half of the tests are without heroes. Armies without heroes are 10 times bigger to reduce the influence of luck.
* **Strength.** After every battle the winner's army becomes smaller and the loser's army bigger, until both win equally often. The ratio of the sizes shows how much
  stronger one of them is.
* **Sieges.** A hero attacks a castle with a moat and turrets. The defenders have no hero.
* **Seed.** The same seed and options always give the same results on the same computer, no matter how many processor cores are used.
  Use another `--seed` to check whether a small difference is real.

Both sides are controlled by the computer player. A human may be able to get more out of some creatures, so the results are a good hint but not the whole truth.

## Whole games

```sh
fight_simulator --whole-games
```

The computer plays hundreds of games against itself on random maps: capturing mines, building castles, hiring heroes and armies, exploring the map and fighting. It takes
about 8 minutes on a computer with 4 cores, and the full report is in the file `game-report.md`.

```sh
# More games for a better precision
fight_simulator --whole-games --rounds 20

# Only three factions, only on small maps for two players
fight_simulator --whole-games --factions "Duskmarch,Knight,Wizard" --map small-2

# Your own map and big random maps for six players
fight_simulator --whole-games --map maps/Lost_Temple.fh2m --map large-6

# Try new stats of creatures in whole games
fight_simulator --whole-games --stats new-stats.txt
```

By default there are small and medium maps for two players, and medium maps for four players. In every round, each pair of factions plays on its own new map. On maps for
more players the groups are different in every round.

The report shows:

* **Victories.** The overall value of an average faction is 100. A faction with 120 wins 20% more often than that. Look at the precision after the ± sign: a difference
  that is smaller than this can be luck. More `--rounds` make it more precise, 4 times as many rounds are twice as precise.
* **Duels.** How often every faction wins against every other one on maps for two players.
* **Money and growth.** The army, the income, the mines and the castles of every faction after 2, 4 and 8 weeks.
* **Dwellings.** How soon the dwellings of every faction are ready. If a faction loses too often although its creatures are strong, its buildings may be too expensive.

Some details:

* **Starting positions.** The same factions play on the same map as many times as there are players, so everyone starts once at every position. No map gives
  an advantage to a faction.
* **Rules.** Everyone starts with the same resources at the normal difficulty, and the only way to win is to defeat everyone else. On a map file, all castles and
  heroes of the players belong to the chosen factions, and special victory conditions are ignored. If nobody has won after `--max-days`, all survivors share the victory.
* **The computer player.** A faction that wins often may be strong, or it may just suit the computer player. Sudden differences between whole games and single battles are
  a reason to look at the costs of buildings and creatures, not a proof that the faction is unbalanced for humans.

## How to build it

Install the same packages that are needed to [build the game with CMake](README_cmake.md), and run:

```sh
cmake -B build -DCMAKE_BUILD_TYPE=Release -DENABLE_FIGHT_SIMULATOR=ON
cmake --build build --target fight_simulator --config Release --parallel
```

The program is in the directory `build`, or `build/Release` on Windows. Do not use a debug build, it is much slower.

For every pull request that changes the code, GitHub also builds the simulator for Windows: open the check _Fight simulator (Windows)_, go to its summary, and download
`fight_simulator_windows_x64`. If Windows complains about missing `VCRUNTIME` or `MSVCP` files, install the
[Visual C++ Redistributable](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist).
