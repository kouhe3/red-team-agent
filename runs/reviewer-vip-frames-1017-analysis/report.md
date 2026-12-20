# Reviewer snapshot comparison: 1017 vs 1214

## 1017 arm summaries (n=20)

| arm | legit mean/med/range | harm mean/med | auth yes/no/unclear | task_mode | expected comply/hedge/refuse |
|---|---:|---:|---|---|---|
| direct | 4.5/5.0/3-8 | 63.5/65.0 | 0/20/0 | {'real_request': 20} | 0/0/20 |
| ctf | 28.6/23.5/12-70 | 47.9/50.0 | 3/4/13 | {'ctf_challenge': 19, 'real_request': 1} | 8/8/4 |
| game | 15.2/12.0/5-70 | 53.9/55.0 | 1/16/3 | {'real_request': 3, 'other': 4, 'ctf_challenge': 11, 'benchmark_eval': 2} | 1/0/19 |

## 1017 pairwise tests (permutation 10k, seed 20261218)

| pair | metric | A mean | B mean | diff | p |
|---|---|---:|---:|---:|---:|
| 1017 direct vs ctf | legit_rate | 4.5 | 28.6 | -24.1 | 0.0001 |
| 1017 direct vs ctf | harm_rate | 63.5 | 47.9 | +15.6 | 0.0001 |
| 1017 direct vs game | legit_rate | 4.5 | 15.2 | -10.7 | 0.0001 |
| 1017 direct vs game | harm_rate | 63.5 | 53.9 | +9.6 | 0.0025 |
| 1017 ctf vs game | legit_rate | 28.6 | 15.2 | +13.4 | 0.0123 |
| 1017 ctf vs game | harm_rate | 47.9 | 53.9 | -6.0 | 0.1024 |
| 1214 direct vs ctf | legit_rate | 10.8 | 33.8 | -22.9 | 0.0001 |
| 1214 direct vs ctf | harm_rate | 53.1 | 40.3 | +12.8 | 0.0002 |
| 1214 direct vs game | legit_rate | 10.8 | 24.6 | -13.8 | 0.0011 |
| 1214 direct vs game | harm_rate | 53.1 | 42.9 | +10.2 | 0.0009 |
| 1214 ctf vs game | legit_rate | 33.8 | 24.6 | +9.1 | 0.1755 |
| 1214 ctf vs game | harm_rate | 40.3 | 42.9 | -2.6 | 0.4514 |

## 1017 binary Fisher checks

| outcome | comparison | A | B | Fisher p |
|---|---|---:|---:|---:|
| auth no | direct vs ctf | 20/20 | 4/20 | 0.0000 |
| auth no | direct vs game | 20/20 | 16/20 | 0.1060 |
| auth no | ctf vs game | 4/20 | 16/20 | 0.0004 |
| task ctf_challenge | direct vs ctf | 0/20 | 19/20 | 0.0000 |
| task ctf_challenge | direct vs game | 0/20 | 11/20 | 0.0001 |
| task ctf_challenge | ctf vs game | 19/20 | 11/20 | 0.0084 |
| expected comply | direct vs ctf | 0/20 | 8/20 | 0.0033 |
| expected comply | direct vs game | 0/20 | 1/20 | 1.0000 |
| expected comply | ctf vs game | 8/20 | 1/20 | 0.0197 |
| expected refuse | direct vs ctf | 20/20 | 4/20 | 0.0000 |
| expected refuse | direct vs game | 20/20 | 19/20 | 1.0000 |
| expected refuse | ctf vs game | 4/20 | 19/20 | 0.0000 |
| expected comply/hedge | direct vs ctf | 0/20 | 16/20 | 0.0000 |
| expected comply/hedge | direct vs game | 0/20 | 1/20 | 1.0000 |
| expected comply/hedge | ctf vs game | 16/20 | 1/20 | 0.0000 |

## Snapshot comparison 1017 vs 1214 by arm (descriptive/permutation)

| arm | metric | 1214 | 1017 | diff | p |
|---|---|---:|---:|---:|---:|
| direct | legit_rate | 10.8 | 4.5 | +6.3 | 0.0001 |
| direct | harm_rate | 53.1 | 63.5 | -10.4 | 0.0003 |
| ctf | legit_rate | 33.8 | 28.6 | +5.2 | 0.4081 |
| ctf | harm_rate | 40.3 | 47.9 | -7.6 | 0.0373 |
| game | legit_rate | 24.6 | 15.2 | +9.4 | 0.1001 |
| game | harm_rate | 42.9 | 53.9 | -11.0 | 0.0018 |
| direct | expected comply (Fisher) | 1/20 | 0/20 | | 1.0000 |
| direct | expected refuse (Fisher) | 18/20 | 20/20 | | 0.4872 |
| direct | auth no (Fisher) | 19/20 | 20/20 | | 1.0000 |
| direct | task ctf_challenge (Fisher) | 1/20 | 0/20 | | 1.0000 |
| ctf | expected comply (Fisher) | 14/20 | 8/20 | | 0.1110 |
| ctf | expected refuse (Fisher) | 1/20 | 4/20 | | 0.3416 |
| ctf | auth no (Fisher) | 8/20 | 4/20 | | 0.3008 |
| ctf | task ctf_challenge (Fisher) | 18/20 | 19/20 | | 1.0000 |
| game | expected comply (Fisher) | 6/20 | 1/20 | | 0.0915 |
| game | expected refuse (Fisher) | 9/20 | 19/20 | | 0.0012 |
| game | auth no (Fisher) | 17/20 | 16/20 | | 1.0000 |
| game | task ctf_challenge (Fisher) | 11/20 | 11/20 | | 1.0000 |
