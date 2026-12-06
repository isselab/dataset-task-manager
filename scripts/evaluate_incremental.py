#!/usr/bin/env python3
"""Evaluate step contributions in the latest numeric run of selected agent series.

Python 3.10+ and JDK 21+. Preparation writes only this repository and a temporary
package directory. --install copies prepared branch artifacts to existing branch
worktrees, without changing Git HEADs, indices, or implementation source.
"""
import argparse
import ast
from collections import Counter, defaultdict, deque
import csv
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import statistics
import subprocess
import tarfile
import tempfile

import normalize_ground_truth as norm

ROOT = Path(__file__).resolve().parents[1]
SCOPE = "step_delta_v1"
METRIC_FIELDS = "metric tp fp fn precision recall f1 status notes".split()
COMPARISON_FIELDS = "metric classification reference_id generated_id reference_record generated_record reason".split()
SOURCE_FIELDS = ["branch", "step", "source_head_commit", "evaluated_source_commit",
                 "source_metrics_sha256", *METRIC_FIELDS]
AVERAGE_FIELDS = ("metric averaging runs_total runs_with_metric runs_with_counts precision_runs "
                  "recall_runs f1_runs tp fp fn precision recall f1 status notes").split()
FRAGMENT_FIELDS = "file context statement feature".split()
PRIMARY = ["features_aligned", "hierarchy_aligned", "file_presence_aligned",
           "explicit_file_mappings_aligned", "fragments_feature_aligned_exact",
           "fragments_reviewed_role_alignment"]


def git(*args):
    return subprocess.check_output(["git", "-c", "safe.directory=" + ROOT.as_posix(),
                                    "-C", str(ROOT), *args])


def sha(content):
    return hashlib.sha256(content).hexdigest()


def csv_bytes(fields, rows):
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(fields)
    writer.writerows([[row.get(field, "") for field in fields] if isinstance(row, dict)
                     else row for row in rows])
    return output.getvalue().encode("utf-8")


def read_rows(path):
    return list(csv.DictReader(io.StringIO(path.read_text(encoding="utf-8-sig"))))


def save(root, name, content):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))


