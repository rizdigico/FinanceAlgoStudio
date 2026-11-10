**Clock check: the US-data spike sits at 08:30 New York time whether or not London is 4h or 5h ahead**

If vendor timestamps followed a fixed UTC offset the spike would move one hour against the New York clock in the offset-4h weeks.

| days | n_days | rel_share_NY_08:30 | rel_share_NY_09:30 | rel_share_NY_07:30 | ratio_0830_over_0930 |
|---|---|---|---|---|---|
| NY-London offset 5h (usual) | 1,630 | 3.41 | 3.12 | 1.00 | 1.09 |
| offset 4h (US on summer time, UK not) | 119 | 2.59 | 3.04 | 0.985 | 0.852 |
