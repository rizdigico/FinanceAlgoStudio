**Hours where a constant 3 bps spread is likely misleading (activity proxies; real spread is not observed in mid data)**

Quote tick counts are an activity proxy: a thin hour usually carries a wider real spread. var_ratio_1h_over_1m below 1 means 1-minute returns reverse inside the hour (noise / stale quotes).

| ny_hour | minutes | ticks_per_min_median | median_1m_range_bps | flat_minute_share | ticks_vs_overall_median | range_1m_over_3bp_spread | var_ratio_1h_over_1m | mean_abs_1h_bps | abs1h_over_4bp | flags |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 | 104,865 | 53.0 | 1.18 | 0.002 | 0.541 | 0.393 | 0.815 | 7.08 | 1.77 | thin quotes: real spread likely wider than modelled 3 bps; median 1m range below the modelled spread |
| 1 | 104,903 | 74.0 | 1.62 | 7.0e-04 | 0.755 | 0.541 | 0.951 | 9.39 | 2.35 | median 1m range below the modelled spread |
| 2 | 104,924 | 113 | 2.23 | 1.1e-04 | 1.15 | 0.742 | 1.02 | 11.9 | 2.98 | median 1m range below the modelled spread |
| 3 | 104,938 | 130 | 2.43 | 3.8e-05 | 1.33 | 0.811 | 0.949 | 13.0 | 3.26 | median 1m range below the modelled spread |
| 4 | 104,930 | 112 | 2.09 | 1.3e-04 | 1.14 | 0.697 | 0.774 | 10.4 | 2.60 | median 1m range below the modelled spread |
| 5 | 104,936 | 100 | 1.94 | 1.6e-04 | 1.02 | 0.646 | 0.746 | 9.78 | 2.45 | median 1m range below the modelled spread |
| 6 | 104,931 | 92.0 | 1.83 | 2.6e-04 | 0.939 | 0.609 | 0.945 | 9.60 | 2.40 | median 1m range below the modelled spread |
| 7 | 104,932 | 109 | 2.14 | 5.7e-05 | 1.11 | 0.712 | 0.835 | 11.6 | 2.90 | median 1m range below the modelled spread |
| 8 | 104,787 | 187 | 3.68 | 0.000 | 1.91 | 1.23 | 0.997 | 21.8 | 5.45 |  |
| 9 | 104,902 | 222 | 4.09 | 9.5e-06 | 2.27 | 1.36 | 1.01 | 21.3 | 5.33 |  |
| 10 | 104,936 | 224 | 3.89 | 9.5e-06 | 2.29 | 1.30 | 0.967 | 19.6 | 4.91 |  |
| 11 | 104,923 | 174 | 2.99 | 1.9e-05 | 1.78 | 0.998 | 0.862 | 14.5 | 3.62 | median 1m range below the modelled spread |
| 12 | 104,939 | 127 | 2.34 | 2.9e-05 | 1.30 | 0.780 | 0.846 | 11.7 | 2.93 | median 1m range below the modelled spread |
| 13 | 104,937 | 118 | 2.22 | 1.0e-04 | 1.20 | 0.740 | 0.793 | 11.3 | 2.81 | median 1m range below the modelled spread |
| 14 | 104,933 | 98.0 | 1.87 | 2.5e-04 | 1.00 | 0.623 | 0.945 | 11.4 | 2.85 | median 1m range below the modelled spread |
| 15 | 104,930 | 92.0 | 1.73 | 3.5e-04 | 0.939 | 0.577 | 0.834 | 10.1 | 2.52 | median 1m range below the modelled spread |
| 16 | 104,380 | 32.0 | 1.06 | 0.009 | 0.327 | 0.352 | 0.762 | 6.80 | 1.70 | thin quotes: real spread likely wider than modelled 3 bps; median 1m range below the modelled spread |
| 18 | 104,268 | 33.0 | 1.16 | 0.009 | 0.337 | 0.386 | 0.889 | 8.75 | 2.19 | post-roll reopen; thin quotes: real spread likely wider than modelled 3 bps; median 1m range below the modelled spread |
| 19 | 104,722 | 44.0 | 1.29 | 0.004 | 0.449 | 0.429 | 0.859 | 7.69 | 1.92 | post-roll reopen; thin quotes: real spread likely wider than modelled 3 bps; median 1m range below the modelled spread |
| 20 | 104,917 | 81.0 | 1.86 | 5.8e-04 | 0.827 | 0.619 | 0.890 | 10.5 | 2.64 | median 1m range below the modelled spread |
| 21 | 104,922 | 96.0 | 1.98 | 5.0e-04 | 0.980 | 0.658 | 0.965 | 12.2 | 3.05 | median 1m range below the modelled spread |
| 22 | 104,878 | 72.0 | 1.54 | 8.9e-04 | 0.735 | 0.514 | 0.879 | 7.86 | 1.96 | median 1m range below the modelled spread |
| 23 | 104,867 | 55.0 | 1.20 | 0.002 | 0.561 | 0.400 | 0.894 | 6.43 | 1.61 | thin quotes: real spread likely wider than modelled 3 bps; median 1m range below the modelled spread |
