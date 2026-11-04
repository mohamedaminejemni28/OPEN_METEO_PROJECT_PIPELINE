# Daily coverage model

`daily_average` now includes observation_count, valid_temperature_count,
hours_with_readings, six_hour_periods_with_readings, coverage_percentage,
is_finished_day, is_complete_day, use_for_comparison, and coverage_status.
Existing averages and city/date columns are preserved.

Initial eligibility rule: a finished local day, at least 80% of the 24 local
clock hours represented by non-null temperatures (20 hours), and readings in
all four periods: 00-05, 06-11, 12-17, 18-23. Adjust the 80% threshold in daily_average.sql. This is a project rule, not an API standard.

A view keeps the day-finished flag current when queried. Observation timestamps
are deduplicated. A high reading count alone does not establish coverage.
Coverage measures occupied local clock-hour labels; it is not a percentage of
expected API observations. A repeated DST hour counts once and a skipped hour
remains absent. Existing raw local timestamps cannot distinguish repeated DST
timestamps. Days with zero observations are absent (a calendar spine would be
needed to display them). Averages summarize collected readings and can still
be biased by uneven sampling.

For daily comparisons, check both days are eligible AND exactly one day apart.
Do not compare across missing dates. Add new cities to the timezone mapping.

Run: dbt build --select daily_average
Inspect: select city, date, observation_count, hours_with_readings,
coverage_percentage, avg_temperature, coverage_status, use_for_comparison
from daily_average order by city, date;

