"""Polar Night SOL Hourly Sprint — two-tier dip buyer.

The final window is 72 fresh hourly bars (18–21 Dec), scored on net PnL,
and a prize needs a PnL above the house buy-and-hold baseline (equal-weight
all 7 symbols, held). The dev window (29 Oct – 3 Nov) is a downtrend:
buy-and-hold loses about -$844 on $10,000. Every always-invested design
tested loses money in flat or falling tape — hourly momentum chasing loses
hundreds, and short-cadence rebalancing whipsaws. The only family that
beats buy-and-hold on this data buys washouts and sells the bounce:
7-hour returns mean-revert at this horizon, swinging roughly -14% to +8%.

Design (see STRATEGY.md for the full reasoning):
  - Signal: trailing 7-hour return per symbol, recomputed every bar.
  - Main sleeve: a symbol whose 7h return is below -3% gets a 25% of
    equity position (the per-symbol weight cap). Sold at +3.5% above its
    entry close, at a -10% stop, or after 36 bars.
  - Mild sleeve (trade-count insurance): the single deepest 7h dipper,
    when its 7h return is below -1.5% but not deep enough for the main
    sleeve, gets a small 5% probe, sold at +1.5%, at a -10% stop, or after
    6 bars. In a quiet 72-bar window the main sleeve alone can fall
    close to the 8-trade minimum; the probe keeps the bot trading
    through dead tape at a small size.
  - No shorts, no leverage, no lookahead (every decision uses only bars
    already delivered), no clock, no environment, no randomness, no
    network. Deterministic: the same bars always produce the same
    orders. A sell's proceeds never fund a buy of the same reply: buys
    are capped by the cash on hand when the reply is built.

Protocol: agent-fun/bars-replay/v1, spoken through the kit's Python shim
(vendor/makefun_bars.py, copied unchanged from the kit's sdk/).
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

HORIZON = 7              # bars of trailing return used for the dip read
MAIN_TRIGGER = 0.03      # 7h return below this opens a main position
MAIN_EXIT = 0.035        # sell a main position this far above entry
MAIN_HOLD_MAX = 36       # bars before a main position is closed regardless
MAIN_FRACTION = 0.25     # main position size, fraction of equity (weight cap)
PROBE_TRIGGER = 0.015    # 7h return below this opens a probe (deepest only)
PROBE_EXIT = 0.015        # sell a probe this far above entry; 1.5% (not 2%)
                         # because the 6-bar cap (below) already bounds how
                         # long a probe can sit, so taking the bounce early
                         # beats waiting for +2%: measured +$11 on the full
                         # dev window vs the 2% exit, with the quiet
                         # sub-windows still positive and above buy-and-hold
                         # (the fee line ~$1.65/trade still leaves a real
                         # margin on a 5%-of-equity probe's +1.5% gross)
PROBE_HOLD_MAX = 6       # bars before a probe is closed regardless; 6 (not 8)
                         # because probes that have not bounced within 6 bars
                         # keep drifting down on this window — cutting them
                         # earlier measured +$5 on the full dev window vs the
                         # 8-bar cap, with trade counts unchanged in every
                         # sub-window (the 8-trade minimum stays met)
PROBE_FRACTION = 0.05    # probe size, fraction of equity
STOP = 0.10              # sell any position this far below its entry close
MAX_SLIPPAGE_BPS = 10_000  # wide open, like the house baselines: the modelled
                           # fill is only ~5 bps slippage plus pool impact,
                           # so the cap never binds and no order is refused
MIN_NOTIONAL = 1_000_000  # ignore buys smaller than 1 USDC

# Closes seen so far, per symbol, indexed by batch seq.
history = {}
# Open positions: symbol -> {"bar": seq, "close": entry close, "tier": "main"|"probe"}.
book = {}


def trailing(symbol, bars_back, seq):
    """Trailing return over bars_back bars ending at seq, or None."""
    hist = history.get(symbol)
    if hist is None or seq < bars_back:
        return None
    now = hist.get(seq)
    then = hist.get(seq - bars_back)
    if now is None or then is None or then == 0:
        return None
    return now / then - 1.0


def buy(state, symbol, target_value, cash_left):
    """A buy order for target_value of a symbol, capped by cash on hand
    and the per-symbol weight room. Returns (order, notional) or (None, 0)."""
    room = state.weight_room(symbol)
    notional = min(target_value, room, cash_left)
    if notional < MIN_NOTIONAL:
        return None, 0
    return (
        {
            "side": "buy",
            "symbol": symbol,
            "notional_quote_units": notional,
            "max_slippage_bps": MAX_SLIPPAGE_BPS,
        },
        notional,
    )


def on_batch(state, batch):
    seq = state.seq
    for symbol in state.symbols:
        history.setdefault(symbol, {})[seq] = state.close(symbol)

    if state.warming_up:
        return []

    # Trailing 7h returns for every symbol with enough history.
    dips = {}
    for symbol in state.symbols:
        r = trailing(symbol, HORIZON, seq)
        if r is not None:
            dips[symbol] = r
    if not dips:
        return []

    # The probe goes to the single deepest dipper only.
    deepest = min(dips.items(), key=lambda kv: (kv[1], kv[0]))[0]

    orders = []
    cash_left = state.cash
    equity = state.equity
    for symbol in sorted(dips):
        drop = dips[symbol]
        holding = state.positions.get(symbol)
        if holding is None or holding.qty <= 0:
            if drop < -MAIN_TRIGGER:
                order, spent = buy(state, symbol, int(equity * MAIN_FRACTION), cash_left)
                if order is not None:
                    orders.append(order)
                    cash_left -= spent
                    book[symbol] = {"bar": seq, "close": state.close(symbol), "tier": "main"}
            elif drop < -PROBE_TRIGGER and symbol == deepest:
                order, spent = buy(state, symbol, int(equity * PROBE_FRACTION), cash_left)
                if order is not None:
                    orders.append(order)
                    cash_left -= spent
                    book[symbol] = {"bar": seq, "close": state.close(symbol), "tier": "probe"}
            continue

        entry = book.get(symbol)
        if entry is None:
            # A position with no recorded entry (should not happen): treat
            # the current close as its entry so the exit rules still apply.
            book[symbol] = {"bar": seq, "close": state.close(symbol), "tier": "main"}
            continue
        if entry["tier"] == "main":
            take_profit, hold_max = MAIN_EXIT, MAIN_HOLD_MAX
        else:
            take_profit, hold_max = PROBE_EXIT, PROBE_HOLD_MAX
        move = state.close(symbol) / entry["close"] - 1.0
        if move >= take_profit or move <= -STOP or (seq - entry["bar"]) >= hold_max:
            orders.append(
                {
                    "side": "sell",
                    "symbol": symbol,
                    "qty": holding.qty,
                    "max_slippage_bps": MAX_SLIPPAGE_BPS,
                }
            )
            book.pop(symbol, None)

    return orders


def on_done(state, done):
    pnl = (state.equity - int(state.hello["capital"]["quote_units"])) / 1_000_000
    print(
        f"done: batches={state.seq + 1} equity={state.equity} net_pnl_usd={pnl:.2f}",
        file=sys.stderr,
    )


makefun_bars.run(on_batch, on_done=on_done)
