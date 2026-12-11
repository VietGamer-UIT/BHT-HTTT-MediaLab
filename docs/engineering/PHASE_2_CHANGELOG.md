# MediaLab — Phase 2 Changelog

**Date:** 2026-12-11  
**Branch:** `fix/phase-2-ci-quality-hardening`  
**Base:** PR #6 head `e23356798c1bd82f3d440214c15c2387160a36cb`.

No merge, deploy, branch deletion or force-push is performed.

## CI state before changes

- Main SHA `d653d7f10551888dcd50617fd64bc1317a9a0a84`; run
  `48582119649` succeeded.
- PR #6 was open at `e23356798c1bd82f3d440214c15c2387160a36cb`.
- Latest run `48705973298`: one failed job. Compileall, review-page JS,
  Remotion install, TypeScript and lint smoke passed.
- Pytest: **3,046 passed, 17 skipped, 1 failed, 14 subtests passed**.
- Sole failure: test expected `"not stored"`; fixture correctly said
  `"no private footage is stored in the repository"`.

## Historical eight-failure verification

The earlier run `48596521099` reported 3,025 passed / 17 skipped / 8 failed.
All eight named failures were verified PASS in latest PR #6 logs: BHT planning,
compose runtime, theme contrast, slide motion in silence, silent pause, DOCX
image-only handling, duration-weighted profile and thumbnail scoring. Those
areas were not blindly rewritten.

## Changes

| Area | Root cause | Change | Test | CI state |
|---|---|---|---|---|
| Golden scenario | Assertion expected a synonym | Assert exact privacy statement | Golden portability | Pending |
| BHT runtime | Adapter hardcoded Remotion | Require explicit approved runtime; reject unsupported choices before render | BHT lesson tests | Pending |
| BHT skills/manifest | Docs implied broader compatibility than adapter | State Remotion-only support and stop conditions | Runtime contracts | Pending |
| Project paths | Project ID became arbitrary path component | Validate slug and resolved containment | Reliability tests | Pending |
| Observability | No durable run correlation or recovery context | Privacy-safe JSONL stage events | Reliability tests | Pending |
| Static analysis | Lint compiled only four files | Add Ruff, scoped Mypy and compileall | CI lint/type step | Pending |
| Fast feedback | Full suite only | Focused regression lane before full suite | `make test-regressions` | Pending |

## Not claimed complete

No Windows 10/11 + RTX 4060, CUDA/NVENC, real Whisper/Piper quality or real
BHT footage run was executed here. Mypy is scoped, not whole-repository strict
typing. BHT Explainer remains Remotion-only in this adapter release; HyperFrames
compatibility is not claimed. Ubuntu CI does not replace a Windows pilot or
human watch-through.

## Reproduction

```bash
make lint
make test-regressions
make test
make test-contracts
cd remotion-composer
npm ci --ignore-scripts --no-audit --no-fund
npx tsc --noEmit
```

Results are updated only after GitHub reports them for the exact commit.