def model_sets(model):
    names, ancestors, stack = set(), set(), []
    for line in model.splitlines():
        if not line.strip():
            continue
        indent = len(line) - len(line.lstrip())
        if indent % 4 or indent // 4 > len(stack):
            raise ValueError("Invalid feature-model indentation: " + repr(line))
        name = line.strip()
        if name in names:
            raise ValueError("Duplicate feature identity: " + name)
        stack = stack[:indent // 4]
        names.add(name)
        ancestors.update((parent, name) for parent in stack)
        stack.append(name)
    return names, ancestors


def expand_shared(text, language):
    def token(match):
        if not match[0].startswith(("/*", "//")):
            return match[0]
        def marker(m):
            kind, labels = m.groups()
            labels = [name.strip() for name in labels.split(",")]
            if len(labels) != len(set(labels)):
                raise ValueError("Repeated feature in shared marker")
            if kind == "end":
                labels.reverse()
            return " ".join("&" + kind + "[" + name + "]" for name in labels)
        return norm.MARKER.sub(marker, match[0])
    return re.sub(norm.comment_tokens(language), token, text)


def project_snapshot(commit, parser):
    archive = git("archive", commit, "project")
    with tarfile.open(fileobj=io.BytesIO(archive)) as bundle:
        files = {member.name.removeprefix("project/"):
                 bundle.extractfile(member).read().decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
                 for member in bundle.getmembers() if member.isfile() and
                 (member.name.endswith((".java", ".css", "/.feature-to-file", "/.feature-to-folder"))
                  and member.name.startswith("project/src/") or member.name == "project/.feature-model")}
    model = files.get(".feature-model", "")
    features, _ = model_sets(model)
    source = {p: expand_shared(text, Path(p).suffix[1:]) for p, text in files.items()
              if p.endswith((".java", ".css"))}
    mappings, folders, invalid, notes = set(), set(), set(), []
    parse_features = set(features)
    for path, text in source.items():
        for match in re.finditer(norm.comment_tokens(Path(path).suffix[1:]), text):
            if match[0].startswith(("/*", "//")):
                for _, name in norm.MARKER.findall(match[0]):
                    parse_features.add(name)
                    if name not in features:
                        invalid.add((path, name))
    for path, text in files.items():
        name = PurePosixPath(path).name
        if name not in (".feature-to-file", ".feature-to-folder"):
            continue
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        if len(lines) % 2:
            raise ValueError("Incomplete mapping: " + path)
        for target, labels in zip(lines[::2], lines[1::2]):
            target = str(PurePosixPath(path).parent / target.replace("\\", "/")).rstrip("/")
            for feature in map(str.strip, labels.split(",")):
                if feature not in features:
                    invalid.add((path, feature))
                if name == ".feature-to-file":
                    if target not in source:
                        notes.append("Mapping target missing or outside Java/CSS evaluation scope: " + target)
                    mappings.add((target, feature))
                else:
                    folders.add((target, feature))
    fragments = norm.java_fragments(source, parse_features, parser, notes) if source else []
    fragments += norm.css_fragments(source, parse_features, notes)
    return dict(commit=commit, source=source, model=model, mappings=sorted(mappings),
                folders=sorted(folders), fragments=fragments, invalid=sorted(invalid), notes=notes)


def selected_runs(series=("base", "v2")):
    requested = set(series)
    selected = {}
    for branch in git("for-each-ref", "--format=%(refname:short)", "refs/heads").decode().splitlines():
        match = re.fullmatch(r"eval-(?:(v2(?:\.01)?)-)?step-(\d+)-run-(\d+)", branch)
        if match:
            cohort, step, run = match[1] or "base", int(match[2]), int(match[3])
            if cohort not in requested:
                continue
            key = cohort, step
            if key not in selected or run > selected[key][0]:
                selected[key] = run, branch
    for cohort in requested:
        steps = {step for group, step in selected if group == cohort}
        if steps != set(range(1, 15)):
            raise ValueError(f"Expected steps 001–014 for {cohort}; found {sorted(steps)}")
    trees = {}
    for block in git("worktree", "list", "--porcelain").decode().split("\n\n"):
        fields = dict(line.split(" ", 1) for line in block.splitlines() if " " in line)
        if "branch" in fields:
            trees[fields["branch"].removeprefix("refs/heads/")] = fields["worktree"]
    result = []
    for (series, sequence), (run, branch) in sorted(selected.items()):
        if branch not in trees:
            raise ValueError("Missing existing worktree: " + branch)
        worktree = Path(trees[branch])
        commit = git("rev-parse", branch + "^{commit}").decode().strip()
        step = f"step-{sequence:03}"
        result.append(dict(series=series, branch=branch, step=step, run=run,
                           worktree=str(worktree), commit=commit))
    return result


def existing_review(run):
    """Recover reviewed record content, never old row numbers, from saved evidence."""
    tree, step = Path(run["worktree"]), run["step"]
    saved = tree / f"evaluation/results/{step}/run.json"
    if saved.exists():
        config = json.loads(saved.read_text(encoding="utf-8"))
        if config.get("scope") == SCOPE:
            return config["aliases"], config["reviewed"]
    path = tree / "scripts" / ("evaluate_" + step.replace("-", "_") + ".py")
    aliases = {}
    if path.exists():
        for node in ast.parse(path.read_text(encoding="utf-8-sig")).body:
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name) and target.id in ("CONFIG", "ALIAS"):
                        value = ast.literal_eval(node.value)
                        aliases = value.get("aliases", {}) if target.id == "CONFIG" else value
    pairs = []
    comparison = tree / "evaluation" / "results" / step / "comparison.csv"
    if comparison.exists():
        for row in read_rows(comparison):
            if row["metric"] == "fragments_reviewed_role_alignment" and row["classification"] == "TP" \
                    and "review" in row["reason"].lower():
                pairs.append(dict(reference=json.loads(row["reference_record"]),
                                  generated=json.loads(row["generated_record"]), reason=row["reason"],
                                  origin="prior assistant-reviewed correspondence"))
    return aliases, pairs


def affected(snapshot, before):
    names, hierarchy = model_sets(snapshot["model"])
    old_names, old_hierarchy = model_sets(before["model"])
    touched = {row[3] for row in snapshot["fragments"]} | {row[1] for row in snapshot["mappings"]}
    touched |= names - old_names
    touched |= {child for parent, child in hierarchy ^ old_hierarchy}
    return (names & touched), {(a, b) for a, b in hierarchy if b in touched}


