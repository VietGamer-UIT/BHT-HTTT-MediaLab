# MediaLab — CI and Test Strategy

## Goals

CI catches deterministic software defects early while keeping hardware/model
checks separate. A green Ubuntu run is not proof a real BHT video was watched.
Default CI must not call paid providers, fetch large models, upload footage or
publish content.

## Developer commands

```bash
make install-dev
make lint
make test-regressions
make test
make test-contracts
cd remotion-composer
npm ci --ignore-scripts --no-audit --no-fund
npx tsc --noEmit
```

## Static analysis

- `compileall`: lecture package, observability helper and BHT lesson adapter.
- Ruff: syntax, pyflakes and high-signal correctness rules on maintained
  lecture/BHT modules and regression tests; no repository-wide reformat.
- Mypy: type-checks the observability helper and BHT adapter.
- TypeScript: Remotion project, checked with `tsc --noEmit`.
- Pytest markers distinguish media, GPU, local-model, AI-evaluation and slow
  work. GPU/model tests belong in opt-in or dedicated environments.

## Test layers

| Layer | Evidence |
|---|---|
| Unit | Parsing, timeline math, pure scoring and validators |
| Integration | FFmpeg, FastAPI, filesystem and pipeline interactions |
| Contract | Manifest, schema, skill, runtime and theme consistency |
| Regression | `make test-regressions` |
| Media processing | Synthetic FFmpeg/ffprobe inputs |
| AI evaluation | Golden scenarios and quality-oriented tests |
| Human acceptance | Real footage, Vietnamese narration/subtitles, consent and watch-through |

## Runner boundaries

| Check | Default Ubuntu CI | Special environment |
|---|---|---|
| Python compile/lint/type | Yes | None beyond dev dependencies |
| Schema and contract tests | Yes | Synthetic/local fixtures |
| Remotion TypeScript | Yes | Node 24 + npm lockfile |
| FFmpeg synthetic media | Yes | Ubuntu FFmpeg |
| CUDA/NVENC/Whisper GPU | No | Windows/NVIDIA machine |
| Large Whisper/Piper quality | No | Local models + Vietnamese reviewer |
| Real footage and consent | No | Human-approved pilot |
| Full render/watch-through | No | Windows + human reviewer |
| Paid/live providers | Never by default | Explicit approval only |

## Reliability and observability

Lecture stage events are appended to
`projects/<project-id>/logs/medialab-events.jsonl`. Each event carries job and
project IDs, module, stage, status/event, duration, exception class and next
action. Input summary is allowlisted to extension, bytes and item count.
Paths, filenames, transcript text, exception messages, provider payloads and
credentials are excluded. If logging is unavailable, editing continues with
a warning.

Project IDs are validated as canonical path components and resolved project
directories must remain direct children of the projects root.

## CI failure handling

1. Identify the exact workflow run, head SHA, failed job and step.
2. Read full failure context and reproduce the smallest failing test.
3. Decide whether implementation or test violates the contract.
4. Keep/add a regression assertion and fix the root cause.
5. Run focused tests, lint/type checks and the full suite.
6. Inspect diff for weakened assertions, unrelated changes, secrets or media.
7. Re-run CI for the exact commit under review.

Skipped tests require an explicit environmental reason. Hardware/model tests
belong in separate jobs rather than being skipped opportunistically.

## Release evidence

A BHT pilot report must record machine/software versions, source category and
consent state, output ratio, encoder, duration, subtitle/audio checks, privacy
review, limitations and reviewer sign-off. Never attach private media,
transcripts or secrets to public CI.
