# v2.01: 14-step averages

Scope: `step_delta_v1`. Highest numeric run per step, 001–014.

| Metric | Averaging | Precision | Recall | F1 | F1 runs |
| --- | --- | ---: | ---: | ---: | ---: |
| features_aligned | macro | 75.31% | 94.53% | 80.89% | 14 |
| features_aligned | micro | 75.36% | 94.55% | 83.87% | 14 |
| hierarchy_aligned | macro | 68.67% | 93.87% | 74.74% | 14 |
| hierarchy_aligned | micro | 67.41% | 93.33% | 78.28% | 14 |
| file_presence_aligned | macro | 57.02% | 75.64% | 61.95% | 14 |
| file_presence_aligned | micro | 54.58% | 78.44% | 64.37% | 14 |
| explicit_file_mappings_aligned | macro | 79.27% | 82.39% | 75.11% | 13 |
| explicit_file_mappings_aligned | micro | 76.27% | 75.00% | 75.63% | 13 |
| fragments_feature_aligned_exact | macro | 17.12% | 15.60% | 14.84% | 14 |
| fragments_feature_aligned_exact | micro | 16.11% | 22.64% | 18.82% | 14 |
| fragments_reviewed_role_alignment | macro | 45.73% | 51.40% | 43.73% | 14 |
| fragments_reviewed_role_alignment | micro | 38.41% | 53.98% | 44.88% | 14 |

See [methodology](../METHODOLOGY.md). `source_metrics.csv` pins all inputs and their hashes.

| Step | Selected branch | Implementation commit |
| --- | --- | --- |
| step-001 | eval-v2.01-step-001-run-01 | d81541386b0a22047a16458b6aed2c2d2aa45e8e |
| step-002 | eval-v2.01-step-002-run-01 | 4f7476f1b508ea14913f8584840d12261b58dfa0 |
| step-003 | eval-v2.01-step-003-run-01 | 67eeb726b1f75fec9823d4f82fade94e685f5938 |
| step-004 | eval-v2.01-step-004-run-01 | d308a5475fbe9d214ae0cd06f7f9ddad8beb8454 |
| step-005 | eval-v2.01-step-005-run-01 | 1094ebe9604c1e4800ccc5de2a2ddc161e29d71a |
| step-006 | eval-v2.01-step-006-run-01 | 55e82afe63120736737915867c677ff4eb92b046 |
| step-007 | eval-v2.01-step-007-run-01 | 008850a658b2b8584669345bb2a8a9157ffad9fb |
| step-008 | eval-v2.01-step-008-run-01 | b4697f73e8ca30fb83afc4646623cd88d2688fc5 |
| step-009 | eval-v2.01-step-009-run-01 | a622e56774c2bbbf871afbbe1a257bc3fe093130 |
| step-010 | eval-v2.01-step-010-run-01 | aa3f2a71e01ffc72930f20b7dbac61f2ddacb449 |
| step-011 | eval-v2.01-step-011-run-01 | c57927de266316175e344a8fab2aed060d10f54c |
| step-012 | eval-v2.01-step-012-run-01 | 71edf5084219afd29b49684436fb70b7c7884f93 |
| step-013 | eval-v2.01-step-013-run-01 | fa3622a6e7548a4612417af03be7d2c38622ea89 |
| step-014 | eval-v2.01-step-014-run-01 | 974df708c4538f51775dbdd2297e50a550e8264b |

Reproduce averages from saved inputs: `python scripts/evaluate_incremental.py --averages-only --series v2.01`.

## Comparison with previous versions

All three versions use the same 14 steps and step-contribution scoring rules. Values below are macro F1.

| Metric | Base | V2 | V2.01 |
| --- | ---: | ---: | ---: |
| features_aligned | 82.91% | 83.93% | 80.89% |
| hierarchy_aligned | 76.99% | 78.46% | 74.74% |
| file_presence_aligned | 60.70% | 67.76% | 61.95% |
| explicit_file_mappings_aligned | 70.21% | 75.12% | 75.11% |
| fragments_feature_aligned_exact | 14.96% | 15.82% | 14.84% |
| fragments_reviewed_role_alignment | 45.11% | 48.19% | 43.73% |

`comparison_with_previous.csv` includes precision, recall and F1 for both averaging methods. Changes are percentage points: v2.01 minus the earlier version.

## Interpretation

These are reference-overlap scores. Reviewed fragment correspondences are judgments by the evaluator; the saved pairs make them inspectable. More specific child features are not collapsed into broader parent features, and file mappings do not supply inline statement matches. See each branch's source/review notes for these differences.

Explicit file-mapping scores use 13 steps because step 010 has an incomplete reference mapping file. Folder mappings are undefined where neither side supplies them. Retired and unknown feature-reference metrics are count checks with zero expected, rather than precision/recall/F1 scores.

For metric definitions and macro/micro examples, see [the explanation](../averages_v2/README.md#what-precision-recall-and-f1-mean). V2.01's aliases and extra role pairs are saved in [reviewed_correspondences_v2.01.json](../reviewed_correspondences_v2.01.json).
