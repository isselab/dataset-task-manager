# Step-specific normalized ground truth

Scope: step_delta_v1. Each step contains only post-step contributions relative to its declared starting version. Unchanged inherited associations are excluded. See ../METHODOLOGY.md for comparison and averaging rules.

Each step contains file_mappings.csv and fragments.csv. Folder mappings are saved as folder_mappings.csv only when present; all current inputs are empty.

Fragments contain file, context, statement, feature. Paths are relative to project/. Java statements use JDK parser formatting and collapsed whitespace outside literals. CSS fragments are property declarations, with their selector as context.

A fully covered control statement includes its body. When coverage changes inside a control statement, covered child statements are exported separately. Per feature, containing statements suppress duplicate child coverage. A line marker on a multiline statement covers that whole statement. Repeated independent statements remain separate rows. Explicitly line-annotated imports/method headers are retained as declaration text when no executable statement occupies that line.

File mappings are explicit benchmark mappings; fragments can additionally be projected onto (file, feature) pairs for file-level comparison. Parent features are not propagated to code. Empty benchmark mappings are not filled from source. Malformed unmatched end markers are reported and ignored; their start is never inferred. Unannotated implementations are not assigned features.

Statement text handles formatting and line wrapping; rewritten implementations still require a separate semantic alignment rule. Inline source annotations remain subject to manual ground-truth review.

Reproduce with: python scripts/normalize_ground_truth.py

| Step | Version | File pairs | Fragment pairs | Source commit |
| --- | --- | ---: | ---: | --- |
| step-001 | v001 | 2 | 11 | c296e608ebd6cc1d897f0ec6106d5ecb4dea4931 |
| step-002 | v002 | 2 | 37 | bf7d7ebd8cb4c83e1cfd6264bfa2ebe169f2c067 |
| step-003 | v003 | 2 | 43 | d434a9f2080770af36a8f62553c9fe4d1a8c52ac |
| step-004 | v004 | 2 | 11 | 3572bcffc34ae402c12abb50000b8f1fff5d8224 |
| step-005 | v005 | 8 | 7 | 2bc7fa31dfb9e9142c289e284469de8a6e02ae1d |
| step-006 | v006 | 7 | 62 | 591fddd4b4f6ed1447853358d3181662d96d499a |
| step-007 | v007 | 2 | 9 | 9445b35274f51f768164d8cac360ce99838df8ed |
| step-008 | v008 | 1 | 22 | 00d2baee326744d7b92bc2c33b280be2e049acc4 |
| step-009 | v009 | 2 | 8 | 8dab0c2894a983a256b8d9a3b3bb54f0f04cf528 |
| step-010 | v010 | 0 | 19 | 45dcb46407d1cda4237e245464ce7b16e820b41e |
| step-011 | v011 | 7 | 70 | 611d2f4116cd7ee1848583d08ec8d3116d475580 |
| step-012 | v012 | 9 | 21 | 3059f276e9eb2b0081223af70abae7ead64f10ac |
| step-013 | v013 | 10 | 40 | a56735e20074e620e288a80263031b483dce861c |
| step-014 | v014 | 6 | 42 | efd115ce5b5247cdbf43582449586fd08bb754c7 |
| step-015 | v015 | 10 | 41 | d94ec8cd7ccc5091791f779a5e48d4ccdc10574f |

## Source issues requiring review

- step-006: Benchmark feature hierarchy differs from tagged project hierarchy; benchmark model used for feature validation.
- step-010: Ground-truth .feature-to-file is empty; file_mappings.csv contains only its header. No project mappings substituted.
- step-012: src/main/java/repository/JsonFileStore.java: Unmatched &end[PersistSubtasks] at source line 69; ignored marker, no missing start inferred.
- step-013: src/main/java/repository/JsonFileStore.java: Unmatched &end[PersistSubtasks] at source line 68; ignored marker, no missing start inferred.
- step-014: src/main/java/repository/JsonFileStore.java: Unmatched &end[PersistSubtasks] at source line 73; ignored marker, no missing start inferred.
- step-015: src/main/java/repository/JsonFileStore.java: Unmatched &end[PersistSubtasks] at source line 73; ignored marker, no missing start inferred.
