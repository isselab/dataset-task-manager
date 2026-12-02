# Evaluation of step contributions

Scope identifier: `step_delta_v1`. These results replace cumulative-state evaluation.

Each implementation is compared with the step's declared `before_version`, not with
the previous evaluation run. Ground truth uses the designated benchmark model and
explicit mappings of its before/after steps and the corresponding tagged source.
Generated implementations use their actual project model, mappings and annotated
source at the pinned branch commit, with the tagged starting project as baseline.

`fragments.csv` contains only post-step `(file, context, statement, feature)`
associations not already present in the baseline, using multiset subtraction.
New code, changed statements, changed feature labels and relocated code contribute;
unchanged inherited rows do not. Formatting, annotation comments and line-number
shifts alone do not create new statements. Context/file relocations do count as
traceability changes. A complete annotated control statement remains one syntax
unit: changing part of it includes that complete statement, including its unchanged
children. Unannotated code is not assigned an invented feature. This evaluates
traceability contributions, not runtime behavior or every requirement in the prompt.

`file_mappings.csv` contains explicit ownership pairs that are new, point to a
Java/CSS file whose normalized code changed, or cover a newly contributed fragment
of the same feature. A whole-file ownership pair is indivisible at file granularity;
retaining ownership of a modified file is a contribution even if that pair existed
before. File mappings do not manufacture inline fragment rows. Optional folder
mappings follow the same rule and are expanded for combined file-presence scoring.
File presence unions ownership mappings and fragment projections without duplicate
pairs. Physical paths remain significant, so file reorganizations affect this score.
An empty benchmark mapping remains empty (notably step 010).
To detect inherited ownership, the ground-truth baseline uses tagged project
mappings. This prevents step 010's empty benchmark mapping artifact from making
every old ownership pair appear newly implemented in step 011. Tagged ownership
is never substituted for missing current-reference output mappings.

Affected feature identities are those in contributed fragments/mappings, new model
nodes, or nodes whose ancestor relationships changed. Ancestor–descendant pairs
ending in affected nodes retain ancestors as context. Unchanged model nodes are
excluded. Reference and generated scopes are derived independently; extra generated
changes remain visible. Feature labels are aligned only through documented identity
aliases; baseline subtraction always happens BEFORE aliasing, so renames remain
changes. All pre-step identities absent from the post-step reference are checked
against the FULL generated model, mappings and inline markers for stale references,
including inherited code. Missing-model identities are checked separately.
The former `focus_fragments_reviewed_role_alignment` subset is replaced by the
step scope of all fragment metrics. The former removal-only check is generalized
to retired identities so renames and merges are checked as well as removals.

Exact fragment comparisons preserve duplicate occurrences. Reviewed-role comparison
starts with exact matches and adds only explicit one-to-one correspondences between
statements implementing the same role with the same aligned feature. Each extra
pair and its rationale is in `run.json` and `comparison.csv`. No fuzzy matching or
automatic similarity threshold awards semantic credit. Unpaired rows
remain FP/FN; legitimate implementation differences and sparse reference annotation
can cause both. Ground-truth annotation defects are reported, not silently repaired.
Block-boundary markers alongside code include that physical boundary line in the
scope; parser notes identify every use of this policy. Standalone boundary markers
retain their original behavior. Unmatched end markers are reported and ignored;
no missing start is invented.

P = TP/(TP+FP), R = TP/(TP+FN), F1 = 2TP/(2TP+FP+FN). Undefined scores are blank.
Macro scores independently average defined branch scores, including numeric zero;
macro F1 is the mean branch F1. Micro scores pool counts within each dimension.
There is no average across different metrics. Expected-zero retired/unknown-reference
checks should be read as counts, not successful-removal accuracy scores.

Run selection uses the highest numeric run per step in each local branch series,
not commit date. All 14 matched steps contribute where the metric is defined.
Step 015 ground truth is normalized for consistency but has no evaluation branches
and is excluded from both 14-run averages. Old cumulative means are not comparable
with these incremental means.

To recalculate from source in the main worktree, run
`python scripts/evaluate_incremental.py --prepare <temporary-package-directory>`,
validate it with `python scripts/validate_incremental_evaluation.py <directory>`,
then install it with `python scripts/evaluate_incremental.py --install <directory>`.
The saved `evaluation/reviewed_correspondences.json` supplies explicit role pairs;
new runs or implementations still require review of unmatched statements. To
reproduce the averages alone, run `python scripts/evaluate_incremental.py --averages-only`.
