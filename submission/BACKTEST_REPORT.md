# Backtest evidence

**Status — no empirical evaluation available.** Authorized historical TCS, NIFTY 50 TRI,
India VIX and corporate-action inputs have not been supplied. Synthetic runs are excluded
from competition results.

| Required evidence | Historical result |
|---|---|
| Monthly, quarterly and yearly net profit | Unavailable |
| Win rate and trade count | Unavailable |
| Maximum daily-close drawdown | Unavailable |
| Monthly target achievement | Unavailable |
| Largest realized loss | Unavailable |
| Total transaction costs and reconciliation | Unavailable |
| TCS buy-and-hold and NIFTY 50 TRI comparison | Unavailable |
| Five-factor ablation and cost sensitivity | Unavailable |
| Final chronological holdout | Not registered or evaluated |

## Produce the evidence

Follow [the import guide](../docs/MARKET_DATA_IMPORT.md) and review
[the cost reference](../docs/EXECUTION_COSTS.md). Freeze the commit and configuration
before registration. From the repository root with the Python package installed

```bash
python3 -m geoflux_engine.cli validate --data-dir data/inbox/tcs_nse
python3 -m geoflux_engine.cli backtest --data-dir data/inbox/tcs_nse --split development --cost-config config/costs_reference_2020.yaml --out reports/development
python3 -m geoflux_engine.cli backtest --data-dir data/inbox/tcs_nse --split validation --cost-config config/costs_reference_2020.yaml --out reports/validation
python3 -m geoflux_engine.cli ablate --data-dir data/inbox/tcs_nse --split validation --cost-config config/costs_reference_2020.yaml
python3 -m geoflux_engine.cli sensitivity --data-dir data/inbox/tcs_nse --split validation --cost-config config/costs_reference_2020.yaml
```

Only after review of the data, costs, development and validation outputs, register and
run the frozen holdout once with the same registry and inputs

```bash
python3 -m geoflux_engine.cli register-holdout --data-dir data/inbox/tcs_nse --cost-config config/costs_reference_2020.yaml
python3 -m geoflux_engine.cli backtest --data-dir data/inbox/tcs_nse --split holdout --cost-config config/costs_reference_2020.yaml --out reports/final
```

The commands write metrics, equity, trades, decisions, execution events and a hashed run
manifest. Preserve these files and the registry locally. Populate this report from the
actual output after the run. Never re-register or tune against a consumed holdout.