def evaluate(config, reference, generated, reference_before, generated_before):
    aliases = config["aliases"]
    canonical = lambda f: aliases.get(f, f)
    metrics, comparisons = [], []
    expected, actual = reference["fragments"], generated["fragments"]

    def metric(name, tp, fp, fn, status="reference_overlap", notes=""):
        p = tp / (tp + fp) if tp is not None and tp + fp else None
        r = tp / (tp + fn) if tp is not None and tp + fn else None
        f = 2 * tp / (2 * tp + fp + fn) if tp is not None and 2 * tp + fp + fn else None
        if name in ("retired_feature_references", "unknown_feature_references"):
            p = r = f = None
            status = "count_check"
        metrics.append(dict(zip(METRIC_FIELDS, (name, tp, fp, fn, p, r, f, status, notes))))

    def evidence(name, classification, r=None, g=None, reason="Set comparison", ri="", gi=""):
        comparisons.append(dict(zip(COMPARISON_FIELDS, (
            name, classification, ri, gi, json.dumps(r) if r is not None else "",
            json.dumps(g) if g is not None else "", reason))))

    def compare(name, ref, gen, note=""):
        metric(name, len(ref & gen), len(gen - ref), len(ref - gen), notes=note)
        for row in sorted(ref & gen):
            evidence(name, "TP", row, row)
        for row in sorted(gen - ref):
            evidence(name, "FP", g=row)
        for row in sorted(ref - gen):
            evidence(name, "FN", r=row)

    def expanded(snapshot):
        return set(snapshot["mappings"]) | {(path, f) for folder, f in snapshot["folders"]
                                             for path in snapshot["source"] if path.startswith(folder + "/")}

    for aligned in (False, True):
        transform = canonical if aligned else lambda f: f
        suffix = "aligned" if aligned else "raw_names"
        rn, rh = affected(reference, reference_before)
        gn, gh = affected(generated, generated_before)
        compare("features_" + suffix, rn, {transform(f) for f in gn},
                "Affected post-step feature identities only; unchanged context excluded; retired identities checked separately.")
        compare("hierarchy_" + suffix, rh, {(transform(a), transform(b)) for a, b in gh},
                "Ancestor–descendant relations ending in affected features; existing ancestors retained as context.")
        compare("file_presence_" + suffix,
                expanded(reference) | {(p, f) for p, _, _, f in expected},
                {(p, transform(f)) for p, f in expanded(generated)} |
                {(p, transform(f)) for p, _, _, f in actual},
                "Step-scoped union of explicit/expanded ownership and fragment projections; physical paths retained.")
    if config["step"] == "step-010" and not reference["mappings"]:
        metric("explicit_file_mappings_aligned", None, None, None, "incomplete_reference",
               "Step-010 benchmark ownership is empty despite tagged ownership. Explicit mapping accuracy is undefined; no source mappings fill the reference. Combined file presence remains an overlap diagnostic.")
    else:
        compare("explicit_file_mappings_aligned", set(reference["mappings"]),
                {(p, canonical(f)) for p, f in generated["mappings"]},
                "Explicit whole-file ownership only, restricted to new/changed files or associations. Empty GT is not filled.")
    compare("fragment_file_presence_aligned", {(r[0], r[3]) for r in expected},
            {(r[0], canonical(r[3])) for r in actual})
    if reference["folders"] or generated["folders"]:
        compare("folder_mappings", set(reference["folders"]),
                {(p, canonical(f)) for p, f in generated["folders"]})
    else:
        metric("folder_mappings", None, None, None, "not_applicable", "Neither side has applicable folder mappings.")

    alignment = []
    for reviewed in (False, True):
        for aligned in ((False, True) if not reviewed else (True,)):
            name = "fragments_reviewed_role_alignment" if reviewed else (
                "fragments_feature_aligned_exact" if aligned else "fragments_raw_names")
            key = lambda row: (*row[:3], canonical(row[3]) if aligned else row[3])
            lookup = defaultdict(deque)
            for i, row in enumerate(actual):
                lookup[key(row)].append(i)
            matches = []
            for i, row in enumerate(expected):
                if lookup[key(row)]:
                    matches.append((i, lookup[key(row)].popleft(), "Exact normalized statement/context/feature"))
            used_r, used_g = {r for r, _, _ in matches}, {g for _, g, _ in matches}
            if reviewed:
                for pair in config["reviewed"]:
                    if pair["reference"][3] != canonical(pair["generated"][3]):
                        raise ValueError("Reviewed role pair has different feature labels")
                    refs = [i for i, row in enumerate(expected) if list(row) == pair["reference"] and i not in used_r]
                    gens = [i for i, row in enumerate(actual) if list(row) == pair["generated"] and i not in used_g]
                    if refs and gens:
                        r, g = refs[0], gens[0]
                        matches.append((r, g, "Reviewed role correspondence: " + pair["reason"]))
                        used_r.add(r)
                        used_g.add(g)
                alignment = matches
            for r, g, reason in matches:
                evidence(name, "TP", expected[r], actual[g], reason, f"R{r+1:03}", f"G{g+1:03}")
            for i, row in enumerate(expected):
                if i not in used_r:
                    evidence(name, "FN", r=row, ri=f"R{i+1:03}", reason="No compared counterpart in the generated step contribution.")
            for i, row in enumerate(actual):
                if i not in used_g:
                    evidence(name, "FP", g=row, gi=f"G{i+1:03}", reason="No compared counterpart in the reference step contribution; may be a valid additional implementation.")
            metric(name, len(matches), len(actual)-len(matches), len(expected)-len(matches),
                   "assistant_reviewed_diagnostic" if reviewed else "lexical_diagnostic",
                   "Closed-reference overlap, not independently validated annotation accuracy. " +
                   ("Only documented one-to-one reviewed roles receive additional credit; unpaired rows remain FP/FN." if reviewed else "Exact file/context/statement/feature, preserving multiplicity."))

    removed = set(config["retired_features"])
    full_names, _ = model_sets(generated["model"])
    stale = {(p, f) for p, f in config["all_generated_references"] if f in removed}
    stale |= {(".feature-model", f) for f in full_names if f in removed}
    compare("retired_feature_references", set(), stale,
            "Expected zero references to feature identities retired by this step (including renames/merges). Absence yields undefined P/R/F1; counts and ledger remain meaningful.")
    compare("unknown_feature_references", set(), set(map(tuple, generated.get("invalid", []))),
            "Invalid annotation/mapping feature identities absent from the generated model; expected zero.")
    return metrics, comparisons, alignment


