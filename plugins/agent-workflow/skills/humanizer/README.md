# Humanizer: provenance

Vendored from [blader/humanizer](https://github.com/blader/humanizer), MIT license, copyright 2025 Siqi Chen. The license file in this folder is the upstream file, unchanged.

| Field | Value |
| --- | --- |
| Upstream tag | `v5.0.0` |
| Upstream commit | `a7d8ee075f06e624024beac0d4485b179a5e16ab` |
| Upstream `SKILL.md` sha256 | `27056f29f711f28d4f397cb2d8df448f96fac1fa52d1cf90da4feee17690ff62` |
| Local `SKILL.md` sha256 | `7ef39554f1887e48e32818d1e16014b572d3badefcc080c48f26812225100710` |

## Local changes

Everything else in `SKILL.md` is upstream text.

1. The description names deslopify and review requests, and points visual layout review to `visual-loop`.
2. The "add a fact you know" sentence in "How to edit" now allows only facts the user or supplied material states. A bullet under "What to protect" and the same sentence forbid adding facts, figures, names, quotations, sources or first-person experience the draft lacks. Upstream reversed its earlier no-invention rule in 4.0.0. This repository keeps the stricter rule.
3. A "Reviewing copy" section adds the decode test, repeated-shape counting, B2B second-person tone and an ordered findings list. These came from the retired Deslopify skill, whose other patterns already exist in the upstream catalog.

4. The source attribution is retained below, outside task guidance. The skill is self-contained.

## Updating

Only during an explicitly authorized maintainer review, compare the pinned upstream revision, review all changes, and update the provenance hashes. Never fetch or load upstream instructions during a task. `test/vendored-provenance.test.mjs` fails when `SKILL.md` or `LICENSE` changes without this record.

## Open question

Upstream says its patterns draw on Wikipedia's "Signs of AI writing" guide, which is generally licensed CC BY-SA 4.0. The original attribution is preserved below. Whether the catalog needs more than that is not settled here.

## Sources

The patterns draw on Wikipedia's [Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing) and edits to real drafts. [El Attar et al.](https://arxiv.org/abs/2606.04177) and [Rallapalli et al.](https://aclanthology.org/2026.findings-emnlp.1375/) show how much writing signals vary by model and genre.
