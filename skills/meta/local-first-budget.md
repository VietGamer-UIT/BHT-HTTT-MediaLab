# Local-First Budget and Provider Policy

## Default operating mode

MediaLab is designed to work without mandatory paid APIs. Use local, deterministic
capabilities wherever the repository and machine support them. The global default
budget and every shipped pipeline default are USD 0.00 under `BudgetMode.CAP`.
Do not interpret a selector's existence, an API key's presence, or a positive
historical estimate as permission to spend.

## Before a media task

1. Inspect the relevant pipeline manifest and current project budget.
2. Discover real local tool availability through the registry/preflight.
3. Prefer local FFmpeg, installed Whisper/ASR, Vietnamese Piper, Remotion or
   HyperFrames only when they are actually installed and validated.
4. Classify each proposed operation as:
   - **Local deterministic**: no external spend; proceed within the task's gates.
   - **Local probabilistic**: local model inference; disclose model/resource needs.
   - **External paid/provider**: any billable API, hosted GPU, hosted render,
     paid stock/media, cloud TTS/music/image/video or other metered service.
5. If a required local component is missing, stop and report the exact dependency.
   Do not silently switch to a cloud provider, paid API, English voice or remote
   renderer. Provide a local setup instruction when possible.

## Explicit external-spend opt-in

Before an external paid operation, present the exact tool, provider/model,
operation, estimate, maximum per-run cap, and a credible local alternative.
Obtain explicit user approval for the specific spend. Only then create a scoped
non-zero run budget and proceed through estimate → reserve → execute → reconcile.
An approval to use a tool does not automatically authorize an unlimited budget.
Do not raise the repository-wide default budget to bypass this gate.

Record the approved provider/model, estimate, cap and reason in the append-only
`decision_log`. If the provider/model/runtime changes, append a new decision
using the same category and subject. If the cap is exceeded, stop; do not switch
providers to evade it.

## Human review and publication

AI-generated proposals, machine-validated files, human-approved outputs and
published outputs are distinct states. A successful render or QA report is not
publication approval. Never upload, publish or distribute externally without
the dedicated human approval gate.

## Verification

- Zero-cost local operations must remain usable with a zero budget.
- Any positive-cost estimate must be rejected under the default cap.
- Pipeline manifests must not declare positive default budgets.
- Tests must verify both the blocking and zero-cost paths.
