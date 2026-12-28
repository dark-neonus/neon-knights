# Balancing the battles by itself

`scripts/balance.py` plays very many battles of the real simulation with no picture, no player and no AI service, and
searches the numbers of the game for a better balance. It costs no tokens, only processor time.

```sh
PY=tools/voice/env/bin/python                 # any Python 3.11+ with numpy
$PY scripts/balance.py measure --battles 72   # how the game stands now: win shares, length, worth of each unit
$PY scripts/balance.py tune --dials 'siege.*' --minutes 60
$PY scripts/balance.py tune --resume --minutes 60      # go on from tools/balance/state.json
$PY scripts/balance.py compare --battles 200  # defaults against the found numbers, on seeds never tuned on
$PY scripts/balance.py apply                  # shows the table, asks, writes native/src/sim/dials.rs; then ./build.sh
```

**The dials** are listed in `native/src/sim/dials.rs` with their lowest and highest value: the siege (walls, the
garrison's shelter, the wait for fresh men, the rout), health and harm of each people and each kind of unit, shooters'
harm and scatter, engines' harm. `--dials` takes patterns: `'siege.*,power.elf.*'`. Fewer dials need fewer battles.

**How it searches** (cross-entropy method): each generation it draws `population` sets of numbers around a centre, plays
the same battles with the same seeds for each, and moves the centre towards the best ones. The **loss** (lower is better)
is the distance from the targets plus a penalty for leaving the defaults. `tools/balance/best.json` is the centre.

**Settings** are in `scripts/balance.toml`, each with a comment; the command line overrides them
(`--population 24`, `--set targets.siege_attacker=0.4`).

| Setting | Effect |
|---|---|
| `population` | more sets per generation: a wider, steadier search, slower generations (16 to 32) |
| `battles` | per set: less luck in the score. Under about 40 the search mostly follows noise |
| `elite` | share that leads the next generation; smaller is greedier |
| `sigma`, `sigma_floor` | first and smallest spread, as a share of a dial's range |
| `smoothing` | step of the centre; lower is calmer |
| `generations`, `minutes` | when to stop |
| `seed`, `threads` | other luck; battles side by side (default: cores − 2, at nice 10) |
| `army`, `kinds`, maps, seconds | which battles are played; small armies are much faster but play differently |
| `targets`, `weights` | what "balanced" means |

**Time.** A duel of 200 men a side takes a few seconds, a siege from half a minute to a few minutes, longer on a busy
machine. A generation is `population × battles` of them shared by `threads`. For a real answer: a night
(`--minutes 480`), `battles` 48 or more, then `compare` with a few hundred.

**Traps**
- Bots' play is not the player's play: a number that is fair among bots may be unfair to you. Play it before keeping it.
- A small run finds luck. Trust only `compare`, and only differences larger than about two standard errors.
- What was not tuned on can break: tune on duels and sieges, small and large armies, then measure all of them.
- The arena has no weather, no night, no hero, and no model data (so no towers or riders on the great beasts).
- A battle broken off at its time limit counts for the defender in a siege.
- After `apply`, run the rule tests: some were written around the old numbers.
