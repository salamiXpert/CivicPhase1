<!-- section: lead -->
{worst1} and {worst2} miss the leak repair target most often, and leak repairs are getting slightly worse over the year. In those two zones {worst_pct:.0f}% of leak complaints were not closed within the {allowed_hours:.0f} working hours allowed, against {rest_pct:.0f}% in the other zones. Across all zones the figure is {miss_pct:.0f}%, up from {first_miss:.0f}% in the first {half_months} months to {last_miss:.0f}% in the last {half_months}. The rise is in repairs finished late; the share never closed has stayed near {open_all:.0f}%.

<!-- section: found -->
## What we found

### {worst1} and {worst2} miss the target more often than any other zone

[[chart C1]]

In {worst1}, {w1_pct:.1f}% of {w1_n:,d} leak complaints missed the target; in {worst2}, {w2_pct:.1f}% of {w2_n:,d}. The next highest zone, {third}, is at {third_pct:.1f}%, and the other zones sit between {rest_min_pct:.1f}% and {rest_max_pct:.1f}%. The gap between these two zones and the rest is far larger than chance would produce.

[[chart C2]]

The two zones were above the rest in {months_worst_higher} of the {months} months, so this is not a single bad spell. Counting only repairs that were finished, {worst1} and {worst2} are still first and second ({w1_late_pct:.1f}% and {w2_late_pct:.1f}% closed late, against {rest_late_min:.1f}% to {rest_late_max:.1f}% elsewhere), so the ranking does not depend on how complaints that were never closed are treated.

### It is getting slightly worse because more repairs are finished late

[[chart C3]]

Repairs closed late rose from {first_late:.1f}% of leak complaints in the first {half_months} months to {last_late:.1f}% in the last {half_months}. That is {late_change:.1f} points more, with a likely range of {late_change_lo:.1f} to {late_change_hi:.1f}, which is unlikely to be chance. The share still open past the target did not move ({first_open:.1f}%, then {last_open:.1f}%). The overall miss rate rose {miss_change:.1f} points, but its likely range ({miss_change_lo:.1f} to {miss_change_hi:.1f}) includes no change, so that figure alone would not settle the question. Half of leak complaints were closed within {first_median:.1f} hours in the first {half_months} months and within {last_median:.1f} in the last; nine in ten were closed within {first_p90:.0f} hours, then {last_p90:.0f}.

{worst1} went from {w1_first:.1f}% to {w1_last:.1f}% and {worst2} from {w2_first:.1f}% to {w2_last:.1f}%. With so few complaints in each zone per half-year, those moves could be chance.

[[chart C4]]

Leak complaints per month rose from {first_n:,d} in {first_month_name} to {peak_n:,d} in {peak_month_name}, then fell to {last_n:,d} in {last_month_name}. More work may explain some of the slowdown, but {months} months cannot separate a busy season from a lasting change.

### About half of the misses are complaints that were never closed, and most are months old

[[chart C5]]

Of all {missed:,d} misses, {od_n:,d} ({open_share_of_misses:.0f}%) are leak complaints still open past their target. {od_pct_gt90:.0f}% of those were registered more than {age_cutoff_days} days before the files were exported on {as_of_date:%d %B %Y}, and the median is {od_median:.0f} days old. Many are probably repairs that were done but never closed in the register; the control room should confirm. If every one of them was in fact done, the miss rate would be {late_pct:.1f}% instead of {miss_pct:.1f}%.

<!-- section: sure -->
## How sure we are

- **Confident:** {worst1} and {worst2} are worse than the rest. The gap holds in {months_worst_higher} of {months} months and when only finished repairs are counted.
- **Fairly confident:** repairs finished late are rising. The rise is {late_change:.1f} points and its likely range ({late_change_lo:.1f} to {late_change_hi:.1f}) stays above zero.
- **Rests on one assumption:** every figure counts a repair as done when the register shows the complaint closed. Whether the clock should stop at closing or at the fitter's resolved step has not yet been agreed with the client.
- **Not tested:** whether old pipes explain {worst1} and {worst2}, because there is no network data. We also looked for burst mains: the largest number of leak complaints in one zone within {window_hours} hours was {largest_group}, so bursts are not what separates these zones.
- **Small gaps:** {unalloc_n:,d} leak complaints have no zone, {unalloc_pct:.1f}% of them missed the target, and they are shown separately. The zone that was split into two sub-zones during the year is counted as one so that months can be compared. Public holidays are not yet excluded, which slightly overstates misses.
- **October:** the last month has {last_n:,d} leak complaints against {prev_n:,d} in {prev_month_name}. If the October file is incomplete, its figures are weaker.

<!-- section: recs -->
## What we recommend

1. **Review leak repair in {worst1} and {worst2} first.** Ask the zone engineers and the control room why leaks wait longer there, starting from the {worst_missed:,d} complaints that missed the target. If these two zones matched the rest, about {excess_misses:.0f} fewer leak complaints would have missed the target, {excess_share:.0f}% of all misses. That is worth doing but is not enough on its own.
2. **Check and close the {od_n:,d} leak complaints still open past their target.** Ask each zone engineer to confirm which repairs were done, close those in the register, and report any that are a real backlog. These complaints are {open_share_of_misses:.0f}% of all misses, so this is the quickest way to make the figure trustworthy.
3. **Agree what counts as repaired, and record it when the work is done.** Settle with the client whether the clock stops when the register closes a complaint or when the fitter reports the work finished, and have the finish time recorded at that moment. Until then the rise in late repairs ({first_late:.1f}% to {last_late:.1f}%) cannot be tracked with confidence from month to month.

<!-- section: appendix -->
## Where every number comes from

Every number in this report comes from one of the stored queries below, run on the tables the dashboard reads. The values drawn in each chart come from the query named in its caption. Run `python -m civicpulse findings` to regenerate all of it. Data: leak complaints registered {data_from_name} to {data_to_name}, as exported {as_of_date:%d %B %Y}; data fingerprint {fingerprint}.

[[appendix_table]]

<!-- section: titles -->
C1: {worst1} and {worst2} missed the leak target in {worst_pct:.0f}% of cases, against {rest_pct:.0f}% in the other zones
C2: The two zones ran above the others in {months_worst_higher} of {months} months
C3: Repairs closed late rose from {first_late:.1f}% to {last_late:.1f}%; the share never closed stayed flat
C4: Leak complaints peaked at {peak_n:,d} in {peak_month_name}, up from {first_n:,d} in {first_month_name}
C5: {od_pct_gt90:.0f}% of the {od_n:,d} leak complaints still open past target were registered over {age_cutoff_days} days ago
