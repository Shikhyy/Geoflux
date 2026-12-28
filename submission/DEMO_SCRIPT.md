# GEOFLUX judge walkthrough (3 minutes)

Start with `python scripts/build_research_data.py`, then `python scripts/start_demo.py --data-dir data/inbox/research`. The UI shows Yahoo Finance, unofficial, and labels `^NSEI` as a price index, not TRI.

## 0:00–0:25 — Scope

This is daily, long-only TCS cash-equity simulation for NSE India. It places no orders. News, macro, globe and on-chain panels are separate context and do not alter the strategy score.

## 0:25–1:05 — Five factors

Open Decision Lab and name structural trend, short-term momentum, relative strength, India VIX regime and Gap-Weighted Close Pressure. Each has 20% weight and is bounded from -1 to +1. GWCP is an original hypothesis: gap size and volume weight whether the close sits near the high or low of the day. It is tested as a hypothesis, not presented as known alpha.

## 1:05–1:50 — Decision and risk

Show the five values, score, gates, signal date, next eligible session, action and reason. Signals use the close and can fill at the next open. Point to the equity curve and trade ledger with entry factor values. Risk rules include 0.5% planned risk, a 2×ATR20 stop, cash and volume caps, the 1% monthly entry lockout and the 8% close-based drawdown halt. Opening gaps can exceed planned risk.

## 1:50–2:35 — Results

Show the v1.1 development and validation table: +1.8180% with 10 trades in development; -1.3483% with 6 trades in validation. State that the one holdout run was -2.5943% with 6 trades and no winners. TCS buy-and-hold was -26.3933% and Yahoo `^NSEI` was +16.6834% over the holdout dates. The index is price-only and not TRI. Current reference costs were applied to all years, not historically reconstructed.

## 2:35–3:00 — Limits

Show the data status: source rights and TCS action reconciliation are unverified; the strict data validator says not competition-ready. Context panels with no configured providers show unavailable status instead of synthetic fixture values in this mode. No strategy tuning followed the holdout. The detailed report includes monthly, quarterly and yearly returns, factor ablations, cost reconciliation and development/validation slippage sensitivity.

The demo API and web root returned HTTP 200 with the current v1.1 research result. Browser automation was unavailable, so no screenshot or visual inspection is claimed.
