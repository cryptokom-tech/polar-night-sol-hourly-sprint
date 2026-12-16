# Strategy: two-tier dip buyer

## The problem
The final window is 72 fresh hourly bars (18–21 Dec), scored on net PnL,
and a prize needs a PnL above the house buy-and-hold baseline (equal-weight
all 7 symbols, held). The dev window (29 Oct – 3 Nov) is a downtrend:
buy-and-hold loses −$844 on $10,000 (−8.4%). Every always-invested design
tested loses money in flat or falling tape — hourly momentum chasing loses
hundreds, and short-cadence rebalancing whipsaws. The only designs that
beat buy-and-hold on this data buy washouts and sell the bounce: hourly
returns mean-revert at this horizon (pooled lag-1 autocorrelation of 1h
returns ≈ 0.06, 7h returns swinging −14% to +8%).

## The design
- **Signal:** trailing 7-hour return per symbol, recomputed every bar.
- **Main sleeve:** a symbol whose 7h return is below −3% gets 25% of
  equity (the per-symbol weight cap). Exit at +3.5% above the entry
  close, at −10% (stop), or after 36 bars, whichever comes first.
- **Mild sleeve (trade-count insurance):** the single deepest 7h dipper,
  when its 7h return is below −1.5% but not deep enough for the main
  sleeve, gets a small 5% probe, exited at +1.5%, −10%, or after 6 bars.
  (Fix session 2026-12-16: was +2% / 8 bars; the tighter exit and cap
  measured +$21 on grade-local, +$11 offline, with win rate up and
  trade counts unchanged in every sub-window.)
  In a quiet 72-bar window the main sleeve alone can fall close to the
  8-trade minimum, which would rank the entry below every
  guardrail-meeting entry. The probe keeps the bot trading through dead
  tape at a small size. A deeper probe trigger (−2%) scores ~$95 more on
  the full dev window but drops the quietest sub-window to 7 trades —
  below the minimum — so the −1.5% trigger stays.
- **Execution:** sells fill at the next open; buys in the same reply are
  capped by the cash on hand, since a sell's proceeds never fund a buy
  of the same reply. Slippage cap is wide open (10,000 bps), like the
  house baselines — the modelled fill is ~5 bps plus pool impact, so
  the cap never binds and no order is refused.

## Measured on the dev window (offline replay, same fill model)
Full 136-bar window: **+$859, 43 trades, max drawdown 3.9%**
(vs buy-and-hold −$844). On three fresh 72-bar sub-windows (the final
window's shape): +$662 / +$19 / +$185, each beating buy-and-hold
(−$661 / +$10 / −$285) with 24 / 13 / 19 trades, so the 8-trade minimum
bar is met with margin in every window. At 2x fees the full-window
score stays positive (verified with grade-local's cost sensitivity at
submit time).

## What did not work (tested and rejected)
- Hourly momentum rotation (top-1/2/3 by 1–6h return, rebalanced every
  1–3 bars): −$400 to −$1,900. Momentum does not persist at this horizon.
- 12h conviction-scaled rotation: positive but thinner, and only ~32
  trades with a thinner quiet-window margin.
- Trailing exits and "dip must be stabilising" entry filters: both cost
  hundreds of dollars versus the plain take-profit exit.
- Mean-reversion on 1–3h dips: catches falling knives (−$500 or worse).
- 5h and 12h dip horizons: worse than 7h (−$240 to +$305 vs +$859).

## What it does not do
No shorts, no leverage, no lookahead (every decision uses only bars
already delivered), no clock, no environment, no randomness, no network.
Deterministic: the same bars always produce the same orders.
