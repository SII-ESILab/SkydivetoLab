# Constructor category coverage diagnostic

The first two real XRD construction attempts are preserved as negative development results. Both read the operational evidence and the attribution evidence. The operation text was not lost by extraction or omitted from the model's tool observations.

The unchanged pinned upstream [category validator](https://github.com/DeepAutonomy-AI/ScienceCUA/blob/5abfe956dcc7030556896d21f0c3a26442fb0e4b/app/knowledge_components/validation.py) creates task categories from direct children of the Evidence Tree root. Root-direct evidence is outside every category. The associated task prompt requires the exact category and evidence from that chapter. In both retained corpora, the only category was `Provenance and attribution`, containing E2; the seven operational instructions remained root-direct E1. Both stages read E1 and E2, then submitted only an attribution task.

Offline diagnostics use the actual pinned function, not a rewritten approximation:

- [Attempt 1 diagnostic](../../dist/research/sciencecua-category-diagnostic-20261219-1.json)
- [Attempt 2 diagnostic](../../dist/research/sciencecua-category-diagnostic-20261219-2.json)
- [Attempt 3 diagnostic](../../dist/research/sciencecua-category-diagnostic-20261219-3.json)

`scripts/audit_sciencecua_task_categories.py` verifies the clean upstream pin and artifact hashes, then emits category/evidence IDs, counts, source titles and retained-artifact bindings. It makes no model request and does not disclose raw conversations. The structural restriction does not establish a sole cause: the validator requires some in-category support, so mixed citations could pass; generation decisions and the declared inference adaptation also matter.

## Source-format development

![Retained source-structure diagnostics and all three construction decisions](../../dist/research/resource-construction-diagnostic.png)

The [v2 resource](resources/xrd-visible-1ce7e1b/xrd-visible-instructions-chapters-v2.html) adds only the editorial heading `XRD operation sequence` before the existing ordered list. Removing that exact heading recovers the original resource byte for byte. The seven instructions, source URL, attribution and license are unchanged. The original resource and both failed/irrelevant construction attempts remain immutable. No local checker rule, numeric recipe, model trace or evaluator feedback was added.

An offline parser and explicit structural-revision fixture verified that restoring the two visible H2 sections makes operation evidence eligible while preserving all source parts. That fixture is deterministic scaffolding, not a model-generated result or proof of usefulness.

The [third development plan](sciencecua-construction-development-20261219-3.json) was saved before inference. Candidate cap 4 and the 60-request / 1800-second / 60-second-per-request bounds match the second attempt. Future failure diagnostics additionally retain allowlisted class/kind/stage and numeric OS errno; no exception messages are retained. That logging change means this is not a single-variable controlled ablation.

The actual third constructor completed all 13 requests and exported one six-step operational Skill, with exact source-substring citations on every step. The [source-bound review](../../dist/research/sciencecua-construction-20261219-3.json) approved freezing it for declared development validation and a future separate component comparison. It is [library v1](libraries/xrd-resource-v1.json); there are no References. Construction success establishes neither successful target-UI execution nor a ScienceCUA benchmark score.

The source-format adaptation is post hoc on an already inspected small task. It is not a full manual, unseen-task transfer, native-API equivalence, execution-guided evolution, or a full ScienceCUA reproduction. The incomplete request in attempt 2 still has an unknown cause; new logging does not retroactively explain it.
