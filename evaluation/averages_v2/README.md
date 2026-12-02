# v2: 14-step averages

Scope: `step_delta_v1`. Highest numeric run per step, 001–014.

These results compare the enhanced agent's contributions in each step with the
corresponding ground-truth contributions. Each side is compared with that step's
starting version first: unchanged inherited associations are excluded. New code,
modified statements, feature relabeling and code relocation can contribute. A
retained whole-file ownership mapping also contributes when its file changes.

## Results

| Metric                            | Averaging | Precision | Recall |     F1 | F1 runs |
| --------------------------------- | --------- | --------: | -----: | -----: | ------: |
| features_aligned                  | macro     |    82.52% | 89.79% | 83.93% |      14 |
| features_aligned                  | micro     |    83.48% | 87.27% | 85.33% |      14 |
| hierarchy_aligned                 | macro     |    77.27% | 87.26% | 78.46% |      14 |
| hierarchy_aligned                 | micro     |    76.67% | 82.56% | 79.51% |      14 |
| file_presence_aligned             | macro     |    63.99% | 78.12% | 67.76% |      14 |
| file_presence_aligned             | micro     |    63.29% | 78.44% | 70.05% |      14 |
| explicit_file_mappings_aligned    | macro     |    76.89% | 76.62% | 75.12% |      13 |
| explicit_file_mappings_aligned    | micro     |    81.82% | 75.00% | 78.26% |      13 |
| fragments_feature_aligned_exact   | macro     |    18.37% | 15.74% | 15.82% |      14 |
| fragments_feature_aligned_exact   | micro     |    17.81% | 23.88% | 20.40% |      14 |
| fragments_reviewed_role_alignment | macro     |    50.77% | 55.72% | 48.19% |      14 |
| fragments_reviewed_role_alignment | micro     |    41.19% | 55.22% | 47.18% |      14 |

## What precision, recall and F1 mean

For each metric, the evaluator compares a particular kind of item, such as a
feature name, a `(file, feature)` pair or an annotated statement.

- **True positive (TP):** an item matched between the generated implementation and the ground truth.
- **False positive (FP):** a generated item without a matching ground-truth item.
- **False negative (FN):** a ground-truth item without a matching generated item.

| Score     | Formula                       | Meaning                                                                                                                     |
| --------- | ----------------------------- | --------------------------------------------------------------------------------------------------------------------------- |
| Precision | `TP / (TP + FP)`              | What proportion of the generated items match the reference? Higher precision means fewer unmatched generated items.         |
| Recall    | `TP / (TP + FN)`              | What proportion of the reference items were matched? Higher recall means fewer missing reference items.                     |
| F1        | `2 × TP / (2 × TP + FP + FN)` | A score balancing precision and recall. It falls when either unmatched generated items or missing reference items increase. |

The tables show percentages; the CSVs store ratios between 0 and 1. These scores
measure overlap with the supplied reference. An unmatched generated item can be a
valid implementation choice or extra annotation, so FP does not automatically mean
incorrect code. The evaluation does not establish runtime correctness.

## What each displayed metric measures

`aligned` means that documented alternative names for the same feature identity
are translated to the ground-truth name before comparison. For example,
`DueDates` can be aligned with `TaskDueDates` in a run with that recorded alias.
It does not automatically merge parent features with their children.

| Metric                              | Item being compared                                                                                                                                                                                  | How to interpret it                                                                                                                                                                                                                                  |
| ----------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `features_aligned`                  | Affected feature identities in the feature model. Affected features include those associated with contributed fragments or file mappings, newly added model nodes, and nodes whose ancestry changed. | Measures whether the step identifies the expected features. A matching name alone does not demonstrate that the feature works or has complete annotations.                                                                                           |
| `hierarchy_aligned`                 | Ancestor–descendant feature pairs ending in affected features. Existing ancestors provide context.                                                                                                   | Measures the expected placement of those features in the model. In `TaskManager > TaskManagement > TaskDueDates`, both `(TaskManager, TaskDueDates)` and `(TaskManagement, TaskDueDates)` are relationships; comparison includes indirect ancestors. |
| `file_presence_aligned`             | Distinct `(file, feature)` pairs from the union of explicit file mappings, expanded folder mappings and fragment-to-file projections.                                                                | Measures whether a feature is associated with the expected files through any evaluated annotation mechanism. Three fragments for the same feature in one file contribute one pair. This is the broadest file-level comparison.                       |
| `explicit_file_mappings_aligned`    | Explicit `(file, feature)` ownership pairs from `file_mappings.csv`.                                                                                                                                 | Measures correspondence of whole-file ownership mappings. Inline fragment annotations do not supply a missing explicit mapping in this metric.                                                                                                       |
| `fragments_feature_aligned_exact`   | `(file, context, normalized statement, aligned feature)` associations. Context is a method or CSS selector.                                                                                          | Requires the file, context, statement text and aligned feature to match. Formatting differences are normalized; renamed variables, changed method contexts or rewritten logic can still prevent a match. Repeated occurrences remain separate items. |
| `fragments_reviewed_role_alignment` | The same fragment associations, starting with exact matches and adding documented correspondences reviewed by the assistant.                                                                         | Allows a pair of statements to match when they implement the same role despite a rewrite, helper change or relocation. Each pair must have the same aligned feature and each occurrence can be matched only once.                                    |

File paths matter in the file metrics and exact fragment comparison. A file
reorganization can therefore produce unmatched pairs even when behavior is retained.
Fragments remain complete normalized syntax units: changing part of an annotated
control statement can include its unchanged children in that contributed unit.

