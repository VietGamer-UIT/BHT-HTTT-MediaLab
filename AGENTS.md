# MediaLab — Shared Agent Entry Point

Use task-scoped context. Do **not** read the entire repository or the complete
`AGENT_GUIDE.md` for every message.

## Context loading

1. Identify the task before loading instructions.
2. Read the relevant pipeline manifest, stage skill, implementation and tests.
3. For local footage editing, start with `pipeline_defs/lecture-edit.yaml`,
   `skills/pipelines/lecture-edit/director.md` and the relevant `lecture/` module.
4. For academic explainer work, start with `pipeline_defs/bht-explainer.yaml`,
   the selected stage director, lesson schemas and Remotion/VideoCompose code.
5. For a tool/provider task, inspect `tools/tool_registry.py` and load only the
   matching `.agents/skills/<name>/SKILL.md`; do not enumerate all skills.
6. Consult only the relevant heading in `AGENT_GUIDE.md` and
   `PROJECT_CONTEXT.md`. Read either file in full only for a requested
   repository-wide architecture or operating-policy audit.

## Mandatory safety and product constraints

- Read `skills/meta/local-first-budget.md` before any AI/media provider or
  spend decision. Default external spend is **USD 0.00 / CAP**. No paid/cloud
  fallback without explicit approval and a scoped non-zero budget.
- Keep user-facing content and narration Vietnamese by default; preserve
  technical terms and never silently switch to an English voice.
- Human approval is required before publication. A render or QA pass is not
  publication approval.
- Do not merge, release, publish, deploy, delete important data/branches, change
  secrets or force-push without explicit authorization.
- Never claim tests, CI, or production readiness without recorded evidence.

## Cross-agent skills

`.agents/skills/` is canonical for shared technology skills. Where a same-named
Claude skill exists, `.claude/skills/` is a byte-identical mirror checked by
`tests/contracts/test_skill_mirror_integrity.py`.
