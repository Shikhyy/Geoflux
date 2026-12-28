# Event intelligence

GDELT DOC results are article discoveries. The adapter preserves article URL, headline, publisher/domain and GDELT discovery time. Discovery time is not publication or event time.

Duplicate canonical URLs are removed. Conservative deterministic grouping uses normalized source URLs, close timestamps, headline overlap, and safeguards for changed numbers and negation. Each article remains in `cluster_sources`. A cluster is a candidate story and does not claim a confirmed event.

The current adapter does not geocode headlines. Location roles remain unknown unless input supplies a separately verified location. No random marker or inferred country is drawn. Explicit TCS or benchmark mentions create `mentions` edges with the headline as evidence. These edges describe text only, not market exposure or causality.

Full article text is not retained. Event links point to original publishers. The API returns a bounded discovery sample, not a continuously streamed archive.
