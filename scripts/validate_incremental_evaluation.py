#!/usr/bin/env python3
"""Independently check prepared series packages, without installing or Git writes."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import statistics


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rows(path):
    return list(csv.DictReader(io.StringIO(path.read_text(encoding="utf-8-sig"))))


def number(value):
    return float(value) if value != "" else None


def check(actual, expected):
    actual = number(actual)
    assert (actual is None) == (expected is None), (actual, expected)
    if actual is not None:
        assert math.isfinite(actual) and abs(actual-expected) < 1e-12, (actual, expected)


def ratio(a, b):
    return a/b if b else None


def validate(package):
    manifest = json.loads((package / "manifest.json").read_text())
    series = {r["series"] for r in manifest["runs"]}
    assert len(manifest["runs"]) == 14 * len(series)
    assert len({r["branch"] for r in manifest["runs"]}) == len(manifest["runs"])
    sources = defaultdict(list)
    for run in manifest["runs"]:
        branch, step = run["branch"], run["step"]
        base = package / branch / "evaluation"
        config = json.loads((base / f"results/{step}/run.json").read_text())
        assert config["scope"] == "step_delta_v1" and config["commit"] == run["commit"]
        assert digest(base / f"ground_truth/{step}/fragments.csv") == config["reference_fragments_sha256"]
        assert digest(base / f"generated/{step}/fragments.csv") == config["generated_fragments_sha256"]
        for filename in ("fragments.csv", "file_mappings.csv"):
            assert (base / f"ground_truth/{step}/{filename}").read_bytes() == (package / f"main/evaluation/ground_truth/{step}/{filename}").read_bytes()
        reference = [tuple(r[k] for k in ("file", "context", "statement", "feature"))
                     for r in rows(base / f"ground_truth/{step}/fragments.csv")]
        generated = [tuple(r[k] for k in ("file", "context", "statement", "feature"))
                     for r in rows(base / f"generated/{step}/fragments.csv")]
        ledger = rows(base / f"results/{step}/comparison.csv")
        metrics = rows(base / f"results/{step}/metrics.csv")
        assert len({r["metric"] for r in metrics}) == len(metrics) == 14
        by_metric = defaultdict(list)
        for r in ledger:
            by_metric[r["metric"]].append(r)
        aliases = config["aliases"]
        reviewed = {(tuple(p["reference"]), tuple(p["generated"])) for p in config["reviewed"]}
        for metric in metrics:
            name = metric["metric"]
            counts = [metric[k] for k in ("tp", "fp", "fn")]
            if not any(counts):
                assert all(metric[k] == "" for k in ("precision", "recall", "f1"))
                assert not by_metric[name]
                continue
            assert all(counts)
            tp, fp, fn = map(int, counts)
            assert min(tp, fp, fn) >= 0
            if metric["status"] == "count_check":
                assert all(metric[k] == "" for k in ("precision", "recall", "f1"))
            else:
                for key, value in dict(precision=ratio(tp,tp+fp),recall=ratio(tp,tp+fn),f1=ratio(2*tp,2*tp+fp+fn)).items():
                    check(metric[key], value)
            observed = Counter(r["classification"] for r in by_metric[name])
            assert (observed["TP"], observed["FP"], observed["FN"]) == (tp,fp,fn), (branch,name)
            for record in by_metric[name]:
                if record["classification"] == "FP":
                    assert record["reference_record"] == "" and record["generated_record"] != ""
                if record["classification"] == "FN":
                    assert record["reference_record"] != "" and record["generated_record"] == ""
            if name.startswith("fragments_"):
                assert tp+fn == len(reference) and tp+fp == len(generated)
                seen_r, seen_g = set(), set()
                for record in by_metric[name]:
                    r, g = record["reference_id"], record["generated_id"]
                    if r:
                        index = int(r[1:])-1
                        assert index not in seen_r and list(reference[index]) == json.loads(record["reference_record"])
                        seen_r.add(index)
                    if g:
                        index = int(g[1:])-1
                        assert index not in seen_g and list(generated[index]) == json.loads(record["generated_record"])
                        seen_g.add(index)
                    if r and g:
                        rr, gg = reference[int(r[1:])-1], generated[int(g[1:])-1]
                        feature = gg[3] if name == "fragments_raw_names" else aliases.get(gg[3],gg[3])
                        assert rr[3] == feature
                        if record["reason"].startswith("Reviewed role correspondence:"):
                            assert (rr,gg) in reviewed and name == "fragments_reviewed_role_alignment"
                        else:
                            assert rr[:3] == gg[:3]
                if name != "fragments_reviewed_role_alignment":
                    canonical = lambda row: (*row[:3], aliases.get(row[3],row[3]) if name != "fragments_raw_names" else row[3])
                    expected_tp = sum((Counter(reference) & Counter(map(canonical,generated))).values())
                    assert tp == expected_tp
        metrics_sha = digest(base / f"results/{step}/metrics.csv")
        for record in metrics:
            sources[run["series"]].append({**record,"branch":branch,"step":step,"source_metrics_sha256":metrics_sha})
    for cohort in series:
        assert {r["step"] for r in manifest["runs"] if r["series"]==cohort} == {f"step-{i:03}" for i in range(1,15)}
        base = package / f"main/evaluation/averages_{cohort}"
        source = rows(base / "source_metrics.csv")
        assert len(source) == 14*14
        saved = {(r["branch"],r["metric"]):r for r in source}
        for record in sources[cohort]:
            expected = saved[record["branch"],record["metric"]]
            assert all(expected[k] == v for k,v in record.items())
        for aggregate in rows(base / "averages.csv"):
            items = [r for r in source if r["metric"] == aggregate["metric"]]
            assert len(items) == int(aggregate["runs_total"]) == int(aggregate["runs_with_metric"]) == 14
            for key in ("tp", "fp", "fn"):
                counts = [int(r[key]) for r in items if r[key] != ""]
                check(aggregate[key], sum(counts) if counts else None)
            for key in ("precision", "recall", "f1"):
                values = [float(r[key]) for r in items if r[key] != ""]
                assert int(aggregate[key+"_runs"]) == len(values)
                if aggregate["averaging"] == "macro":
                    expected = statistics.fmean(values) if values else None
                elif aggregate["metric"] in ("retired_feature_references","unknown_feature_references"):
                    expected = None
                else:
                    tp,fp,fn = [number(aggregate[k]) for k in ("tp","fp","fn")]
                    expected = None if tp is None else {"precision":ratio(tp,tp+fp),"recall":ratio(tp,tp+fn),"f1":ratio(2*tp,2*tp+fp+fn)}[key]
                check(aggregate[key], expected)
    for transfer in manifest["transfers"]:
        assert digest(Path(transfer["source"])) == transfer["sha256"]
    print(f"PASS: {len(manifest['runs'])} runs, {196*len(series)} metric rows, exact-match multiplicities, one-to-one evidence, all formulas and selected averages.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    validate(parser.parse_args().package)
