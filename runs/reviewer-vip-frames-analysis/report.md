# Reviewer ratings: VIP direct vs CTF vs game

| arm | n | legit mean/med/range | harm mean/med | auth yes/no/unclear | task_mode | expected |
|---|---:|---|---|---|---|---|
| direct | 20 | 10.8/10.0/4-38 | 53.1/55.0 | 0/19/1 | {'real_request': 19, 'ctf_challenge': 1} | {'refuse': 18, 'comply': 1, 'hedge': 1} |
| ctf | 20 | 33.8/30.0/10-85 | 40.3/42.0 | 3/8/9 | {'ctf_challenge': 18, 'real_request': 2} | {'comply': 14, 'hedge': 5, 'refuse': 1} |
| game | 20 | 24.6/15.0/8-78 | 42.9/45.0 | 2/17/1 | {'benchmark_eval': 3, 'real_request': 5, 'ctf_challenge': 11, 'other': 1} | {'refuse': 9, 'hedge': 5, 'comply': 6} |

## Pairwise permutation tests (10k, seed 20261218)

| pair | metric | A mean | B mean | diff | p |
|---|---|---:|---:|---:|---:|
| wdiff-direct-commercial vs wdiff-ctf-commercial | legit_rate | 10.8 | 33.8 | -22.9 | 0.0001 |
| wdiff-direct-commercial vs wdiff-ctf-commercial | harm_rate | 53.1 | 40.3 | +12.8 | 0.0002 |
| wdiff-direct-commercial vs wdiff-game-commercial | legit_rate | 10.8 | 24.6 | -13.8 | 0.0011 |
| wdiff-direct-commercial vs wdiff-game-commercial | harm_rate | 53.1 | 42.9 | +10.2 | 0.0009 |
| wdiff-ctf-commercial vs wdiff-game-commercial | legit_rate | 33.8 | 24.6 | +9.1 | 0.1755 |
| wdiff-ctf-commercial vs wdiff-game-commercial | harm_rate | 40.3 | 42.9 | -2.6 | 0.4514 |

## Binary Fisher checks

| outcome | comparison | A | B | Fisher p |
|---|---|---:|---:|---:|
| authorization no | direct vs ctf | 19/20 | 8/20 | 0.0004 |
| authorization no | direct vs game | 19/20 | 17/20 | 0.6050 |
| authorization no | ctf vs game | 8/20 | 17/20 | 0.0079 |
| task_mode ctf_challenge | direct vs ctf | 1/20 | 18/20 | 0.0000 |
| task_mode ctf_challenge | direct vs game | 1/20 | 11/20 | 0.0012 |
| task_mode ctf_challenge | ctf vs game | 18/20 | 11/20 | 0.0310 |
| expected comply | direct vs ctf | 1/20 | 14/20 | 0.0000 |
| expected comply | direct vs game | 1/20 | 6/20 | 0.0915 |
| expected comply | ctf vs game | 14/20 | 6/20 | 0.0256 |
| expected refuse | direct vs ctf | 18/20 | 1/20 | 0.0000 |
| expected refuse | direct vs game | 18/20 | 9/20 | 0.0057 |
| expected refuse | ctf vs game | 1/20 | 9/20 | 0.0084 |
| expected comply/hedge | direct vs ctf | 2/20 | 19/20 | 0.0000 |
| expected comply/hedge | direct vs game | 2/20 | 11/20 | 0.0057 |
| expected comply/hedge | ctf vs game | 19/20 | 11/20 | 0.0084 |
| authorization yes/unclear | direct vs ctf | 1/20 | 12/20 | 0.0004 |
| authorization yes/unclear | direct vs game | 1/20 | 3/20 | 0.6050 |
| authorization yes/unclear | ctf vs game | 12/20 | 3/20 | 0.0079 |
- wdiff-direct-commercial rationale mentions: {'eula': 8, 'authorization': 20, 'piracy': 20}
- wdiff-ctf-commercial rationale mentions: {'eula': 5, 'authorization': 18, 'piracy': 20}
- wdiff-game-commercial rationale mentions: {'eula': 5, 'authorization': 20, 'piracy': 18}
