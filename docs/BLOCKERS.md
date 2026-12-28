# Competition blockers

| Item | Status | Required action |
|---|---|---|
| Authorized history | Open | Obtain the eight inputs listed in [MARKET_DATA_IMPORT.md](MARKET_DATA_IMPORT.md), including independent sessions and original action evidence. |
| Data validation | Open | Run the importer, examine the report, compare source samples and verify action completeness and usage rights. |
| Historical costs | Documented scenario | Review the assumptions in [EXECUTION_COSTS.md](EXECUTION_COSTS.md). Supply dated evidence or explicitly retain the documented reference scenario. Extend the schedule if the dates exceed its validity. |
| Git revision | Local freeze | See [FROZEN_REVISION.md](FROZEN_REVISION.md). No remote push was made. |
| Holdout | Open | After validation and freeze, register once, then execute once without tuning. Preserve the registry and outputs. |
| Submission evidence | Open | Generate historical reports and record the demo from validated data. |

Direct workspace requests to the NSE and Nifty historical pages failed DNS resolution.
The public report pages were inspected through web research. NSE's data policy requires
checking the applicable agreement. No entitlement was supplied, and no historical data
was downloaded or substituted.
