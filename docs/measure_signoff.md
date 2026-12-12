# Measure definitions for your agreement

**Kshipra Jal Seva Limited: Service Analytics Platform, Release 1.0**
For: Rekha Chouhan, Sunita Joshi, Mahesh Parmar. Copy: Ankit Verma.
Status: **DRAFT. Nothing below is agreed yet.** Please answer in Part B; your answers become part of the requirements.

## A. The measures, in plain words

Every number in the dashboard, the Monday report and the findings report is calculated one way,
from the definitions below. Billing complaints are left out of all of them.

| Measure | What it tells you | How we count it |
|---|---|---|
| **Complaints registered** | How many complaints came in | Each complaint counts once, in the month it was registered. Two entries with the same complaint number (for example phone and app) count once. Test entries do not count. |
| **Closed / still open** | How many have been dealt with | Closed means the register has a closing time. Open means it has none, at the time the files were exported. |
| **Time to close** (median and 90th percentile) | How long a complaint takes | Hours from registration to the closing time, closed complaints only. Median: half were closed faster. 90th percentile: nine in ten were closed within this time. |
| **Closed within the time allowed** | The figure the regulator asks for | Of the complaints that have a time allowed, the share closed within it. A complaint still open does not count as within time. |
| **Open at the end of the day** | The backlog | Registered on or before the day and not closed on or before it, with its age at that point. |

**Time allowed** is from the targets file you sent. Leakage, low pressure and meter fault count only
working hours (10:00 to 17:30, Monday to Saturday, public holidays excluded). The others count every hour.

| Complaint type | Time allowed | Clock |
|---|---|---|
| No water | 12 hours | every hour |
| Sewer overflow | 8 hours | every hour |
| Contaminated water | 24 hours | every hour |
| Leakage | 24 hours | working hours |
| Low pressure | 48 hours | working hours |
| Meter fault | 72 hours | working hours |
| Tanker request | none | n/a |

**Example.** A leak registered at 16:30 on Friday and closed at 11:00 on Saturday used 1 hour on
Friday plus 1 hour on Saturday, so 2 working hours: within the 24 allowed. The same leak closed on
Wednesday at 15:00 would have used about 28.5 working hours: over the 24 allowed.

## B. Questions we need you to answer

"Our assumption" is what the numbers use today. If you say yes, nothing changes. If you say no, tell us what to use instead.

| # | Question | Our assumption | Why it matters | Who | Yes / change to |
|---|---|---|---|---|---|
| 1 | **When does the clock stop:** when the fitter marks the complaint resolved, or when the register closes it? | The closing time in the register (CLOSE_DT). The "resolved" time in the files is always exactly 72 hours before it, so it looks calculated rather than recorded. The median time from registration to close is 15 to 16 hours in every month. | Changes every time-to-close and within-time figure. | RC, SJ | |
| 2 | Are the **time allowed and clock** in the table above right, in particular contaminated water on every-hour and no water at 12 hours? | Yes, as in the targets file. (The requirements list only sewer overflow and no water as every-hour.) | Changes within-time for those types. | SJ | |
| 3 | Did the **time allowed change** during the twelve months? | No. | If yes, earlier months need their own targets. | SJ | |
| 4 | Are **tanker requests** complaints? | Yes for counts, time to close and backlog. No time allowed, so left out of the within-time percentage. (1,203 in the files.) | Changes volume and backlog; within-time unchanged. | MP | |
| 5 | **Zone 7** appears as one zone up to 31 March 2026 and as 7A and 7B from 1 April. Should the twelve-month view treat 7A and 7B together as Zone 7? | Yes, combined for comparisons; the split can be shown on request. | Without combining, Zone 7 cannot be compared across the year. | RC, AV | |
| 6 | Is **"within time" measured against all complaints** that have a time allowed, including ones still open? | Yes, the same denominator as the regulator's return (registered). | The alternative (counting only complaints already closed) gives a higher percentage, because open complaints would drop out. | SJ | |
| 7 | **1,243 rows** are set aside and listed with a reason (102 test entries, 798 duplicate entries, 343 closed before they were opened). Is that how you want them treated? | Set aside, not corrected. Full list is in the data quality files. | The 343 may be a data entry problem worth fixing at source. | SJ, AV | |
| 8 | **September 2026 file:** its times run 5 hours 30 minutes earlier than every other month (most registrations show 03:30 instead of 09:00). Is it recorded in UTC? | Yes, shifted forward 5 hours 30 minutes and flagged on every row. | Without the shift, September times and working hours are wrong. | AV | |
| 9 | **When were the files exported?** | 30 November 2026, 09:14 (the latest time in the files). | "Still open" and "overdue" are measured to this moment. | AV | |
| 10 | About **2,783 complaints show no closing time**, around 10% of every month including November 2025. Are they really still open? | Yes, counted as open and overdue once past the time allowed. | A large share of the overdue and backlog figures. | MP | |
| 11 | **Public holiday list** (due 28 November). | Not received; no holidays excluded yet. | Slightly raises working-hour times in months with holidays. | SJ | |

## C. Agreement

| | For Kshipra Jal Seva Limited | For LogicVeda Technologies |
|---|---|---|
| Name | Rekha Chouhan | |
| Date | | |
| Signature | | |

Once agreed, the definitions are frozen for Release 1.0. A change after that goes through the one
change request the client may raise (BRD section 13).