## Macro, micro and the number of runs

**Macro** calculates each step's precision, recall and F1 first, then takes a
separate arithmetic mean for each score. Each step with a defined score has equal
weight. Macro F1 is the mean of the step F1 scores; it is not recalculated from
macro precision and macro recall.

**Micro** adds TP, FP and FN across the steps, then calculates the scores from
those totals. Steps with more evaluated items have more influence. The TP/FP/FN
columns in `averages.csv` contain pooled totals in both macro and micro rows;
only the micro scores are calculated directly from those totals.

For example, the current `file_presence_aligned` totals are **131 TP, 76 FP and
36 FN**. These give micro precision `131 / 207 = 63.29%`, micro recall
`131 / 167 = 78.44%`, and micro F1 `262 / 374 = 70.05%`. Its macro F1 is
**67.76%**, because each step receives equal weight there.

**F1 runs** is the number of steps with a defined F1 score. Explicit file mappings
use **13** steps: step 010's benchmark mapping file is empty despite ownership
mappings in its tagged project. That explicit-mapping score is marked
`incomplete_reference` and excluded. Its combined file-presence and fragment
comparisons remain available as reference-overlap diagnostics.

Undefined scores are blank in the CSV and excluded from the relevant macro mean.
Numeric zero scores are included. A step with no reference and no generated items
has undefined precision, recall and F1; it is not assigned 100% for an empty match.

## Other metrics in averages.csv

The README table displays six metrics. The CSV also contains:

- **`features_raw_names`, `hierarchy_raw_names`, `file_presence_raw_names` and `fragments_raw_names`:** corresponding comparisons using literal feature names, without the documented aliases.
- **`fragment_file_presence_aligned`:** distinct `(file, feature)` pairs projected from contributed fragments alone. Explicit file and folder ownership mappings are excluded.
- **`folder_mappings`:** explicit folder-to-feature mapping comparison. No applicable folder mappings occur in these runs, so the scores are undefined.
- **`retired_feature_references`:** a check for feature identities that the reference retired through removal, renaming or merging, but which remain in the full generated model or annotations. The FP column records distinct `(location, feature)` references; lower is better, with zero expected. The v2 total is **10** such references across the steps, rather than 10 necessarily distinct feature names.
- **`unknown_feature_references`:** a check for annotation or mapping feature names absent from the generated feature model. The expected count is zero; the v2 total is **0**.

The last two are count checks. Their precision, recall and F1 remain undefined;
they do not contribute an accuracy average. `runs_total`, `runs_with_counts`, and
`precision_runs`/`recall_runs`/`f1_runs` in the CSV show how many steps supply each
kind of data.

## Reading the current v2 results

The affected-feature macro F1 is **83.93%**, while hierarchy macro F1 is **78.46%**.
These describe different dimensions: recognizing the reference features and placing
them in the reference hierarchy.

Combined file presence has macro F1 **67.76%**. Exact fragments have macro F1
**15.82%**, rising to **48.19%** with the documented role correspondences. This
gap shows that the reviewed correspondences recover matches missed by literal
statement/context comparison. Remaining differences can reflect missing or extra
annotations, different implementation structure, or limitations of the reference.
The metrics alone do not separate those causes.

Compare base and v2 using the same metric and averaging method. The former
cumulative-state scores include inherited associations and are not directly
comparable with these step-contribution scores.

## Inputs and reproduction

See [methodology](../METHODOLOGY.md). `source_metrics.csv` pins all inputs and their hashes.

| Step     | Selected branch         | Implementation commit                    |
| -------- | ----------------------- | ---------------------------------------- |
| step-001 | eval-v2-step-001-run-01 | 041d7dd3ccfcd55b44cf37021430cd441ee9d7ee |
| step-002 | eval-v2-step-002-run-01 | 1e26e331ee1ddd114332b8be45b39e8be903493a |
| step-003 | eval-v2-step-003-run-03 | 000ceda1bca4a098a047a875ec25a18aa22a8905 |
| step-004 | eval-v2-step-004-run-01 | 552f9ec9917c8594bb9aaf447111c16543217b37 |
| step-005 | eval-v2-step-005-run-01 | 59f02505aa5b9f927257469b2e9bc9add5053916 |
| step-006 | eval-v2-step-006-run-01 | c918b781055c38f38de94bc2ad8e19f097b75001 |
| step-007 | eval-v2-step-007-run-01 | 72bf091424badfcf1e11d29f7e514b9ed5d93504 |
| step-008 | eval-v2-step-008-run-01 | 823e7e57734ed00bf64a75d1b859b7fe6949a0be |
| step-009 | eval-v2-step-009-run-02 | 57de6190fa391816ad4643c481fdd880cd35621e |
| step-010 | eval-v2-step-010-run-01 | 8c83e109295b5537c25eeadfb13ecee5e034fb09 |
| step-011 | eval-v2-step-011-run-01 | aa87b197671be1b33f4fcb0c5b75783667b7e333 |
| step-012 | eval-v2-step-012-run-01 | 84d929fcec3faee51a79cb224af1e894b56f6eab |
| step-013 | eval-v2-step-013-run-01 | a005d73a7c5998d0f898b6ac4649c249d980034c |
| step-014 | eval-v2-step-014-run-01 | 057c683cd2ead7273b439f24c47fc330761415d6 |

Reproduce averages from saved inputs: `python scripts/evaluate_incremental.py --averages-only`.