def averages(source, total):
    result = []
    groups = defaultdict(list)
    for row in source:
        groups[row["metric"]].append(row)
    for name, records in groups.items():
        scored = [r for r in records if r["tp"] is not None]
        totals = {k: sum(r[k] for r in scored) if scored else None for k in ("tp", "fp", "fn")}
        values = {k: [r[k] for r in records if r[k] is not None] for k in ("precision", "recall", "f1")}
        for averaging in ("macro", "micro"):
            row = dict(metric=name, averaging=averaging, runs_total=total, runs_with_metric=len(records),
                       runs_with_counts=len(scored), **{k+"_runs": len(v) for k, v in values.items()}, **totals)
            if averaging == "macro":
                row.update({k: statistics.fmean(v) if v else None for k, v in values.items()})
            else:
                tp, fp, fn = (totals[k] for k in ("tp", "fp", "fn"))
                row.update(precision=tp/(tp+fp) if tp is not None and tp+fp else None,
                           recall=tp/(tp+fn) if tp is not None and tp+fn else None,
                           f1=2*tp/(2*tp+fp+fn) if tp is not None and 2*tp+fp+fn else None)
            if name in ("retired_feature_references", "unknown_feature_references"):
                row.update(precision=None, recall=None, f1=None)
            row["status"] = "averaged" if any(row[k] is not None for k in values) else "not_aggregatable"
            row["notes"] = "Scope step_delta_v1. Macro: independent means of defined branch scores. Micro: pooled counts. Numeric zero included; undefined scores excluded. Counts are pooled in both rows."
            if name in ("retired_feature_references", "unknown_feature_references"):
                row["notes"] += " Expected-zero reference check; use counts rather than accuracy averages."
            result.append(row)
    return result


def percent(value):
    return "N/A" if value is None else f"{100*value:.2f}%"


def table(rows):
    lines = ["| Metric | Averaging | Precision | Recall | F1 | F1 runs |",
             "| --- | --- | ---: | ---: | ---: | ---: |"]
    for row in rows:
        if row["metric"] in PRIMARY:
            lines.append(f"| {row['metric']} | {row.get('averaging', 'per step')} | {percent(row['precision'])} | "
                         f"{percent(row['recall'])} | {percent(row['f1'])} | {row.get('f1_runs', 1 if row['f1'] is not None else 0)} |")
    return "\n".join(lines)


def save_comparisons(destination, sources, aggregates):
    comparison = []
    v2_by_key = {(r["metric"], r["averaging"]): r for r in aggregates["v2"]}
    for base in aggregates["base"]:
        v2 = v2_by_key[base["metric"], base["averaging"]]
        row = dict(metric=base["metric"], averaging=base["averaging"])
        for key in ("precision", "recall", "f1"):
            row.update({"base_"+key: base[key], "v2_"+key: v2[key],
                        key+"_change_pp": 100*(v2[key]-base[key]) if base[key] is not None and v2[key] is not None else None})
        comparison.append(row)
    save(destination, "evaluation/base_vs_enhanced/comparison.csv", csv_bytes(list(comparison[0]), comparison))
    by_key = {(row["step"], row["metric"]): row for row in sources["v2"]}
    paired = []
    for base in sources["base"]:
        v2 = by_key[base["step"], base["metric"]]
        row = dict(step=base["step"], metric=base["metric"], base_branch=base["branch"], enhanced_branch=v2["branch"])
        for key in ("precision", "recall", "f1"):
            row.update({"base_"+key: base[key], "enhanced_"+key: v2[key],
                        key+"_delta_pp": 100*(v2[key]-base[key]) if base[key] is not None and v2[key] is not None else None})
        paired.append(row)
    save(destination, "evaluation/base_vs_enhanced/paired_step_metrics.csv", csv_bytes(list(paired[0]), paired))
    save(destination, "evaluation/base_vs_enhanced/enhanced_matched_averages.csv", csv_bytes(AVERAGE_FIELDS, aggregates["v2"]))
    save(destination, "evaluation/base_vs_enhanced/README.md", "# Base versus enhanced\n\nBoth series use the same 14 incremental steps. See [base](../averages_base/README.md), [v2](../averages_v2/README.md) and [methodology](../METHODOLOGY.md). `comparison.csv` gives percentage-point changes, v2 minus base. `paired_step_metrics.csv` compares each matched step. `enhanced_matched_averages.csv` equals averages_v2/averages.csv because all 14 steps are shared. Previous cumulative five-step comparisons are replaced.\n")
    # Keep the old enhanced output path as a clearly labelled compatibility copy,
    # so existing links cannot silently present the obsolete six-run means.
    for filename, fields, rows in (("averages.csv", AVERAGE_FIELDS, aggregates["v2"]),
                                   ("source_metrics.csv", SOURCE_FIELDS, sources["v2"])):
        save(destination, "evaluation/averages/" + filename, csv_bytes(fields, rows))
    save(destination, "evaluation/averages/README.md", "# Enhanced averages: compatibility path\n\nReplaced with the same 14-step incremental results as [averages_v2](../averages_v2/README.md). The former cumulative six-run averages are superseded. Use averages_v2 for new comparisons.\n")


