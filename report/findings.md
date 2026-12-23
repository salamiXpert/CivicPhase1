# Leak repairs: which zones miss the target, and is it getting worse?

Zone 4 and Zone 9 miss the leak repair target most often, and leak repairs are getting slightly worse over the year. In those two zones 26% of leak complaints were not closed within the 24 working hours allowed, against 18% in the other zones. Across all zones the figure is 20%, up from 19% in the first 6 months to 20% in the last 6. The rise is in repairs finished late; the share never closed has stayed near 10%.

## What we found

### Zone 4 and Zone 9 miss the target more often than any other zone

![Zone 4 and Zone 9 missed the leak target in 26% of cases, against 18% in the other zones](charts/C1.png)

*Source: Q01_leakage_by_zone.sql (data in findings/chart_data/C1_Q01.json).*

In Zone 4, 26.6% of 1,061 leak complaints missed the target; in Zone 9, 26.0% of 497. The next highest zone, Zone 10, is at 19.8%, and the other zones sit between 16.9% and 19.8%. The gap between these two zones and the rest is far larger than chance would produce.

![The two zones ran above the others in 11 of 12 months](charts/C2.png)

*Source: Q06_worst_vs_rest_by_month.sql (data in findings/chart_data/C2_Q06.json).*

The two zones were above the rest in 11 of the 12 months, so this is not a single bad spell. Counting only repairs that were finished, Zone 4 and Zone 9 are still first and second (17.2% and 14.5% closed late, against 6.9% to 9.7% elsewhere), so the ranking does not depend on how complaints that were never closed are treated.

### It is getting slightly worse because more repairs are finished late

![Repairs closed late rose from 8.7% to 10.2%; the share never closed stayed flat](charts/C3.png)

*Source: Q03_leakage_by_month.sql and Q04_leakage_halves.sql (data in findings/chart_data/C3_Q03.json and C3h_Q04.json).*

Repairs closed late rose from 8.7% of leak complaints in the first 6 months to 10.2% in the last 6. That is 1.6 points more, with a likely range of 0.3 to 2.8, which is unlikely to be chance. The share still open past the target did not move (10.3%, then 10.1%). The overall miss rate rose 1.4 points, but its likely range (-0.3 to 3.1) includes no change, so that figure alone would not settle the question. Half of leak complaints were closed within 20.5 hours in the first 6 months and within 21.4 in the last; nine in ten were closed within 89 hours, then 96.

Zone 4 went from 23.4% to 28.5% and Zone 9 from 24.2% to 27.0%. With so few complaints in each zone per half-year, those moves could be chance.

![Leak complaints peaked at 1,103 in August 2026, up from 601 in November 2025](charts/C4.png)

*Source: Q03_leakage_by_month.sql (data in findings/chart_data/C4_Q03.json).*

Leak complaints per month rose from 601 in November 2025 to 1,103 in August 2026, then fell to 684 in October 2026. More work may explain some of the slowdown, but 12 months cannot separate a busy season from a lasting change.

### About half of the misses are complaints that were never closed, and most are months old

![82% of the 923 leak complaints still open past target were registered over 90 days ago](charts/C5.png)

*Source: Q08_open_overdue_age.sql (data in findings/chart_data/C5_Q08.json).*

Of all 1,791 misses, 923 (52%) are leak complaints still open past their target. 82% of those were registered more than 90 days before the files were exported on 30 November 2026, and the median is 180 days old. Many are probably repairs that were done but never closed in the register; the control room should confirm. If every one of them was in fact done, the miss rate would be 9.6% instead of 19.8%.

## How sure we are

- **Confident:** Zone 4 and Zone 9 are worse than the rest. The gap holds in 11 of 12 months and when only finished repairs are counted.
- **Fairly confident:** repairs finished late are rising. The rise is 1.6 points and its likely range (0.3 to 2.8) stays above zero.
- **Rests on one assumption:** every figure counts a repair as done when the register shows the complaint closed. Whether the clock should stop at closing or at the fitter's resolved step has not yet been agreed with the client.
- **Not tested:** whether old pipes explain Zone 4 and Zone 9, because there is no network data. We also looked for burst mains: the largest number of leak complaints in one zone within 6 hours was 9, so bursts are not what separates these zones.
- **Small gaps:** 371 leak complaints have no zone, 19.4% of them missed the target, and they are shown separately. The zone that was split into two sub-zones during the year is counted as one so that months can be compared. Public holidays are not yet excluded, which slightly overstates misses.
- **October:** the last month has 684 leak complaints against 1,001 in September 2026. If the October file is incomplete, its figures are weaker.

