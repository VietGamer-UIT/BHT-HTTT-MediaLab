# Phase 3B — Intelligent Editing, Rendering & Media QA

**Implementation state:** integrated in the existing `lecture` pipeline; acceptance remains conditional on the latest CI run and real-footage review.  
**Branch:** `feat/phase-3b-editing-rendering`  
**PR:** #8 (stacked on the unmerged Phase 2 integration branch; not merged).  
**Scope:** Phase 3B only. No Phase 4, publishing automation, source-media deletion, cloud rendering or paid API integration.

## 1. Architecture and existing components

Phase 3B extends the existing local-first lecture editor; it does not create a second editor.

| Component | Responsibility |
|---|---|
| `lecture/cuts.py` | Deterministic silence/speech-aware proposals; transcript boundary protection; slide activity; static slide reading-time preservation; writing, academic explanation and section-transition rules; repeated sentence/CTA review suggestions. |
| `lecture/editing_contracts.py` | Edit proposal schema and strict source/output timeline validation. |
| `lecture/project.py` | Frame-based cut/keep/fast timeline, output-time mapping, FFmpeg/ffprobe subprocess timeout handling. |
| `lecture/join.py` | Multi-input video/image join, duration-weighted auto profile, slide/screen landscape preference, mixed-orientation normalization and original-source mapping. |
| `lecture/render.py` | FFmpeg part renderer, H.264 encoder probing, NVENC/AMF/x264 fallback, BHT intro/outro/watermark, audio assembly, Vietnamese SRT and post-render checks. |
| `lecture/thumbnail.py` | CPU frame sampling, exposure/contrast/sharpness scoring, diversity ranking, review-required fallback and image validation. |
| `lecture/verify.py` | Full decode, black-frame scan, duration check and source-speech retention checks with a bounded QA decode. |
| `lecture/publish.py` | Clip proposals/rendering, ASS captions, font fallback and package manifest. |
| `lecture/media_manifest.py` | Bridges the lecture editor's stage state, source-linked timeline, edit proposals, rendered files and QA back into the Phase 3A job manifest. |
| `lecture/stages.py`, `lecture/review.html` | Stage orchestration, approval gates and local human review UI. |
| `lib/branding.py`, `assets/branding/ban-hoc-tap-httt/brand.yaml` | Central BHT identity, logo, brand colors, intro/outro, watermark layout and font fallback. |

### Editing decisions

Every newly generated proposal carries:
- start/end time, proposal action, reason, confidence and evidence;
- a `pending` review state until a human approves or rejects it;
- a separate timeline action (`keep`, `cut` or `fast`) used by the renderer.

The proposal actions are `keep`, `cut_candidate`, `shorten`, `review`, `preserve_animation` and `preserve_explanation`.

Silence is not sufficient evidence for a cut. A transcript word intersecting a detected quiet span protects the span. Slide-mode content is preserved during both animation and static reading pauses. Academic explanation/formula/diagram and section-transition sentences receive preservation proposals. Repeated sentences and CTAs remain review-only. Long static footage is flagged for review rather than silently removed.

### Timeline invariants

The editor validates finite and increasing time ranges, source bounds, output ordering, source provenance and playback-speed synchronization. Project cut points outside the source are rejected instead of being silently clamped. Multi-source joins record original source IDs and timeline intervals so exported segments can be traced back to the input asset.

Output profiles:
- Vertical: 1080×1920.
- Landscape: 1920×1080.
- Square: 1080×1080.
- Auto: duration-weighted source orientation; slide/screen/lecture content prefers landscape to preserve legibility. Mixed-orientation inputs are normalized to the selected canvas.

### Rendering and resources

FFmpeg performs the media encode and post-render decode/QA. Remotion is used through the existing BHT branding-card renderer where the configured brand asset is not supplied as a video. NVENC and AMF are optional; x264 is the software fallback. No NVIDIA GPU is required for the fallback path.

The editor logs stage progress and the FFmpeg wrapper applies a bounded timeout. Failed partial render files are cleaned up. Working artifacts and successful render parts remain in the project workspace to support review/resume; they are not automatically deleted.

### Branding and Vietnamese subtitles

The BHT brand profile is the single source of truth for logo, palette, intro/outro and watermark placement. The clip-caption ASS renderer resolves an installed font from the configured font stack and wraps long captions. Captions use an outline/backing style for contrast. Main lecture subtitles remain an SRT sidecar with UTF-8 Vietnamese text; the pipeline preserves timestamp provenance (`asr_estimated` or `human_edited`) rather than claiming ASR timestamps were human-corrected.

A subtitle's presence and timing are validated against the rendered duration. SRT presence does not prove transcript semantic accuracy; a human still needs to listen and correct proper nouns, formulas and ambiguous speech.

### Thumbnail and QA

Thumbnail sampling rejects likely black/blank, severely under/over-exposed and low-contrast frames, ranks candidates on exposure/contrast/sharpness, and spaces candidates to avoid returning only adjacent moments. When no candidate survives or extraction fails, the system supplies a documented midpoint fallback for human review. A ranking or fallback never marks a thumbnail as approved.

Post-render QA checks video readability/decode, duration, video/audio stream duration alignment, output resolution, frame rate, black frames, speech retention, SRT cues and thumbnail file validity/dimensions/aspect ratio. Results are stored in the editor report and copied into the job manifest.

## 2. Run the workflows

### Install and preflight

Use the repository's existing Python and Remotion setup:

```bash
make install-dev
cd remotion-composer
npm ci
cd ..
python -m lecture doctor
```

