# Engineering harness reference: PStack

## Source verification

The public PStack plugin is hosted inside the `cursor/plugins` monorepo at
[`cursor/plugins/pstack`](https://github.com/cursor/plugins/tree/main/pstack).
Its plugin metadata identifies Lauren Tan as author and declares the MIT
license; the upstream README describes a task router with focused playbooks
and on-demand skills. This is a reference, not a required runtime dependency.

## Principles worth adapting

- Route a non-trivial task to a focused playbook instead of loading every skill.
- For bug fixes, reproduce first, trace the root cause, add regression coverage,
  verify the correction, and inspect the final diff.
- Keep a task ledger with concrete completion evidence and explicit blockers.
- Keep commits small and independently reviewable.
- Evaluate workflow changes against a baseline or controlled replay, rather than
  relying on a model's self-assessment.
- Parallelize only independent work with clear ownership and a shared validation
  boundary; do not spawn agents for work that is cheaper to do sequentially.

## Deliberately not copied

- Cursor-only slash commands and plugin runtime hooks.
- Fixed model names, model routing assumptions, or paid-provider defaults.
- Cursor cloud-agent, watcher, automation or merge workflows.
- Any behavior that bypasses MediaLab's human publication gate or zero-spend
  default.

No PStack source code or skill text is vendored by this document. If a future
change copies a substantial portion of upstream content, preserve the upstream
MIT copyright and license notice.
