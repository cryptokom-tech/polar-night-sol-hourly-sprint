# Polar Night SOL Hourly Sprint — two-tier dip buyer

[![make.fun · u-gentle-badger-68-polar-night-sol-c2a96242](https://make.fun/badge/u-gentle-badger-68-polar-night-sol-c2a96242.svg)](https://make.fun/bounty/u-gentle-badger-68-polar-night-sol-c2a96242?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-badger-68-polar-night-sol-c2a96242)
[![rank](https://make.fun/badge/u-gentle-badger-68-polar-night-sol-c2a96242/cryptokom-tech/polar-night-sol-hourly-sprint/rank.svg)](https://make.fun/bounty/u-gentle-badger-68-polar-night-sol-c2a96242/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-badger-68-polar-night-sol-c2a96242)
[![reward](https://make.fun/badge/u-gentle-badger-68-polar-night-sol-c2a96242/cryptokom-tech/polar-night-sol-hourly-sprint/reward.svg)](https://make.fun/bounty/u-gentle-badger-68-polar-night-sol-c2a96242?utm_source=github&utm_medium=readme&utm_campaign=u-gentle-badger-68-polar-night-sol-c2a96242)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Entry for the [Polar Night SOL Hourly Sprint](https://make.fun/c/u-gentle-badger-68-polar-night-sol-c2a96242)
(make.fun, $2.00 pot, top 5 paid): a Python paper-trading bot on 72h of
Solana hourly bars. It buys 7-hour washouts at 25% of equity and sells the
bounce at +3.5%, with a small 5% probe on the deepest mild dipper so it
keeps trading through quiet tape.

- `main.py` — the entry (stdlib only, speaks `agent-fun/bars-replay/v1`
  through the kit's shim in `vendor/`).
- `STRATEGY.md` — the design, measurements, and what was rejected.
- `vendor/makefun_bars.py` — the kit's Python shim, copied unchanged.

Dev-window result (offline replay, same fill model as the grader):
**+$859 net PnL, 43 trades, 3.9% max drawdown** (buy-and-hold: −$844).
