# Acknowledgments and provenance

Agentic Workflow combines an academic design model, published engineering approaches, upstream software and project-specific practices. Attribution describes the source of an idea or implementation, not evidence that every adaptation works. This is a living record of the major verified influences, not an exhaustive dependency or license inventory.

| Source | Contribution and relationship |
| --- | --- |
| F. P. E. Prévot, [AI Alchemy: Exploring opportunities for generative AI in new product development](https://repository.tudelft.nl/record/uuid%3A16bcc363-a914-49a4-9fb2-6ba30dd76166), TU Delft, 2025 | Original Frame–Propose–Evaluate design model, adapted to software-engineering reasoning in Delivery Loop. The thesis concerns design practice, not a coding-agent benchmark. |
| Lauren Tan (@poteto) and the Grok Bot engineering team, [All Code Is Slop (Except Mine)](https://ai.engineer/code/2026/talks/lauren-tan) | Dune's architecture-first approach, canonical paths, deterministic checks, architectural gardening, and a near-ban on comments. Our DUNE engineering contract and Architecture Gardener adapt these ideas; they do not contain or reproduce Grok Bot's internal Dune framework. |
| Lauren Tan, [The verification skill and the feature map](https://x.com/poteto/status/2082874054483255805) ([transcript mirror](https://poteto.fyi/en/prompts/the-verification-skill-and-the-feature-map/)) and [The Complete Guide to pstack, Part 1](https://poteto.fyi/en/articles/the-complete-guide-to-pstack-pt-1/) | Feature navigation and verification from the user's perspective, maintained as the product changes. Product Passport adapts these concepts and extends the map to source ownership, dependencies and release evidence. |
| Microsoft, [FreeHand](https://github.com/microsoft/FreeHand) | Minimal agent harness and model autonomy; informs evaluation of lean standing instructions. Agentic Workflow is not the FreeHand runtime. |
| Dietrich Gebert, [Ponytail](https://github.com/DietrichGebert/ponytail) | Minimal-solution engineering; optional pinned upstream Claude Code plugin in the Lean + native Ponytail profile. |
| [blader/humanizer](https://github.com/blader/humanizer) and [Wikipedia's WikiProject AI Cleanup](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing) | Humanizer skill and its catalog of AI writing patterns. The repository's Humanizer skill declares MIT licensing; preserve upstream notices and verify the exact imported revision and license text before any consolidation. |
| Cerebras, [How We Built Our Knowledge Base](https://www.cerebras.ai/blog/how-we-built-our-knowledge-base) | Published architecture reference for the Knowledge Base Builder skill; see its local sources reference for interpretation and limitations. |
| [21st.dev](https://github.com/21st-dev/claude-code-plugin) | Pinned third-party UI plugin integration, distinct from the project's own skills. |

## Project contribution

Agentic Workflow adapts these ideas into standing instructions, specialist skills, project-owned product maps, optional checks, host-specific distribution and synchronization, and an evaluation harness. The learning and promotion process combines lessons from engineering work with published approaches. A technique's presence in the project is not proof of its benefit; report empirical findings for the exact task, model, treatment and environment tested.

## Attribution and maintenance

- Credit published ideas at their point of use; distinguish inspiration, adaptation and imported code.
- Preserve upstream copyright and license notices. Consult the pinned upstream revision and the applicable license before redistributing or modifying third-party software.
- Do not infer direct copying or historical priority solely from conceptual similarity or a later publication. The sources above explain the intellectual relationships; exact import history and the remaining skill-level provenance need separate review.
- Keep the README concise; maintain this record and relevant canonical references when sources or integrations change.
- Never put private project evidence, client details or secrets in this public repository.
