# Draft data-access requests

These messages are prepared for the project owner to review and send. **No email has been sent.** The official Dumroo hackathon page does not publish a data-request email address; use the organizer address in the registration/invitation email or the official event contact path. NSE lists `marketdata@nse.co.in` for data subscription inquiries. NSE Indices lists `indices@nse.co.in` and its contact form.

## 1. Dumroo organizers

**To:** Organizer contact from the registration or kickoff email  
**Subject:** Request for approved historical-data access and permitted evidence for Dumroo Problem 1

Hello Dumroo team,

I am building GEOFLUX for Dumroo Problem 1, the five-factor trading decision system. The strategy is a daily, long-only simulation of TCS equity on NSE India. It does not place orders or handle money.

The evaluation requires historical TCS OHLCV, NIFTY 50 TRI, India VIX, an independent NSE session calendar, and TCS split/bonus/dividend evidence. I have not found authorized source files in the project workspace. Could you please confirm whether Dumroo can provide an approved dataset or a written permission path for a non-commercial hackathon submission?

Please clarify whether the permission would cover: (1) local research and backtesting; (2) displaying selected source values or derived metrics in a judge demo; (3) including screenshots or a recording in the submission; and (4) publishing source code and derived results in a public repository. I can keep raw files private and provide hashes/manifests if that is required. Please also specify the permitted date range, required attribution, retention/deletion rules, and whether the same files may be provided to judges for reproduction.

If Dumroo does not provide data, please identify the accepted licensed or official source and whether there is a hackathon-specific permission arrangement with NSE/NSE Indices.

Thank you,

[Name]  
[Dumroo registration email / participant ID]

## 2. NSE Data & Analytics Limited

**To:** `marketdata@nse.co.in`  
**Subject:** Hackathon research request: TCS EQ and India VIX daily history, calendar, and display rights

Hello NSE Data & Analytics team,

I am preparing GEOFLUX, a non-commercial student/hackathon research submission for Dumroo Problem 1. It is a local, simulation-only daily strategy for TCS cash equity on NSE; it will not place orders, redistribute raw data, or offer a paid data service.

Could you advise whether an approved non-commercial research/hackathon dataset or permission route is available for **2020-07-01 through the latest completed session** for:

1. TCS cash-equity daily OHLCV, NSE series EQ, with the instrument identifier/ISIN confirmed by NSE;
2. India VIX daily historical index observations; and
3. An authoritative NSE trading-session calendar including special sessions and holidays.

For TCS, please identify whether the export is raw or split/bonus-adjusted, the volume basis, corporate-action/dividend fields or authoritative action records, the exact report names/formats, and a way to reconcile the complete action history. Please also clarify whether rights permit local backtesting, showing derived metrics and selected values to Dumroo judges, a recorded demo, and publication of the code/results. Raw files can remain private. If a paid subscription is required, please send the applicable quote, terms, attribution, and permitted-use details for this scope.

I will retain the source files, retrieval timestamps, and SHA-256 fingerprints and will not describe a dataset as authorized until the applicable written terms support that use.

Thank you,

[Name]  
[Organization or student affiliation, if applicable]  
[Contact email]

## 3. NSE Indices Limited

**To:** `indices@nse.co.in` (or submit through the [official contact form](https://www.niftyindices.com/contact-us))  
**Subject:** NIFTY 50 TRI historical export and hackathon research/display permission

Hello NSE Indices team,

I am preparing GEOFLUX for Dumroo Problem 1, a non-commercial hackathon project. Its frozen TCS/NSE daily strategy uses the **NIFTY 50 Total Returns Index (TRI)** as its relative-strength benchmark. I will not substitute the NIFTY 50 price index.

Could you confirm the authorized way to obtain daily **NIFTY 50 Total Returns Index Values** from **2020-07-01 through the latest completed session**, including the exact CSV field/index identity and date convention? Please also clarify the terms for local research/backtesting, displaying derived comparison metrics or limited values to hackathon judges, a demo recording, and publishing code/results publicly. Raw source files can remain private. If a data subscription or written research permission is required, please provide the applicable steps, pricing, attribution, and use restrictions.

The TCS strategy is a simulation only. I will preserve the export, source URL, retrieval time, and SHA-256 fingerprint, and will not claim official authorization without your confirmation of the permitted scope.

Thank you,

[Name]  
[Organization or student affiliation, if applicable]  
[Contact email]

## Official references

- [Dumroo hackathon page](https://dumroo.ai/hackathon/) — the page describes the competition and says results are emailed after review, but does not provide a public data-request mailbox.
- [NSE Data and Info Vending](https://betanseapi.nseindia.com/static/nse-data-and-analytics/data-information-vending) — official market-data products and subscription inquiry.
- [NSE paid EOD/historical data page](https://betanseapi.nseindia.com/static/market-data/eod-historical-data-subscription) — lists `marketdata@nse.co.in` for further information.
- [NIFTY Indices historical data](https://www.niftyindices.com/reports/historical-data) — select the separate Total Returns Index Values export and exactly NIFTY 50.
- [NSE Indices contact page](https://www.niftyindices.com/contact-us) — lists `indices@nseids.co.in`; the NIFTY site also lists `indices@nse.co.in` as its general contact.