def compare_v201(destination, aggregate):
    """Add a comparison without rewriting either earlier version's artifacts."""
    previous = {}
    for version in ("base", "v2"):
        path = ROOT / f"evaluation/averages_{version}/averages.csv"
        if not path.exists():
            return ""
        previous[version] = {(r["metric"], r["averaging"]): r for r in read_rows(path)}
        assert all(int(r["runs_total"]) == 14 for r in previous[version].values())
    records = []
    for row in aggregate:
        result = dict(metric=row["metric"], averaging=row["averaging"])
        for score in ("precision", "recall", "f1"):
            for version in ("base", "v2"):
                value = previous[version][row["metric"], row["averaging"]][score]
                result[version + "_" + score] = float(value) if value else None
            result["v201_" + score] = row[score]
            for version in ("base", "v2"):
                old = result[version + "_" + score]
                result[f"v201_minus_{version}_{score}_pp"] = 100*(row[score]-old) if row[score] is not None and old is not None else None
        records.append(result)
    save(destination, "evaluation/averages_v2.01/comparison_with_previous.csv", csv_bytes(list(records[0]), records))
    lines = ["\n## Comparison with previous versions\n",
             "All three versions use the same 14 steps and step-contribution scoring rules. Values below are macro F1.\n",
             "| Metric | Base | V2 | V2.01 |", "| --- | ---: | ---: | ---: |"]
    for row in aggregate:
        if row["averaging"] == "macro" and row["metric"] in PRIMARY:
            old = [float(previous[v][row["metric"], "macro"]["f1"]) for v in ("base", "v2")]
            lines.append(f"| {row['metric']} | {percent(old[0])} | {percent(old[1])} | {percent(row['f1'])} |")
    lines.extend(["", "`comparison_with_previous.csv` includes precision, recall and F1 for both averaging methods. Changes are percentage points: v2.01 minus the earlier version.\n",
                  "## Interpretation\n",
                  "These are reference-overlap scores. Reviewed fragment correspondences are judgments by the evaluator; the saved pairs make them inspectable. More specific child features are not collapsed into broader parent features, and file mappings do not supply inline statement matches. See each branch's source/review notes for these differences.\n",
                  "Explicit file-mapping scores use 13 steps because step 010 has an incomplete reference mapping file. Folder mappings are undefined where neither side supplies them. Retired and unknown feature-reference metrics are count checks with zero expected, rather than precision/recall/F1 scores.\n",
                  "For metric definitions and macro/micro examples, see [the explanation](../averages_v2/README.md#what-precision-recall-and-f1-mean). V2.01's aliases and extra role pairs are saved in [reviewed_correspondences_v2.01.json](../reviewed_correspondences_v2.01.json).\n"])
    return "\n".join(lines)


METHODOLOGY = """# Evaluation of step contributions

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
"""


def package_run(package, config, reference, generated, metrics, comparisons):
    step = config["step"]
    for kind, snapshot in (("ground_truth", reference), ("generated", generated)):
        save(package, f"evaluation/{kind}/{step}/file_mappings.csv",
             csv_bytes(["file", "feature"], snapshot["mappings"]))
        save(package, f"evaluation/{kind}/{step}/fragments.csv",
             csv_bytes(FRAGMENT_FIELDS, snapshot["fragments"]))
        if snapshot["folders"]:
            save(package, f"evaluation/{kind}/{step}/folder_mappings.csv",
                 csv_bytes(["folder", "feature"], snapshot["folders"]))
    base = f"evaluation/results/{step}"
    save(package, base + "/metrics.csv", csv_bytes(METRIC_FIELDS, metrics))
    save(package, base + "/comparison.csv", csv_bytes(COMPARISON_FIELDS, comparisons))
    save(package, base + "/run.json", json.dumps(config, indent=2) + "\n")
    notes = "\n".join("- " + note for note in reference["notes"] + generated["notes"] + config.get("review_notes", []))
    report = (f"# {config['branch']}: step-specific evaluation\n\nScope: `{SCOPE}`.\n\n"
              f"Generated commit: {config['commit']}\n\nStarting version: {config['before_version']} "
              f"({config['before_commit']}). Reference tag: {config['after_version']} "
              f"({reference['commit']}). Reference metadata commit: {config['reference_commit']}.\n\n"
              f"Reference: {len(reference['mappings'])} file mappings, {len(reference['fragments'])} fragments. "
              f"Generated: {len(generated['mappings'])} file mappings, {len(generated['fragments'])} fragments.\n\n"
              + table(metrics) + "\n\n" + METHODOLOGY.split("\n", 1)[1] +
              "\n## Aliases and reviewed correspondences\n\n"
              + json.dumps(config["aliases"]) + f"\n\n{len(config['reviewed'])} documented candidate role pairs; "
              "only pairs present on both step-scoped sides and unused by exact matches receive credit. "
              "R/G IDs in comparison.csv are CSV data rows, not source line numbers.\n\n"
              + "## Source notes\n\n" + (notes or "No parser notes.") + "\n\n"
              + f"Reproduce: `python scripts/evaluate_{step.replace('-', '_')}.py`\n")
    save(package, base + "/README.md", report)
    save(package, "evaluation/METHODOLOGY.md", METHODOLOGY)
    for filename in ("evaluate_incremental.py", "normalize_ground_truth.py"):
        save(package, "scripts/" + filename, (ROOT / "scripts" / filename).read_bytes())
    wrapper = ("#!/usr/bin/env python3\nfrom pathlib import Path\nfrom evaluate_incremental import reproduce\n"
               "if __name__ == '__main__':\n"
               f"    reproduce(Path(__file__).resolve().parents[1], '{step}')\n")
    save(package, f"scripts/evaluate_{step.replace('-', '_')}.py", wrapper)


