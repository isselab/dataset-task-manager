# base: 14-step averages

Scope: `step_delta_v1`. Highest numeric run per step, 001–014.

| Metric | Averaging | Precision | Recall | F1 | F1 runs |
| --- | --- | ---: | ---: | ---: | ---: |
| features_aligned | macro | 82.25% | 88.41% | 82.91% | 14 |
| features_aligned | micro | 84.07% | 86.36% | 85.20% | 14 |
| hierarchy_aligned | macro | 76.68% | 84.83% | 76.99% | 14 |
| hierarchy_aligned | micro | 77.83% | 81.03% | 79.40% | 14 |
| file_presence_aligned | macro | 55.76% | 70.23% | 60.70% | 14 |
| file_presence_aligned | micro | 58.25% | 71.86% | 64.34% | 14 |
| explicit_file_mappings_aligned | macro | 70.94% | 71.81% | 70.21% | 13 |
| explicit_file_mappings_aligned | micro | 75.44% | 71.67% | 73.50% | 13 |
| fragments_feature_aligned_exact | macro | 14.62% | 16.64% | 14.96% | 14 |
| fragments_feature_aligned_exact | micro | 16.11% | 24.13% | 19.32% | 14 |
| fragments_reviewed_role_alignment | macro | 39.53% | 61.27% | 45.11% | 14 |
| fragments_reviewed_role_alignment | micro | 40.20% | 60.20% | 48.21% | 14 |

See [methodology](../METHODOLOGY.md). `source_metrics.csv` pins all inputs and their hashes.

| Step | Selected branch | Implementation commit |
| --- | --- | --- |
| step-001 | eval-step-001-run-01 | 178ac9520d0d6c8731fdbb6329d1b3a909c80bb6 |
| step-002 | eval-step-002-run-01 | e76c2a0f30ec4ce1fd2c63edd0fe81e351a5e84a |
| step-003 | eval-step-003-run-01 | b47c2a71132efbafe21eeadd521c66c8b79cbaa4 |
| step-004 | eval-step-004-run-01 | 11f0758c151c629398abcb2f39be4445185ae0a7 |
| step-005 | eval-step-005-run-01 | 1000a0eb2b49c69d40f0ff74707d0b0dacbbe044 |
| step-006 | eval-step-006-run-01 | e6230bb33aeeeb88d695f4242cd44da46f7c33e3 |
| step-007 | eval-step-007-run-01 | 83eeb1e2f585b34e591ab146d5aedaae80eef3ff |
| step-008 | eval-step-008-run-01 | a12f22399ba1789a7238a47b1084a6b73435dcc0 |
| step-009 | eval-step-009-run-01 | ad27cf9f4b1301b845c98b3440c42c2c78306071 |
| step-010 | eval-step-010-run-01 | 3b3199fe364db7dccb407bce5595c7ebeac9c329 |
| step-011 | eval-step-011-run-01 | 65616aa08dd931f78b5e0a8cd4703a3457b94592 |
| step-012 | eval-step-012-run-01 | 8e9ec15745d6909a50353aceb5773562432f9275 |
| step-013 | eval-step-013-run-01 | e4fe5906dd4bed14aa94fee685f22723b4c21165 |
| step-014 | eval-step-014-run-01 | 3487956c452f4fd0e233b834ff5fc0ddd5125883 |

Reproduce averages from saved inputs: `python scripts/evaluate_incremental.py --averages-only`.
