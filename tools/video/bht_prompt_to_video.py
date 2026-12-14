"""Local prompt/document-to-lesson entry point for BHT Explainer.

The command creates a draft and review artifacts only. It never renders,
publishes, uploads, downloads a model, or approves content.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from tools.video.bht_explainer_pipeline import prepare_pipeline, validate_lesson_contract
from tools.video.bht_script import ready_lesson
from tools.video.bht_intake import (
    GPU_HELP,
    VISION_MODEL,
    build_intake_scaffold,
    collect_intake,
    draft_lesson_guided,
    draft_lesson_with_ollama,
    ollama_unload,
    ollama_uses_gpu,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Create a source-traceable local BHT Explainer draft from a prompt and documents."
    )
    parser.add_argument("--prompt", default="", help="User-supplied brief or problem statement.")
    parser.add_argument("--input", action="append", type=Path, default=[],
                        help="PDF/DOCX/PPTX/TXT etc.; may be repeated.")
    parser.add_argument("--ocr", action="store_true",
                        help="Use already-installed local Tesseract/Poppler when text extraction fails.")
    parser.add_argument("--use-ollama", action="store_true",
                        help="Draft narration with a model already installed in local Ollama.")
    parser.add_argument("--ollama-model", default="qwen3:4b")
    parser.add_argument("--vision-model", default=VISION_MODEL,
                        help="Ollama model that reads pictures and formulas, used only if already installed. "
                             "Empty string: Tesseract only.")
    parser.add_argument("--ollama-url", default="http://127.0.0.1:11434")
    parser.add_argument("--profile", choices=["vertical_9_16", "landscape_16_9", "square_1_1"],
                        default="vertical_9_16")
    parser.add_argument("--voice-mode", choices=["local_tts", "local_piper", "silent"], default="local_tts",
                        help="Default: BHT male voice (VieNeu-TTS, local); local_piper is the older voice; silent omits narration.")
    parser.add_argument("--output", type=Path, required=True,
                        help="Future MP4 target path; this command does not render.")
    parser.add_argument("--artifacts-dir", type=Path, required=True)
    parser.add_argument("--render-runtime", choices=["remotion"], default="remotion")
    parser.add_argument("--render", action="store_true",
                        help="Also render a draft MP4 straight away (BHT concept, voice, mascot, captions).")
    parser.add_argument("--require-forced-alignment", action="store_true",
                        help="Fail preparation if offline WhisperX Vietnamese alignment is unavailable.")
    args = parser.parse_args()

    if not args.prompt.strip() and not args.input:
        parser.error("Cần --prompt hoặc ít nhất một --input.")
    root = args.artifacts_dir.expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    try:
        # A script the user wrote themselves goes straight to the render, with no AI step.
        lesson = ready_lesson(args.prompt, [str(p) for p in args.input], root,
                              output_profile=args.profile, voice_mode=args.voice_mode)
        if lesson is not None:
            print("Dùng kịch bản có sẵn, bỏ qua bước AI soạn bài.")
        else:
            intake = collect_intake(args.prompt, args.input, enable_ocr=args.ocr,
                                    vision_model=args.vision_model or None, ollama_url=args.ollama_url)
            (root / "intake.json").write_text(
                json.dumps(intake, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
            if args.input:
                ollama_unload(args.ollama_url, args.vision_model or VISION_MODEL)
        if lesson is None and args.use_ollama:
            if ollama_uses_gpu(args.ollama_url, args.ollama_model) is False:
                print(GPU_HELP.format(model=args.ollama_model), flush=True)
            # A bare question gets BHT's fixed five parts, written as plain text one part at a time.
            # Documents get the full JSON draft first, which can pick tables, charts and worked examples.
            only_question = [row["id"] for row in intake["sources"]] == ["user-prompt"]
            drafts = ((draft_lesson_guided, draft_lesson_with_ollama) if only_question
                      else (draft_lesson_with_ollama, draft_lesson_guided))
            for draft in drafts:
                try:
                    lesson = draft(
                        intake, model=args.ollama_model, base_url=args.ollama_url,
                        output_profile=args.profile, voice_mode=args.voice_mode,
                    )
                    # Check the draft the same way the pipeline will, so a broken draft falls back here
                    # instead of stopping the whole video later.
                    validate_lesson_contract(lesson)
                    break
                except RuntimeError as exc:
                    # No Ollama on this machine: keep going with the offline scaffold.
                    print("Ollama không dùng được, chuyển sang khung bài offline: " + str(exc), file=sys.stderr)
                    break
                except Exception as exc:  # the model wrote something we cannot use; try the simpler way
                    lesson = None
                    print(f"Kịch bản Ollama chưa dùng được ({type(exc).__name__}: {exc})", file=sys.stderr)
            ollama_unload(args.ollama_url, args.ollama_model)
        if lesson is None:
            lesson = build_intake_scaffold(
                intake, output_profile=args.profile, voice_mode=args.voice_mode
            )
        lesson_path = root / "lesson.json"
        lesson_path.write_text(
            json.dumps(lesson, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        prepare_pipeline(
            lesson_path,
            args.output.expanduser(),
            root,
            render_runtime=args.render_runtime,
            require_forced_alignment=args.require_forced_alignment,
        )
        print("Lesson draft:", lesson_path)
        print("Scene plan:", root / "scene-plan.json")
        print("QA report:", root / "qa-report.json")
        if args.render:
            from tools.video.bht_lesson import build_render_inputs, render_payload

            output = args.output.expanduser().resolve()
            payload = build_render_inputs(
                lesson, lesson_path.parent, output, render_runtime=args.render_runtime,
                srt_path=output.with_suffix(".srt"), output_profile=args.profile,
            )
            render_payload(payload)
            print("Draft video:", output)
            print("Ban nhap: kiem tra noi dung va so lieu truoc khi dang.")
            return 0
        print("Review UI: python -m tools.video.bht_review_server --lesson", lesson_path,
              "--artifacts-dir", root)
        print("Render remains blocked until a human approves script and any calculations.")
        print("The fallback scaffold is not final narration; verify every claim and source.")
        return 0
    except Exception as exc:
        print("BHT prompt intake failed:", type(exc).__name__ + ":", str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
