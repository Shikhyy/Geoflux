# Execution costs

`config/costs.yaml` is the current Zerodha resident individual online equity-delivery
reference, checked 2026-12-28. It is a snapshot, not a historical tariff. The reference
assumes a CDSL male primary holder, no dealer calls and no account-level maintenance fees.
The broker publishes zero delivery brokerage, 0.1% STT on each side, 0.015% buy-side
stamp duty, ₹10 per crore SEBI fee and 18% GST on brokerage, exchange and SEBI charges.
[Broker tariff](https://zerodha.com/charges/) and
[DP explanation](https://support.zerodha.com/category/account-opening/resident-individual/ri-charges/articles/what-do-dp-charges-mean)
state a gross ₹15.34 DP charge per scrip per sell day for this holder. The model charges it
once per exit, independently of share count. The strategy has at most one exit per session.
The gross DP amount already includes GST.

The [dated reference schedule](../config/costs_reference_2020.yaml) covers 2020-07-01
through 2026-12-28. It uses the first exchange-member volume slab before the uniform
rate. This is a documented scenario, **not exact historical contract-note billing**.
The first slab is an assumption about the broker's aggregate volume. The pre-2021
exchange rate and backcast broker DP, brokerage and incompletely dated statutory
components are assumptions. Check these against actual contract notes where available.
The [2015 brokerage announcement](https://zerodha.com/z-connect/general/zerodha-going-zero-brokerage)
supports the retail delivery waiver. The
[SEBI stamp FAQ](https://www.sebi.gov.in/sebi_data/faqfiles/jun-2020/1593534237938.pdf)
documents the July 2020 delivery rate. The
[SEBI fee schedule](https://www.sebi.gov.in/web/?file=https%3A%2F%2Fwww.sebi.gov.in%2Fsebi_data%2Fattachdocs%2Fjan-2026%2F1767852346757.pdf)
and [NSE STT circular](https://nsearchives.nseindia.com/content/circulars/FATAX63809.pdf)
support the later rates; earlier continuity is modeled where not separately evidenced.

Exchange changes follow NSE circulars
[46730](https://nsearchives.nseindia.com/content/circulars/FA46730.pdf),
[56129](https://nsearchives.nseindia.com/content/circulars/FA56129.pdf),
[61137](https://nsearchives.nseindia.com/content/circulars/FA61137.pdf),
[64232](https://nsearchives.nseindia.com/content/circulars/FA64232.pdf) and
[73061](https://nsearchives.nseindia.com/content/circulars/FA73061.pdf).
The last circular separates ₹306.99 exchange and ₹0.01 IPFT per crore from March 2026,
with unchanged combined outflow of ₹307. The model adds IPFT once and applies GST to
brokerage, exchange, IPFT and SEBI. Earlier IPFT is modeled separately from the cited
exchange rate; do not add it to a rate that already includes it.

Slippage is 5 basis points per side, an assumption. The sensitivity command also runs
configured 10/20 bps and 1.5×/2× fee stress scenarios on development or validation only.
The fee multipliers scale charges, including fixed DP, while keeping GST rate and
slippage unchanged. These are hypothetical stresses. No contract-note rounding, personal
tax, annual maintenance or order-specific charges are modeled. Set a new validity end and
supply dated evidence before extending the schedule. Historical runs require a bounded
schedule, source for every rate and review notes.
