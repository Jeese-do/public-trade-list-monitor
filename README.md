# Public trade list monitor

Checks the [DHS UFLPA Entity List](https://www.dhs.gov/uflpa-entity-list) and [CBP Withhold Release Orders and Findings](https://www.cbp.gov/document/stats/withhold-release-orders-findings). Uses Python standard library only.

The workflow checks both sources twice daily. Only a pair that passes the structural checks is published. The timestamp in snapshot.json is the retrieval time in UTC Unix seconds. The payloads contain a base64-encoded extract of the three DHS tables and the CBP CSV, with SHA-256 digests. Treat the table markup as data, never as executable HTML.

Unofficial. Always verify decisions against the original sources, including geographic and merchandise restrictions. A stale snapshot does not imply an unchanged source.