FFmpeg/ffprobe must be available on PATH. Whisper/model installation is separate from rendering; no paid API is required. The editor can use its CPU encoder when hardware encoders are missing.

### Talking-head / Presenter

```bash
python -m lecture edit path/to/recording.mp4 --workflow talking-head
```

Flow: ingest and consent/order review → transcription and visual analysis → edit proposal review → optional privacy-mask review → render → clip review → package review. The review page is local. Keep or reject every proposal before approving the cuts stage.

### Lecture / Slide-based

```bash
python -m lecture edit path/to/lecture.mp4 --workflow lecture
```

Flow: ingest → speech/screen analysis → preserve animation and reading/explanation spans → review cuts → render landscape by default in auto mode → QA. A user may explicitly select vertical or square at ingest, but this can reduce slide readability and requires a deliberate review.

### Clip Factory

```bash
python -m lecture edit path/to/long-recording.mp4 --workflow clip-factory
```

The Clip Factory stage proposes topic-led clips from the edited timeline. Review each clip's start/end/title and verify that it is a complete, understandable thought before approving the clips stage. The clip render and upload package are downstream stages of the lecture editor; this is not yet a separate independent batch CLI.

### Hybrid event

```bash
python -m lecture edit path/to/event-assets-folder --workflow hybrid-event
```

The folder joiner accepts supported video and still-image inputs. Review source selection and order at ingest. The joiner normalizes mixed orientations to a chosen canvas and records original source mappings; the common editor then applies branding, audio assembly, subtitles, render and QA. Validate audio levels and transitions by watching/listening to the whole result.

### Non-browser and review commands

```bash
# Run until the next human approval gate without opening the browser
python -m lecture run path/to/input.mp4 --workflow lecture

# Continue/approve a stage using the project slug printed by the run command
python -m lecture approve <project-slug> cuts

# Reopen a stage for correction and re-review
python -m lecture reopen <project-slug> cuts
```

Stage names are `ingest`, `cuts`, `privacy`, `render`, `clips` and `package`; analysis is an automatic stage between ingest and cuts. When privacy masking is disabled in reviewed options, that stage is skipped. Approving a stage does not publish anything externally. The final package is a local folder for manual review/upload.

## 3. Manifest and review artifacts

The per-project `manifest.json` retains the Phase 3A job schema and adds:
- `editing.proposals` and `editing.timeline`;
- `rendering.artifacts` and subtitle timestamp provenance;
- `qa.status`, `qa.checks`, `qa.problems`;
- stage status and artifact references.

The package also writes `renders/package/media-manifest.json` with output properties, thumbnail candidate/selection state, quality checks and file sizes. The final manifest can be `completed` only after the package stage; a rendered video that still needs review is not marked as approved/published.

## 4. Tests and validation

Run:

```bash
make lint
make test-regressions
make test
cd remotion-composer
npm ci --ignore-scripts --no-audit --no-fund
npx tsc --noEmit
```

Test categories are reported separately:
- Unit: proposal metadata, silence/slide protection, timeline invariants, profiles, subtitle formatting, thumbnail scoring/fallback and manifest state.
- Synthetic integration: test media created by FFmpeg, source joins, encoder fallback, render and post-render QA. These validate software behavior on the CI runner, not the BHT workstation.
- Real rendering: a human-reviewed render using representative BHT source footage, Windows and/or Linux CPU path, GPU path if available, Vietnamese transcript review and audio/video watch-through. This is not satisfied by CI alone.

### Workflow acceptance snapshot

The table is intentionally conservative. A workflow is complete only after its focused tests, synthetic integration tests, manifest and human review are confirmed, and its real-render status is recorded.

| Workflow | Implementation | Unit tests | Integration tests | Real render | Status |
|---|---|---|---|---|---|
| Talking-head | Existing editor extended with review metadata, manifest and QA | Focused coverage; latest rerun pending | Synthetic render/QA coverage exists; latest rerun pending | Not run on BHT footage | Beta |
| Lecture | Slide animation/static reading and academic explanation preservation, landscape auto profile | Preservation and profile coverage; latest rerun pending | Synthetic slide/render validation not yet accepted as a real lecture pilot | Not run on BHT footage | Beta |
| Clip Factory | Proposal, review, vertical clip render and package stage | Caption/package contract coverage; clip end-to-end coverage incomplete | No dedicated end-to-end multi-clip integration sign-off yet | Not run on BHT footage | Prototype |
| Hybrid event | Multi-source join, orientation normalization, source map, branding/audio path | Mixed-profile and source-map contracts; latest rerun pending | Mixed-source synthetic integration exists in the legacy lecture suite; latest full-suite evidence pending | Not run on BHT event footage | Prototype |

## 5. Known limitations / Phase 4 handoff

Phase 3B does not claim:
- a real BHT Windows RTX 4060/NVENC render or measured GPU/CPU performance;
- transcript semantic correctness, speaker diarization accuracy or fully automatic speaker-pause detection;
- automatic content understanding of every chart/formula/slide animation;
- a separate Clip Factory batch API with isolated end-to-end recovery;
- a production hybrid-event audio mixer with per-source manual gain automation;
- automated publication or consent verification beyond the human checklist.

Future work may reuse the proposal/timeline contract, source provenance mapping, manifest QA structure, profile resolver, branding loader, thumbnail ranking and review gate pattern. Those are handoff interfaces, not Phase 4 implementation.

No merge, deployment or publication is included in Phase 3B.