## What we recommend

1. **Review leak repair in Zone 4 and Zone 9 first.** Ask the zone engineers and the control room why leaks wait longer there, starting from the 411 complaints that missed the target. If these two zones matched the rest, about 124 fewer leak complaints would have missed the target, 7% of all misses. That is worth doing but is not enough on its own.
2. **Check and close the 923 leak complaints still open past their target.** Ask each zone engineer to confirm which repairs were done, close those in the register, and report any that are a real backlog. These complaints are 52% of all misses, so this is the quickest way to make the figure trustworthy.
3. **Agree what counts as repaired, and record it when the work is done.** Settle with the client whether the clock stops when the register closes a complaint or when the fitter reports the work finished, and have the finish time recorded at that moment. Until then the rise in late repairs (8.7% to 10.2%) cannot be tracked with confidence from month to month.

## Where every number comes from

Every number in this report comes from one of the stored queries below, run on the tables the dashboard reads. The values drawn in each chart come from the query named in its caption. Run `python -m civicpulse findings` to regenerate all of it. Data: leak complaints registered November 2025 to October 2026, as exported 30 November 2026; data fingerprint 260fb511c125.

| Number as shown | What it is | Stored query | Dashboard |
|---|---|---|---|
| Zone 4 | Zone with the highest leak miss rate | Q01_leakage_by_zone.sql | Complaint type = Leakage |
| Zone 9 | Zone with the second highest leak miss rate | Q01_leakage_by_zone.sql | Complaint type = Leakage |
| 26 | Miss rate in the two worst zones together | Q02_leakage_overall.sql | - |
| 24 | Working hours allowed to close a leak complaint (targets file) | Q02_leakage_overall.sql | - |
| 18 | Miss rate in all other leak complaints | Q02_leakage_overall.sql | - |
| 20 | Share of all leak complaints that missed the target | Q02_leakage_overall.sql | Complaint type = Leakage: 100 minus Closed within time allowed |
| 19 | Miss rate, first six months | Q04_leakage_halves.sql | - |
| 6 | Months in each half of the year | Q04_leakage_halves.sql | - |
| 20 | Miss rate, last six months | Q04_leakage_halves.sql | - |
| 10 | Share of all leak complaints still open past the target | Q02_leakage_overall.sql | - |
| 26.6 | Share of leak complaints in Zone 4 that missed the target | Q01_leakage_by_zone.sql | Complaint type = Leakage, Zone = Zone 4: 100 minus Within time allowed |
| 1,061 | Leak complaints in Zone 4 | Q01_leakage_by_zone.sql | Complaint type = Leakage, Zone = Zone 4: Registered |
| 26.0 | Share of leak complaints in Zone 9 that missed the target | Q01_leakage_by_zone.sql | Complaint type = Leakage, Zone = Zone 9: 100 minus Within time allowed |
| 497 | Leak complaints in Zone 9 | Q01_leakage_by_zone.sql | Complaint type = Leakage, Zone = Zone 9: Registered |
| Zone 10 | The zone with the next highest miss rate | Q01_leakage_by_zone.sql | - |
| 19.8 | Miss rate in that zone | Q01_leakage_by_zone.sql | - |
| 16.9 | Lowest miss rate among the other zones | Q02_leakage_overall.sql | - |
| 19.8 | Highest miss rate among the other zones | Q02_leakage_overall.sql | - |
| 11 | Months in which the two worst zones were above the rest | Q07_worst_vs_rest_summary.sql | - |
| 12 | Months of data | Q07_worst_vs_rest_summary.sql | - |
| 17.2 | Share of leak complaints in Zone 4 closed late | Q01_leakage_by_zone.sql | - |
| 14.5 | Share of leak complaints in Zone 9 closed late | Q01_leakage_by_zone.sql | - |
| 6.9 | Lowest closed-late share among the other zones | Q01_leakage_by_zone.sql | - |
| 9.7 | Highest closed-late share among the other zones | Q01_leakage_by_zone.sql | - |
| 8.7 | Share closed late, first six months | Q04_leakage_halves.sql | - |
| 10.2 | Share closed late, last six months | Q04_leakage_halves.sql | - |
| 1.6 | Change in late share, points | Q05_leakage_halves_change.sql | - |
| 0.3 | Low end of the likely range of that change | Q05_leakage_halves_change.sql | - |
| 2.8 | High end of the likely range of that change | Q05_leakage_halves_change.sql | - |
| 10.3 | Share still open past target, first six months | Q04_leakage_halves.sql | - |
| 10.1 | Share still open past target, last six months | Q04_leakage_halves.sql | - |
| 1.4 | Change in miss share, points | Q05_leakage_halves_change.sql | - |
| -0.3 | Low end of the likely range of that change | Q05_leakage_halves_change.sql | - |
| 3.1 | High end of the likely range of that change | Q05_leakage_halves_change.sql | - |
| 20.5 | Median hours to close, first six months | Q04_leakage_halves.sql | - |
| 21.4 | Median hours to close, last six months | Q04_leakage_halves.sql | - |
| 89 | 90th percentile hours to close, first six months | Q04_leakage_halves.sql | - |
| 96 | 90th percentile hours to close, last six months | Q04_leakage_halves.sql | - |
| 23.4 | Miss rate in Zone 4, first six months | Q10_worst_zones_halves.sql | - |
| 28.5 | Miss rate in Zone 4, last six months | Q10_worst_zones_halves.sql | - |
| 24.2 | Miss rate in Zone 9, first six months | Q10_worst_zones_halves.sql | - |
| 27.0 | Miss rate in Zone 9, last six months | Q10_worst_zones_halves.sql | - |
| 601 | Leak complaints in the first month | Q03_leakage_by_month.sql | Complaint type = Leakage: Registered, date range = that month |
| November 2025 | First month | Q03_leakage_by_month.sql | - |
| 1,103 | Leak complaints in the busiest month | Q03_leakage_by_month.sql | Complaint type = Leakage: Registered, date range = that month |
| August 2026 | Busiest month | Q03_leakage_by_month.sql | - |
| 684 | Leak complaints in the last month | Q03_leakage_by_month.sql | Complaint type = Leakage: Registered, date range = that month |
| October 2026 | Last month | Q03_leakage_by_month.sql | - |
| 1,791 | Leak complaints that missed the target | Q02_leakage_overall.sql | - |
| 923 | Leak complaints still open past the target | Q09_open_overdue_summary.sql | - |
| 52 | Share of all misses that are still-open complaints | Q02_leakage_overall.sql | - |
| 82 | Share of them older than the cutoff | Q09_open_overdue_summary.sql | - |
| 90 | Age cutoff in days | Q09_open_overdue_summary.sql | - |
| 30 November 2026 | When the register was exported (latest time in the files) | Q09_open_overdue_summary.sql | - |
| 180 | Median age in days of those complaints | Q09_open_overdue_summary.sql | - |
| 9.6 | Share of all leak complaints closed late | Q02_leakage_overall.sql | - |
| 19.8 | Share of all leak complaints that missed the target | Q02_leakage_overall.sql | Complaint type = Leakage: 100 minus Closed within time allowed |
| 6 | Window in hours | Q11_largest_burst.sql | - |
| 9 | Most leak complaints in one zone within the window | Q11_largest_burst.sql | - |
| 371 | Leak complaints with no zone | Q01_leakage_by_zone.sql | - |
| 19.4 | Miss rate among leak complaints with no zone | Q01_leakage_by_zone.sql | - |
| 1,001 | Leak complaints in the month before the last | Q03_leakage_by_month.sql | Complaint type = Leakage: Registered, date range = that month |
| September 2026 | Month before the last | Q03_leakage_by_month.sql | - |
| 411 | Leak complaints that missed the target in the two worst zones | Q02_leakage_overall.sql | - |
| 124 | Misses in the two worst zones above what the other zones' rate would give | Q02_leakage_overall.sql | - |
| 7 | That excess as a share of all misses | Q02_leakage_overall.sql | - |
| November 2025 | First month of data | Q03_leakage_by_month.sql | - |
| October 2026 | Last month of data | Q03_leakage_by_month.sql | - |
| 260fb511c125 | Short hash of the twelve raw files as loaded | - | - |
