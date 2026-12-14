# OpenAS plugin resources

[中文](README.md) | English

Load this directory from your target project with `claude --plugin-dir /absolute/path/to/OpenAS/plugins/openas`. Its manifest is [.claude-plugin/plugin.json](.claude-plugin/plugin.json). Run `/reload-plugins` after local edits. Installation and update commands are in the English section of repository-root `README.md`.

- **12 roles:** [English role instructions](references/en/agents), with original registration files in [agents](agents). Claude uses names such as `openas:cto`; adding roles does not automatically add them to Codex routes.
- **80 skills:** repository-root `docs/skills.en.md`, with `SKILL.md` discovery entry points and `SKILL.en.md` companions in [skills](skills). IDs/commands do not change by language. Upstream REA already uses English and is preserved.
- Agent information interfaces and scoped simplification: [agent-experience](skills/agent-experience/SKILL.en.md) and [code-simplification](skills/code-simplification/SKILL.en.md).
- [Language policy](references/language.md): explicit preference first, otherwise the task language; preserve existing artifact language unless translation is requested. Machine-readable identifiers stay unchanged.
- [Team contract](references/team-contract.en.md), [project adaptation](references/project-context.en.md), and [implementation readiness](references/implementation-readiness.en.md).
- [Workflow guide](workflows/README.en.md): optional sequential Codex CLI adapter and separate JS host template.
- [Memory](memory/README.en.md): consumer-project `.openas/memory/`, with reviewed evidence and lifecycle boundaries; English storage and learning references are available.

Available optional integrations include Playwright, GitHub and Context7; their detailed [guides](integrations/README.en.md) and [quick start](integrations/QUICKSTART.en.md) are available in English. No automatic hooks, MCP servers or background watchers are installed. Reading a skill does not install tools or grant execution rights. Reuse the target project's stack, layout and checks; examples/historical reports do not become project facts.

- Polish existing English prose with [humanizer](skills/writing/humanizer/SKILL.en.md) and Chinese prose with [humanizer-zh](skills/writing/humanizer-zh/SKILL.en.md).

- [Office routing](skills/office/SKILL.en.md) separates DOCX/XLSX, existing PPTX authoring, rendering, PDF export and recalculation; system tools are optional environment dependencies.

- [PDF text extraction](skills/pdf-extraction/SKILL.en.md): selected/full-page TXT/JSON with physical page/hash provenance and separate empty/error records; no automatic OCR.

- [Shared evidence policy](references/evidence-policy.en.md): bind claims to evidence and object versions, label unverified work and revalidate stale evidence. All project-owned roles/skills reference this policy; vendor REA remains unchanged.

## Software reconstruction

Use [software-reconstruction](skills/software-reconstruction/SKILL.en.md) to turn authorized observations into an independent specification, implementation and trusted comparisons. The native entry point is `python workflows/reconstruct.py --help`. This adapts Craft Anything methodology without its runtime or a submodule. Unknowns, reference integrity and idle-builder budgets remain explicit.

## Decisions, specifications, and specialists

- Use [decision-mapping](skills/decision-mapping/SKILL.en.md), [spec-driven-development](skills/spec-driven-development/SKILL.en.md), and [writing-plans](skills/writing-plans/SKILL.en.md) as needed for uncertainty, contracts, and verifiable slices.
- [security-review](skills/security-review/SKILL.en.md) adds optional deep-audit records; technical-research and interaction-design absorb research notes and motion methods.
- Explicit `capabilities` select React composition, Remotion media, Neon, or Azure messaging; see [workflow-routing](skills/workflow-routing/SKILL.en.md).
- See [pinned sources, terms, and mappings](references/skill-methods/NOTICE.md). Packaging does not establish live-service or native-client acceptance.
