# Data-validity decisions

Review date: 1 December 2026. Scope: what the current research can support, not certification of source data.

| Issue | Evidence | Decision and research consequence |
|---|---|---|
| Hokkaido source units | Official GSI release 2025-008-C specifies cm | cm-to-m conversion supported |
| Hokkaido geodetic CRS | Downloaded TIFF tags contain no CRS; coordinates are geographic | EPSG:4326 remains an explicit assumption; geographic-looking coordinates do not establish a datum |
| Exact zero values | TIFF nodata is NaN; exact zeros are abundant; consulted release does not define their meaning | Original zero-as-missing policy remains unconfirmed. Development sensitivity quantified, not used to infer semantics |
| LOS direction/meaning | Original signed observations retained; release describes quasi-EW/UD signs separately | Do not transfer component sign descriptions to LOS without evidence; no vertical-subsidence interpretation |
| Coherence and masking | No coherence raster supplied in the Hokkaido release used | Availability is a processing/data mask proxy, not measured coherence or calibrated reliability |
| Hokkaido label target | GSI sampled inventory-point presence in approximately 250 m meshes | Zero means absence of sampled points, not guaranteed stable terrain; map scores retain mesh support |
| Independent label observations | GSI documents aerial and post-event LiDAR interpretation | Independent observation types supported; spatial mapping completeness remains a confounder; all test positives belong to the LiDAR subset |
| Historical deployment | Published processed radar and inventory releases postdate the event; DSM timing not fully established | Retrospective benchmark only; response latency is not demonstrated |
| Road exposure | January 2018 dated road geometry; no observed damage labels | Report intersected mapped-way length and inspection candidates, not damaged-road length or route safety |
| Kumamoto pair timing | Paper section 2.1 supports 15–29 April 2016 acquisitions | Acquisition dates supported; exact inventory event alignment remains unresolved |
| Kumamoto independence | Original NIED release mentions aerial photos, satellite and airborne SAR; later paper says aerial-only NIED mapping | Contradictory descriptions need source clarification; this alone is not proof of leakage |
| External test eligibility | CRS/zero semantics, alignment, independence and valid positive coverage unresolved | No external model inference; retain prospective gates |

Sources: [Hokkaido release](https://research-opendata.gsi.go.jp/tech_data/2025-008-C/download.html), [original Hokkaido paper](https://doi.org/10.1186/s40623-019-1042-6), [GSI inventory documentation](https://gisstar.gsi.go.jp/research_SGDAS/Inventory.html), [Kumamoto radar paper](https://doi.org/10.1093/gji/ggae435), [NIED original release](https://www.bosai.go.jp/mizu/dosha.html), [later inventory description](https://doi.org/10.1186/s40623-026-02415-w). Local evidence: radar_metadata_audit.json, external_validation_gate.json, source_evidence_review.md, validation_influence.json and the locked experiment outputs.

## Practical research priorities

The online source review has not supplied the missing raster encoding/datum documentation. Repeating the same searches or fitting more models will not establish it. Provider clarification is the direct next route; questions are drafted in radar_metadata_questions.md but no correspondence is authorized or sent. Until clarification is obtained, the single-event findings must remain conditional on these disclosed assumptions.

The most important unresolved methodological questions are the information carried by availability, inventory completeness and geographic transfer. Do not manufacture confidence by replacing measured results with simulated labels or choosing preprocessing from test performance. The existing negative graph result is retained.
