# Replay eval

Snapshot: 40 NYC 311 requests (community boards 01–03 Manhattan, 15–17 Jan 2024) and the synthetic work-order export generated from them. Replay instant: 2024-01-16 16:00 America/New_York. 24 of the requests had already been created.

| Measure | Value |
| --- | --- |
| Cases scored | 24 |
| Precision | 1.0000 |
| Recall | 0.8462 |
| True positives | 11 |
| False positives | 0 |
| False negatives | 2 |
| True negatives | 11 |

The two misses are reference-number rows whose complaint type was deliberately changed to `Other`. The matcher stores `type_conflict` and does not accept them. One further generated work order opens after 16:00, so it is not expected yet and is not counted as a miss.

At that instant the dashboard raises 2 breach alerts (one already past its target, one with 7.4 hours of lead time) and 1 complaint spike (Street Light Condition: 4 in six hours after 0 in the previous six). Marking Citi Bike stale adds the freshness alert. Fixture-provider cost for the briefing is $0.
