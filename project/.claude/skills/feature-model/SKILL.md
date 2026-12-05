---
name: feature-model-skill
description: Updates feature model based on user intent and the existing feature model
---

# Feature model syntax

The feature model reflects the logical dependencies and hierarchy between features.
The feature model MUST be created in a file called `.feature-model` in the project root.
If the `.feature-model` file doesn't exist, create it with the root feature named after the project.

Each feature is represented by its feature name in PascalCase.
An intendation represents the hierarchy between features, a child is indented one step from its parent.
The root feature should be named after the project.

## Feature identity and interpretation

- Each feature name must be unique across the whole model. Annotations and mappings use only the name, without its path in the tree. Before adding a feature, check whether its name or responsibility already exists anywhere in the tree.
- Understand a feature by its name, its parent branch, and the work it implements or is meant to implement. Do not assign code just because it uses similar words. Nested annotations do not mean that one feature is the parent of another. Sharing code does not by itself make one feature a child of another.
- If the same name appears more than once in the model, do not guess which feature an annotation means. Use the work each feature is meant to do to resolve the name. If different features need different names, update the model and the affected annotations and mappings together. Ask for clarification if it is still unclear which feature is meant.
- A feature in the model may not have code in the current version. Do not remove it just because no annotations mention it. Do not annotate unrelated code just to give every feature coverage. Remove a feature when the work it represents has actually been removed.

For a request with several actions, first list the observable behaviors in the working plan and compare them with the existing features. A single button or helper may support several distinct actions. Keep those responsibilities visible in the model instead of choosing feature names from the new helper's name. For genuinely new features, use the terms in the request and the project's existing vocabulary.

```text
Store
    Products
        AddProduct
        RemoveProduct
        UpdateProduct
    Staff
        ReportTime
        Authorization
    Customers
        Delivery
        Return
```

## Feature evolution

For an evolution request, record the intended result in the working plan before editing: the affected feature names that must remain or be added, their intended parent paths, and any names that must disappear. Keep this plan separate from the edited model so a mistaken edit does not become its own expected result. Distinguish a domain-feature change from an implementation-only refactor: moving code or sharing a helper does not by itself rename, merge, split, or reparent features.

| Change | Model and traceability update |
| --- | --- |
| Rename | Keep the responsibility and intended parent relationship; replace the feature identifier in its annotations and mappings, including references outside the files edited for behavior. Do not rename classes or stored data keys merely because a feature identifier changes. |
| Relocate | Change the intended parent relationship while retaining the feature identifier and its valid code associations. Check the resulting ancestor path rather than deriving the hierarchy from source folders. |
| Merge | For a genuine feature-identity merge, replace the retired identities with the merged identity throughout the model, annotations, and mappings. Keeping the old identities as children is a hierarchy restructuring, not an identity merge. A unified implementation may still support distinct domain features; retain them when that is what the request means. |
| Split | Identify the successor responsibilities and classify each affected old association accordingly. Assign multiple successors only when the code actually implements each one. Retain the old feature as a grouping concept only if it still has a justified meaning in the requested model; a split must not leave all successor work indistinguishably owned by the old identity. |
| Remove | Remove the retired identity and obsolete annotation/mapping references. Preserve shared behavior and compatibility or migration handling that is still required, assigning that code to the responsibilities that remain. |

Treat the model and affected annotations/mappings as one coherent change. Before finishing, compare the final model with the recorded names and parent paths. Pass the required and retired names to the annotation validator as described in the annotation skill. This must catch a retired name even if it was accidentally kept as a valid model node. Preserve unrelated branches and associations. Where the request leaves a genuine domain distinction unresolved, state the interpretation and resolve that ambiguity instead of inventing a universal merge or split policy.

## Example of feature model

```text
HumanResourcesManager
    User
        Payroll
        Authentication
    GoogleIntegration
    OtherFeature1
        ChildFeature1
    OtherFeature2
```

GoogleIntegration is a separate feature that affects the entire project, but reflects in the user authentication by only one line. Therefore it isn't a child of authentication, even though it looks like it from the feature annotations.
When removing Authentication, check whether GoogleIntegration still provides behavior elsewhere before deciding which implementation and feature associations can be removed. A dependency alone does not justify deleting separately used behavior.