def reproduce(repo, step, destination=None):
    global ROOT
    ROOT = repo
    norm.ROOT = repo
    destination = destination or repo
    config = json.loads((destination / f"evaluation/results/{step}/run.json").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory(prefix="incremental-reproduce-") as name:
        parser = Path(name)
        compile_parser(parser)
        reference, rb = reference_snapshots(config, parser)
        gb = project_snapshot(config["before_commit"], parser)
        full = project_snapshot(config["commit"], parser)
        generated = norm.incremental_snapshot(full, gb)
        metrics, comparisons, _ = evaluate(config, reference, generated, rb, gb)
        assert sha(csv_bytes(FRAGMENT_FIELDS, reference["fragments"])) == config["reference_fragments_sha256"]
        assert sha(csv_bytes(FRAGMENT_FIELDS, generated["fragments"])) == config["generated_fragments_sha256"]
        package_run(destination, config, reference, generated, metrics, comparisons)
    print("Reproduced " + config["branch"])


def compile_parser(path):
    source = path / "ExtractStatements.java"
    source.write_text(norm.JAVA_PARSER, encoding="utf-8")
    subprocess.run(["javac", "-encoding", "UTF-8", "-d", str(path), str(source)], check=True)


def reference_snapshots(config, parser):
    # Read benchmark oracle from its immutable reference commit, including when
    # reproducing in an evaluation worktree without current main's metadata.
    with tempfile.TemporaryDirectory(prefix="reference-metadata-") as name:
        temp = Path(name)
        for step in (config["step"], f"step-{int(config['step'][-3:])-1:03}"):
            if step == "step-000":
                continue
            base = f"benchmark/steps/{step}/"
            for suffix in ("step.json", "ground-truth/.feature-model", "ground-truth/.feature-to-file", "ground-truth/.feature-to-folder"):
                save(temp, base + suffix, git("show", config["reference_commit"] + ":" + base + suffix))
        after = norm.normalize_ground_truth_snapshot(temp / f"benchmark/steps/{config['step']}/step.json", parser)
        previous = int(config["step"][-3:]) - 1
        before = norm.normalize_ground_truth_snapshot(temp / f"benchmark/steps/step-{previous:03}/step.json", parser) if previous else dict(source={}, model="", mappings=[], folders=[], fragments=[], commit=config["before_commit"])
    return norm.incremental_snapshot(after, before), before


def prepare(output, review_file=None, series=("base", "v2")):
    norm.ROOT = ROOT
    runs = selected_runs(series)
    new_series_only = tuple(series) == ("v2.01",)
    reference_commit = git("rev-parse", "HEAD").decode().strip()
    overrides = json.loads(review_file.read_text(encoding="utf-8")) if review_file else {}
    all_source, all_averages, transfers, summaries, saved_reviews = {}, {}, [], [], {}
    with tempfile.TemporaryDirectory(prefix="incremental-parser-") as name:
        parser = Path(name)
        compile_parser(parser)
        references, baselines = {}, {}
        for number in range(1, 16):
            step = f"step-{number:03}"
            full = norm.normalize_ground_truth_snapshot(ROOT / f"benchmark/steps/{step}/step.json", parser)
            references[number] = full
            before = references.get(number-1, dict(source={}, model="", mappings=[], folders=[], fragments=[]))
            delta = norm.incremental_snapshot(full, before)
            for filename, fields, records in (("file_mappings.csv", ["file", "feature"], delta["mappings"]),
                                              ("fragments.csv", FRAGMENT_FIELDS, delta["fragments"])):
                save(output / "main", f"evaluation/ground_truth/{step}/{filename}", csv_bytes(fields, records))
            if delta["folders"]:
                save(output / "main", f"evaluation/ground_truth/{step}/folder_mappings.csv",
                     csv_bytes(["folder", "feature"], delta["folders"]))
        for run in runs:
            step, number = run["step"], int(run["step"][-3:])
            metadata = json.loads((ROOT / f"benchmark/steps/{step}/step.json").read_text(encoding="utf-8"))
            before_commit = git("rev-parse", metadata["before_version"] + "^{commit}").decode().strip()
            if git("merge-base", "--is-ancestor", before_commit, run["commit"]) != b"":
                raise ValueError("Unexpected merge-base output")
            if before_commit not in baselines:
                baselines[before_commit] = project_snapshot(before_commit, parser)
            gb = baselines[before_commit]
            full = project_snapshot(run["commit"], parser)
            generated = norm.incremental_snapshot(full, gb)
            rb = references.get(number-1, dict(source={}, model="", mappings=[], folders=[], fragments=[]))
            reference = norm.incremental_snapshot(references[number], rb)
            aliases, reviewed = existing_review(run)
            override = overrides.get(run["branch"], {})
            aliases.update(override.get("aliases", {}))
            reviewed.extend(override.get("reviewed", []))
            reviewed = list({(tuple(pair["reference"]), tuple(pair["generated"])): pair
                             for pair in reviewed}.values())
            retired = sorted(model_sets(rb["model"])[0] - model_sets(reference["model"])[0])
            # Include ALL markers, including orphan markers that emit no statement.
            all_refs = {(p, f) for p, text in full["source"].items() for token in re.finditer(
                norm.comment_tokens(Path(p).suffix[1:]), text) if token[0].startswith(("/*", "//"))
                for _, f in norm.MARKER.findall(token[0])}
            all_refs |= set(full["mappings"]) | set(full["folders"])
            config = {**run, "scope": SCOPE, "reference_commit": reference_commit,
                      "before_version": metadata["before_version"], "after_version": metadata["after_version"],
                      "before_commit": before_commit, "aliases": aliases, "reviewed": reviewed,
                      "review_notes": override.get("notes", []),
                      "retired_features": retired, "all_generated_references": sorted(all_refs),
                      "reference_fragments_sha256": sha(csv_bytes(FRAGMENT_FIELDS, reference["fragments"])),
                      "generated_fragments_sha256": sha(csv_bytes(FRAGMENT_FIELDS, generated["fragments"]))}
            metrics, comparisons, alignment = evaluate(config, reference, generated, rb, gb)
            used_roles = {(tuple(reference["fragments"][r]), tuple(generated["fragments"][g]))
                          for r, g, reason in alignment if reason.startswith("Reviewed role correspondence:")}
            config["reviewed"] = [pair for pair in reviewed
                                  if (tuple(pair["reference"]), tuple(pair["generated"])) in used_roles]
            saved_reviews[run["branch"]] = dict(commit=run["commit"], aliases=aliases,
                                               reviewed=config["reviewed"], notes=config["review_notes"])
            package = output / run["branch"]
            package_run(package, config, reference, generated, metrics, comparisons)
            for path in package.rglob("*"):
                if path.is_file() and path.relative_to(package).parts[0] in ("scripts", "evaluation"):
                    transfers.append(dict(source=str(path), destination=str(Path(run["worktree"]) / path.relative_to(package)), sha256=sha(path.read_bytes()),
                                          before_sha256=sha((Path(run["worktree"]) / path.relative_to(package)).read_bytes()) if (Path(run["worktree"]) / path.relative_to(package)).exists() else None))
            data = csv_bytes(METRIC_FIELDS, metrics)
            records = [{"branch": run["branch"], "step": step, "source_head_commit": run["commit"],
                        "evaluated_source_commit": run["commit"], "source_metrics_sha256": sha(data), **m} for m in metrics]
            all_source.setdefault(run["series"], []).extend(records)
            matched_r, matched_g = {r for r, _, _ in alignment}, {g for _, g, _ in alignment}
            pending = {"config": config,
                       "reference": [{"id": i+1, "record": row} for i, row in enumerate(reference["fragments"]) if i not in matched_r],
                       "generated": [{"id": i+1, "record": row} for i, row in enumerate(generated["fragments"]) if i not in matched_g]}
            save(output, run["branch"] + "/unmatched.json", json.dumps(pending, indent=2) + "\n")
            save(output, run["branch"] + "/snapshots.json", json.dumps(dict(reference=reference, generated=generated), indent=2) + "\n")
            summary = dict(branch=run["branch"], reference_files=len(reference["mappings"]), generated_files=len(generated["mappings"]),
                           reference_fragments=len(reference["fragments"]), generated_fragments=len(generated["fragments"]),
                           reviewed_tp=len(alignment), pending_reference=len(pending["reference"]), pending_generated=len(pending["generated"]))
            summaries.append(summary)
            print(json.dumps(summary), flush=True)
    for series, source in all_source.items():
        aggregate = averages(source, 14)
        all_averages[series] = aggregate
        base = f"evaluation/averages_{series}"
        save(output / "main", base + "/source_metrics.csv", csv_bytes(SOURCE_FIELDS, source))
        save(output / "main", base + "/averages.csv", csv_bytes(AVERAGE_FIELDS, aggregate))
        report = f"# {series}: 14-step averages\n\nScope: `{SCOPE}`. Highest numeric run per step, 001–014.\n\n" + table(aggregate)
        report += "\n\nSee [methodology](../METHODOLOGY.md). `source_metrics.csv` pins all inputs and their hashes.\n\n"
        report += "| Step | Selected branch | Implementation commit |\n| --- | --- | --- |\n"
        report += "\n".join(f"| {r['step']} | {r['branch']} | {r['commit']} |" for r in runs if r["series"] == series)
        report += f"\n\nReproduce averages from saved inputs: `python scripts/evaluate_incremental.py --averages-only --series {series}`.\n"
        if series == "v2.01":
            report += compare_v201(output / "main", aggregate)
        save(output / "main", base + "/README.md", report)
    if "base" in all_source and "v2" in all_source:
        save_comparisons(output / "main", all_source, all_averages)
    save(output / "main", "evaluation/METHODOLOGY.md", METHODOLOGY)
    review_name = "reviewed_correspondences_v2.01.json" if new_series_only else "reviewed_correspondences.json"
    save(output / "main", "evaluation/" + review_name, json.dumps(saved_reviews, indent=2) + "\n")
    save(output / "main", "evaluation/ground_truth/README.md", "# Step-specific ground truth\n\nSteps 001–015 contain only their post-step traceability contributions. See [methodology](../METHODOLOGY.md). Step 015 is excluded from averages because there are no corresponding runs. Reproduce: `python scripts/normalize_ground_truth.py`.\n")
    manifest = dict(scope=SCOPE, reference_commit=reference_commit, runs=runs, transfers=transfers, summary=summaries)
    if new_series_only:
        # Reference exports remain available for validation; install only the new
        # series so earlier results and their explanatory READMEs stay intact.
        manifest["main_install"] = [str(path.relative_to(output / "main")).replace("\\", "/")
                                    for path in (output / "main").rglob("*") if path.is_file()
                                    and ("averages_v2.01" in path.parts or path.name == review_name)]
    save(output, "manifest.json", json.dumps(manifest, indent=2) + "\n")
    return output


def install(output):
    manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    for run in manifest["runs"]:
        assert git("rev-parse", run["branch"]).decode().strip() == run["commit"], "Branch changed since preparation"
    # Validate all destinations before performing any mutation.
    for item in manifest["transfers"]:
        path = Path(item["destination"])
        assert (sha(path.read_bytes()) if path.exists() else None) == item["before_sha256"], "Destination changed since preparation: " + str(path)
        assert sha(Path(item["source"]).read_bytes()) == item["sha256"]
    for item in manifest["transfers"]:
        Path(item["destination"]).parent.mkdir(parents=True, exist_ok=True)
        Path(item["destination"]).write_bytes(Path(item["source"]).read_bytes())
    for path in (output / "main").rglob("*"):
        if path.is_file() and ("main_install" not in manifest or
                              path.relative_to(output / "main").as_posix() in manifest["main_install"]):
            save(ROOT, path.relative_to(output / "main"), path.read_bytes())
    print(f"Installed {len(manifest['runs'])} branch evaluations and selected series averages; no Git mutations.")


def averages_only(series=("base", "v2")):
    sources, aggregates = {}, {}
    for cohort in series:
        base = ROOT / f"evaluation/averages_{cohort}"
        source = read_rows(base / "source_metrics.csv")
        assert len({row["branch"] for row in source}) == 14
        for row in source:
            for key in ("tp", "fp", "fn"):
                row[key] = int(row[key]) if row[key] else None
            for key in ("precision", "recall", "f1"):
                row[key] = float(row[key]) if row[key] else None
        sources[cohort] = source
        aggregates[cohort] = averages(source, 14)
        save(base, "averages.csv", csv_bytes(AVERAGE_FIELDS, aggregates[cohort]))
        if cohort == "v2.01":
            compare_v201(ROOT, aggregates[cohort])
    if "base" in sources and "v2" in sources:
        save_comparisons(ROOT, sources, aggregates)
    print("Reproduced selected averages from pinned source snapshots.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare", type=Path, help="Prepare complete packages in a new temporary directory")
    parser.add_argument("--review-file", type=Path, help="Additional explicit aliases and reviewed role pairs")
    parser.add_argument("--install", type=Path, help="Install a previously prepared and reviewed package")
    parser.add_argument("--averages-only", action="store_true")
    parser.add_argument("--series", nargs="+", choices=("base", "v2", "v2.01"), default=["base", "v2"])
    args = parser.parse_args()
    if args.averages_only:
        averages_only(args.series)
    elif args.install:
        install(args.install)
    else:
        destination = args.prepare or Path(tempfile.mkdtemp(prefix="dataset-incremental-"))
        review_file = args.review_file
        review_name = "reviewed_correspondences_v2.01.json" if args.series == ["v2.01"] else "reviewed_correspondences.json"
        if review_file is None and (ROOT / "evaluation" / review_name).exists():
            review_file = ROOT / "evaluation" / review_name
        prepare(destination, review_file, args.series)
        print("Prepared at " + str(destination))


if __name__ == "__main__":
    main()
