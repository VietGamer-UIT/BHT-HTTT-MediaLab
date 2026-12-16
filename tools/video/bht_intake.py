"""Local prompt/document intake with offline extraction and Ollama-only loopback generation."""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

import jsonschema

from lecture.ingest import extract_script_text
from tools.video.bht_plot import PlotError, plot_figure

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = ROOT / "schemas" / "artifacts" / "bht-lesson.schema.json"
MAX_CHARS = 120_000
MAX_BYTES = 64 * 1024 * 1024


def _source_id(path: Path) -> str:
    return "doc-" + hashlib.sha256(str(path).casefold().encode("utf-8")).hexdigest()[:10]


def _document_units(path: Path, text: str) -> list[dict[str, str]]:
    if path.suffix.casefold() == ".pdf":
        matches = list(re.finditer(r"(?m)^\[Trang (\d+)\]\s*$", text))
        if matches:
            result = []
            for i, match in enumerate(matches):
                end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
                value = text[match.end():end].strip()
                if value:
                    result.append({"locator": "page " + match.group(1), "text": value})
            return result
    if path.suffix.casefold() == ".pptx":
        ns = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
        with zipfile.ZipFile(path) as archive:
            names = sorted(
                (n for n in archive.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)),
                key=lambda n: int(re.search(r"slide(\d+)", n).group(1)),
            )
            if len(names) > 500:
                raise ValueError("PPTX vượt quá 500 slides.")
            total_uncompressed = 0
            for name in names:
                info = archive.getinfo(name)
                total_uncompressed += info.file_size
                if info.file_size > 8 * 1024 * 1024:
                    raise ValueError("Slide XML vượt giới hạn 8 MiB.")
                if info.compress_size and info.file_size / info.compress_size > 250:
                    raise ValueError("Slide XML có tỷ lệ nén bất thường.")
            if total_uncompressed > 256 * 1024 * 1024:
                raise ValueError("Tổng XML slide vượt giới hạn giải nén 256 MiB.")
            result = []
            for name in names:
                root = ET.fromstring(archive.read(name))
                value = " ".join(node.text or "" for node in root.iter(ns + "t")).strip()
                if value:
                    number = re.search(r"slide(\d+)", name).group(1)
                    result.append({"locator": "slide " + number, "text": value})
            if result:
                return result
    return [{"locator": "document-level", "text": text}]


def _pdf_page_images(path: Path, prefix: Path) -> int:
    """Without Poppler (the usual case on Windows), take the scanned picture stored on each page."""
    from pypdf import PdfReader

    count = 0
    for index, page in enumerate(PdfReader(str(path), strict=False).pages[:10], 1):
        pictures = sorted(page.images, key=lambda item: len(item.data), reverse=True)
        if pictures:
            pictures[0].image.convert("RGB").save(f"{prefix}-{index}.png")
            count += 1
    return count


def _ocr_local(path: Path) -> tuple[str | None, str]:
    tesseract = shutil.which("tesseract")
    if not tesseract:
        return None, "máy chưa có Tesseract để đọc ảnh. Bấm đúp MediaLab.cmd để cài bổ sung."
    langs = subprocess.run([tesseract, "--list-langs"], capture_output=True, text=True,
                           timeout=15, encoding="utf-8", errors="replace")
    present = set(re.findall(r"(?m)^[a-z]{2,3}$", langs.stdout))
    language = "+".join(item for item in ("vie", "eng") if item in present)
    if not language:
        return None, "Tesseract thiếu traineddata vie/eng."
    if path.suffix.casefold() in {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"}:
        proc = subprocess.run([tesseract, str(path), "stdout", "-l", language, "--psm", "6"],
                              capture_output=True, text=True, timeout=90, encoding="utf-8", errors="replace")
        return (proc.stdout.strip() if proc.returncode == 0 else None), "tesseract:" + language
    if path.suffix.casefold() != ".pdf":
        return None, "OCR chỉ hỗ trợ PDF và ảnh."
    pdftoppm = shutil.which("pdftoppm")
    with tempfile.TemporaryDirectory(prefix="bht-ocr-") as temp:
        prefix = Path(temp) / "page"
        if pdftoppm:
            proc = subprocess.run([pdftoppm, "-f", "1", "-l", "10", "-r", "160", "-png", str(path), str(prefix)],
                                  capture_output=True, timeout=120)
            if proc.returncode:
                return None, "Poppler không render được PDF."
        elif not _pdf_page_images(path, prefix):
            return None, "PDF quét này không có ảnh trang nào để đọc."
        output = []
        for index, image in enumerate(
            sorted(Path(temp).glob("page-*.png"), key=lambda item: int(item.stem.rsplit("-", 1)[1])),
            1,
        ):
            result = subprocess.run([tesseract, str(image), "stdout", "-l", language, "--psm", "6"],
                                    capture_output=True, text=True, timeout=90, encoding="utf-8", errors="replace")
            if result.returncode == 0 and result.stdout.strip():
                output.append("[Trang " + str(index) + "]\n" + result.stdout.strip())
        return ("\n\n".join(output) if output else None), "tesseract:" + language + ("+poppler" if pdftoppm else "+pypdf")


GPU_HELP = (
    "[CẢNH BÁO] Ollama đang chạy mô hình {model} bằng CPU, không dùng GPU, nên soạn bài có thể mất 30 đến 60 phút "
    "và quạt sẽ kêu to. Cách sửa: cắm sạc, cập nhật driver NVIDIA bản mới nhất (GeForce Experience hoặc nvidia.com), "
    "khởi động lại máy rồi mở lại MediaLab. Muốn có video ngay thì dán kịch bản có sẵn, không cần AI."
)


def ollama_uses_gpu(url: str, model: str) -> bool | None:
    """Load the model once and ask Ollama where it sits. False means it runs on the CPU only,
    None means Ollama could not be asked."""
    base = _local_ollama_url(url)
    try:
        body = json.dumps({"model": model, "prompt": "", "keep_alive": "30m"}).encode("utf-8")
        load = urllib.request.Request(base + "/api/generate", data=body, method="POST",
                                      headers={"Content-Type": "application/json"})
        with _open_ollama(load, timeout=600) as response:
            response.read()
        with _open_ollama(urllib.request.Request(base + "/api/ps"), timeout=10) as response:
            running = json.loads(response.read().decode("utf-8")).get("models", [])
    except Exception:
        return None
    for row in running:
        if row.get("name") == model or row.get("model") == model:
            return int(row.get("size_vram") or 0) > 0
    return None


def ollama_unload(url: str, model: str) -> None:
    """Ask Ollama to drop the model from memory now. The voice and the render come next and need
    the RAM and VRAM; Ollama would otherwise keep the model loaded for several more minutes."""
    try:
        body = json.dumps({"model": model, "keep_alive": 0}).encode("utf-8")
        request = urllib.request.Request(_local_ollama_url(url) + "/api/generate", data=body, method="POST",
                                         headers={"Content-Type": "application/json"})
        with _open_ollama(request, timeout=30) as response:
            response.read()
    except Exception:
        pass


IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"}
VISION_MODEL = "qwen3-vl:4b-instruct"
VISION_PROMPT = (
    "Chép lại đúng toàn bộ chữ và công thức có trong ảnh, giữ thứ tự từ trên xuống. "
    "Viết công thức bằng LaTeX đặt trong dấu $...$, hệ phương trình dùng \\begin{cases}. "
    "Không giải bài, không giải thích, không thêm chữ nào khác."
)


def _ollama_vision(url: str, model: str, path: Path) -> str:
    """Read a picture with a vision model that is already installed in Ollama. Never pulls a model."""
    base = _local_ollama_url(url)
    request = urllib.request.Request(base + "/api/tags", headers={"Accept": "application/json"})
    with _open_ollama(request, timeout=5) as response:
        tags = json.loads(response.read().decode("utf-8"))
    if model not in {row.get("name") for row in tags.get("models", [])}:
        raise RuntimeError("chưa cài mô hình đọc ảnh " + model)
    body = json.dumps({"model": model, "stream": False, "think": False, "options": {"temperature": 0},
                       "messages": [{"role": "user", "content": VISION_PROMPT,
                                     "images": [base64.b64encode(path.read_bytes()).decode("ascii")]}]})
    request = urllib.request.Request(base + "/api/chat", data=body.encode("utf-8"), method="POST",
        headers={"Content-Type": "application/json", "Accept": "application/json"})
    with _open_ollama(request, timeout=int(os.environ.get("MEDIALAB_OLLAMA_TIMEOUT", "3600"))) as response:
        payload = json.loads(response.read().decode("utf-8"))
    text = re.sub(r"<think>.*?</think>", " ", str(payload.get("message", {}).get("content", "")), flags=re.S)
    return text.strip()


def _read_picture(path: Path, vision_model: str | None,
                  url: str = "http://127.0.0.1:11434") -> tuple[str | None, str]:
    """A vision model reads formulas; Tesseract reads plain text only. Use the model when it is
    installed and fall back to Tesseract otherwise."""
    if vision_model:
        try:
            text = _ollama_vision(url, vision_model, path)
            if len(text) >= 5:
                return text, "ollama-vision:" + vision_model
        except Exception:  # no Ollama, no model, or the model failed: Tesseract still works
            pass
    return _ocr_local(path)


def collect_intake(prompt: str = "", documents: list[Path] | None = None,
                   *, enable_ocr: bool = True, vision_model: str | None = None,
                   ollama_url: str = "http://127.0.0.1:11434") -> dict[str, Any]:
    """`enable_ocr` is kept for old callers; pictures and scanned PDFs are always read when the
    machine has Tesseract. `vision_model` is an Ollama model that reads pictures, formulas included."""
    prompt = str(prompt or "").strip()
    if not prompt and not documents:
        raise ValueError("Cần prompt hoặc ít nhất một tài liệu.")
    sources: list[dict[str, Any]] = []
    excerpts: list[dict[str, Any]] = []
    warnings: list[str] = []
    if prompt:
        sources.append({"id": "user-prompt", "title": "Đề bài do người dùng nhập",
                        "kind": "other", "locator": "prompt"})
        excerpts.append({"source_id": "user-prompt", "locator": "prompt", "text": prompt})
    for raw_path in documents or []:
        path = Path(raw_path).expanduser().resolve()
        if not path.is_file():
            raise FileNotFoundError("Không tìm thấy tài liệu: " + str(path))
        if path.stat().st_size > MAX_BYTES:
            raise ValueError(path.name + ": file vượt 64 MB.")
        if path.suffix.casefold() in {".pages", ".key", ".indd"}:
            raise ValueError(path.name + ": xuất ra PDF, DOCX hoặc TXT rồi gửi lại.")
        source_id = _source_id(path)
        extraction = "text_layer"
        suffix = path.suffix.casefold()
        extracted, text_error = "", ""
        if suffix not in IMAGE_SUFFIXES:
            try:
                extracted = extract_script_text(path)
            except ValueError as exc:
                text_error = str(exc)
        # A photo or a scanned PDF has no text to pull out, so it is read with OCR. A PDF that has
        # text keeps it: OCR on top of a real text layer only adds mistakes.
        if suffix in IMAGE_SUFFIXES or (suffix == ".pdf" and not extracted.strip()):
            ocr_text, ocr_engine = _read_picture(path, vision_model, ollama_url) if suffix in IMAGE_SUFFIXES \
                else _ocr_local(path)
            if ocr_text:
                extracted, extraction = ocr_text, ocr_engine
                if suffix == ".pdf":
                    warnings.append(path.name + ": PDF quét chỉ đọc 10 trang đầu.")
            else:
                warnings.append(path.name + ": " + ocr_engine)
                continue
        elif text_error:
            warnings.append(path.name + ": " + text_error)
        if not extracted.strip():
            warnings.append(path.name + ": không có text layer hoặc OCR output.")
            continue
        units = _document_units(path, extracted)
        sources.append({"id": source_id, "title": path.name, "kind": "user_document",
                        "locator": "; ".join(item["locator"] for item in units[:12])})
        for unit in units:
            excerpts.append({"source_id": source_id, **unit, "extraction": extraction})
    total = sum(len(row["text"]) for row in excerpts)
    if total > MAX_CHARS:
        remaining = MAX_CHARS
        clipped = []
        for row in excerpts:
            if remaining <= 0:
                break
            value = row["text"][:remaining]
            clipped.append({**row, "text": value, "truncated": len(value) < len(row["text"])})
            remaining -= len(value)
        excerpts = clipped
        warnings.append("Nội dung đã được giới hạn ở 120.000 ký tự.")
    if not excerpts:
        raise ValueError("Không trích xuất được nội dung tài liệu.")
    return {"schema_version": "1.0", "sources": sources, "excerpts": excerpts,
            "warnings": warnings, "total_characters": sum(len(row["text"]) for row in excerpts),
            "privacy": {"processing": "local_only", "raw_source_files_copied": False,
                        "cloud_generation": False, "ocr_requested": enable_ocr}}


def _local_ollama_url(url: str) -> str:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("Ollama endpoint chỉ được dùng HTTP loopback; từ chối URL remote.")
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("Ollama URL không được chứa credentials, query hoặc fragment.")
    if parsed.path not in {"", "/"}:
        raise ValueError("Ollama URL chỉ nhận origin loopback, không nhận path tuỳ ý.")
    return url.rstrip("/")


class _NoRemoteRedirect(urllib.request.HTTPRedirectHandler):
    """Never follow redirects: a loopback Ollama URL must stay loopback."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("Ollama loopback endpoint trả HTTP redirect; từ chối chuyển hướng.")


def _open_ollama(request: urllib.request.Request, *, timeout: int):
    opener = urllib.request.build_opener(_NoRemoteRedirect())
    return opener.open(request, timeout=timeout)


def _ollama_json(url: str, model: str, prompt: str) -> dict[str, Any]:
    base = _local_ollama_url(url)
    try:
        request = urllib.request.Request(base + "/api/tags", headers={"Accept": "application/json"})
        with _open_ollama(request, timeout=5) as response:
            tags = json.loads(response.read().decode("utf-8"))
    except Exception as exc:
        raise RuntimeError("Ollama local unavailable: " + type(exc).__name__ + ": " + str(exc)) from exc
    installed = {row.get("name") for row in tags.get("models", [])}
    if model not in installed:
        raise RuntimeError("Model " + model + " chưa cài; không tự pull model.")
    body = json.dumps({"model": model, "stream": False, "format": "json",
                       "messages": [{"role": "user", "content": prompt}],
                       "options": {"temperature": 0.1}}).encode("utf-8")
    request = urllib.request.Request(base + "/api/chat", data=body,
        headers={"Content-Type": "application/json", "Accept": "application/json"}, method="POST")
    try:
        # A laptop without a graphics card can take half an hour for one script; waiting beats a 15-second draft.
        with _open_ollama(request, timeout=int(os.environ.get("MEDIALAB_OLLAMA_TIMEOUT", "3600"))) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except Exception as exc:
        raise RuntimeError("Ollama generation failed: " + type(exc).__name__ + ": " + str(exc)) from exc
    content = payload.get("message", {}).get("content", "")
    if not isinstance(content, str) or not content.strip():
        raise ValueError("Ollama không trả JSON content.")
    content = content.strip()
    fence = chr(96) * 3
    content = re.sub(r"^\s*" + re.escape(fence) + r"(?:json)?\s*|\s*" + re.escape(fence) + r"\s*$", "", content, flags=re.I)
    result = json.loads(content)
    if not isinstance(result, dict):
        raise ValueError("Lesson response phải là JSON object.")
    return result


def _ollama_raw(url: str, model: str, prompt: str) -> str:
    """The model's plain-text answer with its line breaks kept."""
    base = _local_ollama_url(url)
    body = json.dumps({"model": model, "stream": False, "think": False,
                       "messages": [{"role": "user", "content": prompt}],
                       "options": {"temperature": 0.3}}).encode("utf-8")
    request = urllib.request.Request(base + "/api/chat", data=body,
        headers={"Content-Type": "application/json", "Accept": "application/json"}, method="POST")
    try:
        with _open_ollama(request, timeout=int(os.environ.get("MEDIALAB_OLLAMA_TIMEOUT", "3600"))) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except Exception as exc:
        raise RuntimeError("Ollama generation failed: " + type(exc).__name__ + ": " + str(exc)) from exc
    text = str(payload.get("message", {}).get("content", ""))
    return re.sub(r"<think>.*?</think>", " ", text, flags=re.S)


def _ollama_text(url: str, model: str, prompt: str) -> str:
    """The model's answer as one paragraph of narration, without list marks."""
    text = _ollama_raw(url, model, prompt)
    lines = [re.sub(r"^\s*(?:[-*#>]+|\d+[.)])\s*", "", line).strip() for line in text.splitlines()]
    return " ".join(line.replace("**", "") for line in lines if line)


MIN_SECTION_WORDS = 55


def _thicken_narration(lesson: dict[str, Any], question: str, url: str, model: str) -> dict[str, Any]:
    """A small model obeys the JSON shape but writes one line per section, which makes a 20-second
    video. Writing plain text for one section at a time is easy for it, so fill thin sections that way."""
    for section in lesson.get("sections", []):
        old = str(section.get("narration") or "")
        if len(old.split()) >= MIN_SECTION_WORDS:
            continue
        hints = []
        for cue in section.get("visual_cues", []):
            hints.append(str(cue.get("description") or ""))
            hints.extend(str(item) for item in cue.get("items") or [])
        prompt = (
            "/no_think\nViết lời thoại cho phần \"" + str(section.get("label") or "") + "\" trong video ngắn của "
            "Ban Học tập Khoa Hệ thống Thông tin, UIT. Chủ đề: " + str(lesson.get("title") or "") + ". "
            "Câu hỏi của bạn sinh viên: " + question + ". Ý chính của phần này: " + old + " "
            "Hình trên màn hình: " + "; ".join(h for h in hints if h) + ". "
            "Viết 6 đến 8 câu văn nói tự nhiên, như anh chị khóa trên giảng cho đàn em năm nhất. "
            "Mỗi câu dưới 20 chữ. Đúng kiến thức trong giáo trình đại học, không bịa số liệu hay trích dẫn. "
            "Giữ nguyên thuật ngữ tiếng Anh. Chỉ trả về lời thoại liền mạch, không tiêu đề, không gạch đầu dòng."
        )
        try:
            new = _ollama_text(url, model, prompt)
        except Exception:
            continue
        if len(old.split()) < len(new.split()) <= 220:
            section["narration"] = new
            section["estimated_duration_seconds"] = min(120, round(len(new.split()) / 2.6, 1))
    return lesson


def _validate_voice_mode(voice_mode: str) -> str:
    if voice_mode not in {"local_tts", "local_piper", "silent"}:
        raise ValueError("voice_mode của prompt intake chỉ hỗ trợ local_tts, local_piper hoặc silent.")
    return voice_mode


CUE_TYPES = {"title", "step", "diagram", "chart", "formula", "worked_example", "stat_card", "vocabulary",
             "recap", "code", "network_delay", "paging", "bankers", "working_set", "flow"}


def _tidy_llm_lesson(lesson: Any) -> dict[str, Any]:
    """Small local models often return a fact or a cue as a bare string. Turn those into the objects
    the schema expects instead of failing the whole video after minutes of generation."""
    if not isinstance(lesson, dict):
        raise ValueError("Local LLM không trả về một object bài học.")
    facts = []
    for index, fact in enumerate(lesson.get("facts") or [], 1):
        if isinstance(fact, str):
            fact = {"claim": fact}
        if isinstance(fact, dict) and str(fact.get("claim") or "").strip():
            fact.setdefault("id", f"fact-{index}")
            fact["source_ids"] = [x for x in fact.get("source_ids") or [] if isinstance(x, str)]
            facts.append(fact)
    lesson["facts"] = facts
    sections = []
    for index, section in enumerate(lesson.get("sections") or [], 1):
        if not isinstance(section, dict) or not str(section.get("narration") or "").strip():
            continue
        section.setdefault("id", f"s{index}")
        section["label"] = str(section.get("label") or section["id"])
        cues = []
        for cue in section.get("visual_cues") or []:
            if isinstance(cue, str):
                cue = {"type": cue if cue in CUE_TYPES else "title", "description": cue}
            if isinstance(cue, dict) and cue.get("type") in CUE_TYPES:
                cue["description"] = str(cue.get("description") or cue.get("text") or section["label"])
                cues.append(cue)
        section["visual_cues"] = cues or [{"type": "title", "description": section["label"]}]
        for key in ("fact_refs", "source_refs"):
            section[key] = [x for x in section.get(key) or [] if isinstance(x, str)]
        sections.append(section)
    lesson["sections"] = sections
    # A worked example or a chart written as a bare string cannot be computed or drawn; drop it.
    for key in ("worked_examples", "charts"):
        if key in lesson:
            value = lesson[key]
            lesson[key] = [x for x in value if isinstance(x, dict)] if isinstance(value, list) else []
    glossary = lesson.get("glossary")
    if isinstance(glossary, dict):
        lesson["glossary"] = [{"term": str(k), "canonical": str(k), "meaning_vi": str(v)}
                              for k, v in glossary.items() if str(k).strip()]
    if not isinstance(lesson.get("learning_objectives"), list):
        lesson["learning_objectives"] = [str(lesson.get("learning_objectives") or lesson.get("title") or "")]
    return lesson


def draft_lesson_with_ollama(intake: dict[str, Any], *, model: str = "qwen3:4b",
                             base_url: str = "http://127.0.0.1:11434",
                             output_profile: str = "vertical_9_16",
                             voice_mode: str = "local_tts") -> dict[str, Any]:
    allowed = {row["id"]: row for row in intake["sources"]}
    context = json.dumps(intake["excerpts"], ensure_ascii=False)
    seconds = 180 if output_profile == "vertical_9_16" else 240
    prompt = (
        "/no_think\n"
        "Bạn là biên kịch video giải bài của Ban Học tập Khoa Hệ thống Thông tin (BHT HTTT), UIT. "
        "Viết một video ngắn khoảng " + str(seconds) + " giây theo đúng khung BHT: "
        "1) hook: một câu hỏi gây tò mò, cue title; "
        "2) khái niệm: giải thích ngắn, cue flow (items 3-5 bước) hoặc formula; "
        "3) ví dụ: áp dụng vào đề bài hoặc tình huống cụ thể, cue step hoặc chart nếu có số liệu; "
        "4) lỗi hay gặp hoặc mẹo nhớ, cue flow; "
        "5) chốt: cue recap với items 3-4 ý. "
        "Lời thoại là văn nói tự nhiên như anh chị khóa trên giảng cho đàn em, câu ngắn dưới 20 chữ, "
        "mỗi section 4-7 câu, giải thích đủ để người mới học hiểu được, giữ nguyên thuật ngữ tiếng Anh (page fault, deadlock...). "
        "Thêm trường kicker ngắn (dưới 40 ký tự) là tên môn hoặc chủ đề. "
        "Soạn bài giảng JSON bằng tiếng Việt cho sinh viên BHT HTTT. Chỉ dùng dữ liệu được cung cấp; "
        "không tạo URL/tên sách/tác giả/số liệu/trích dẫn. Fact đầu vào dùng user_supplied; mọi suy luận "
        "dùng ai_inference kèm note để người duyệt xác minh. Trả object gồm title,language=vi,audience,"
        "learning_objectives,target_duration_seconds,output_profile,voice_mode=local_tts,"
        "brand_profile=ban-hoc-tap-httt,sources,facts,glossary,sections,script_review={status:draft}. "
        "Mỗi section có id,label,narration,estimated_duration_seconds,fact_refs,source_refs,visual_cues. "
        "Cue type hợp lệ: title,step,diagram,chart,formula,worked_example,stat_card,vocabulary,recap,code,"
        "network_delay,paging,bankers,working_set,flow (flow kèm items là các bước). Chỉ tạo worked_examples nếu có đủ dữ kiện, không tự bịa dữ liệu. "
        "Cấu trúc 5-7 section từ hook đến recap. Nếu chỉ có một câu hỏi ngắn, tự nghĩ một ví dụ minh họa đơn giản trong lời thoại và nói rõ đó là ví dụ minh họa. Chỉ được dùng source IDs: "
        + json.dumps(list(allowed.keys())) + "\nPROFILE=" + output_profile + "\nSOURCE_EXCERPTS=" + context
    )
    lesson = _tidy_llm_lesson(_ollama_json(base_url, model, prompt))
    lesson["language"] = "vi"
    lesson["output_profile"] = output_profile
    lesson["voice_mode"] = _validate_voice_mode(voice_mode)
    lesson["brand_profile"] = "ban-hoc-tap-httt"
    lesson["sources"] = list(allowed.values())
    lesson["script_review"] = {"status": "draft",
        "notes": "Bản nháp local LLM; cần người duyệt học thuật kiểm tra."}
    if lesson.get("worked_examples"):
        # The model cannot approve its own calculations.
        lesson["calculation_review"] = {
            "status": "draft",
            "notes": "Cần người duyệt xác nhận công thức, đơn vị và kết quả tính.",
        }
        for example in lesson["worked_examples"]:
            if not example.get("fact_refs") and not example.get("source_refs"):
                raise ValueError(
                    "Worked example do local LLM tạo phải trace về ít nhất một fact/source đầu vào."
                )
    else:
        lesson.pop("calculation_review", None)
    if not isinstance(lesson.get("facts"), list) or not isinstance(lesson.get("sections"), list):
        raise ValueError("Local LLM phải trả facts và sections dạng mảng.")
    for fact in lesson["facts"]:
        # A small model sometimes cites a source id it made up; keep the fact, drop the bad citation.
        refs = fact["source_ids"] = [ref for ref in fact.get("source_ids", []) if ref in allowed]
        # The local model cannot self-assign provenance. Only a verbatim claim
        # found in one of its cited excerpts is user_supplied; every paraphrase or
        # inference remains explicitly review-required, even when it cites a file.
        fact.pop("source_title", None)
        fact.pop("source_url", None)
        fact.pop("source_date", None)
        claim = " ".join(str(fact.get("claim") or "").casefold().split())
        cited_excerpts = [
            " ".join(str(item.get("text") or "").casefold().split())
            for item in intake.get("excerpts", [])
            if item.get("source_id") in refs
        ]
        verbatim = bool(claim) and any(claim in excerpt for excerpt in cited_excerpts)
        if verbatim:
            fact["provenance_type"] = "user_supplied"
        else:
            fact["provenance_type"] = "ai_inference"
            fact["note"] = (
                "Lời diễn giải/suy luận do Ollama tạo; cần đối chiếu trực tiếp với tài liệu nguồn."
            )
    lesson = _fix_cue_links(_drop_dangling_refs(_fit_schema(lesson, json.loads(SCHEMA.read_text(encoding="utf-8")))))
    question = " ".join(str(row.get("text") or "") for row in intake.get("excerpts", [])
                        if row.get("source_id") == "user-prompt")[:400]
    return _thicken_narration(lesson, question, base_url, model)


def _drop_dangling_refs(lesson: dict[str, Any]) -> dict[str, Any]:
    """Keep only references to facts and sources that are still in the lesson. The model often
    writes `fact_1` for a fact whose id is `fact-1`, and fitting the schema can remove a fact."""
    facts = {str(fact.get("id")) for fact in lesson.get("facts") or []}
    sources = {str(source.get("id")) for source in lesson.get("sources") or [] if isinstance(source, dict)}
    holders = [*lesson.get("sections", []), *lesson.get("worked_examples", [])]
    holders += [cue for section in lesson.get("sections", []) for cue in section.get("visual_cues", [])]
    for holder in holders:
        if "fact_refs" in holder:
            holder["fact_refs"] = [ref for ref in holder["fact_refs"] if ref in facts]
        if "source_refs" in holder:
            holder["source_refs"] = [ref for ref in holder["source_refs"] if ref in sources]
    return lesson


WORKED_CUES = {"network_delay", "paging", "bankers", "working_set"}


def _fix_cue_links(lesson: dict[str, Any]) -> dict[str, Any]:
    """A chart cue must point at a chart in the lesson, and a worked-example cue at a worked example.
    The model often writes those cues with no id or a made-up one; show them as a plain step instead
    of stopping the video later in the pipeline."""
    charts = {str(c.get("id")) for c in lesson.get("charts") or [] if isinstance(c, dict)}
    examples = {str(w.get("id")) for w in lesson.get("worked_examples") or [] if isinstance(w, dict)}
    for section in lesson.get("sections") or []:
        for cue in section.get("visual_cues") or []:
            target = str(cue.get("source_id") or "")
            if (cue.get("type") == "chart" and target not in charts) or (
                    cue.get("type") in WORKED_CUES and target not in examples):
                cue["type"] = "step"
                cue.pop("source_id", None)
    return lesson


def _fit_schema(lesson: dict[str, Any], schema: dict[str, Any]) -> dict[str, Any]:
    """Drop the parts of a model-written lesson that break the schema (an extra key, a field of the
    wrong type, a broken section) instead of throwing away the whole script. Missing required
    top-level fields still fail."""
    validator = jsonschema.validators.validator_for(schema)(schema)
    for _ in range(500):
        errors = sorted(validator.iter_errors(lesson), key=lambda e: -len(e.absolute_path))
        if not errors:
            return lesson
        error = errors[0]
        path = list(error.absolute_path)
        if error.validator == "additionalProperties" and isinstance(error.instance, dict):
            allowed = set(error.schema.get("properties", {}))
            for key in [k for k in error.instance if k not in allowed]:
                error.instance.pop(key)
            continue
        if not path:
            raise jsonschema.ValidationError(error.message)
        parent: Any = lesson
        for part in path[:-1]:
            parent = parent[part]
        parent.pop(path[-1])
    raise ValueError("Kịch bản của mô hình sai khuôn quá nhiều chỗ.")


GRAPH_SECTIONS = {"khai-niem", "vi-du"}

GUIDED_SECTIONS = (
    ("hook", "Câu hỏi", "title",
     "Mở đầu bằng một tình huống đời thường làm bạn sinh viên tò mò, rồi nêu lại câu hỏi. 3 đến 4 câu.", 0),
    ("khai-niem", "Khái niệm", "flow",
     "Giải thích khái niệm cốt lõi thật dễ hiểu, đi từng bước. 6 đến 8 câu.", 4),
    ("vi-du", "Ví dụ", "diagram",
     "Đưa một ví dụ minh họa cụ thể, đơn giản và nói rõ đây là ví dụ minh họa. 6 đến 8 câu.", 4),
    ("luu-y", "Lỗi hay gặp", "flow",
     "Nêu lỗi sinh viên hay hiểu sai hoặc một mẹo nhớ. 4 đến 6 câu.", 3),
    ("chot", "Chốt lại", "recap",
     "Tóm lại các ý quan trọng nhất rồi khích lệ bạn học tiếp. 4 đến 5 câu.", 4),
)


def _parse_guided(text: str) -> tuple[str, str, list[str]]:
    title, speech, items, part = "", [], [], "speech"
    for raw in text.splitlines():
        line = re.sub(r"^[*_#\s]+", "", raw.strip()).replace("**", "").strip()
        head = line.upper()
        if head.startswith("TIÊU ĐỀ:"):
            title = line.split(":", 1)[1].strip().strip('"')
            continue
        if head.startswith(("HOOK:", "ĐỒ THỊ:")):
            # Read separately by _guided_extra; never part of the spoken text.
            continue
        if head.startswith("LỜI:"):
            part, line = "speech", line.split(":", 1)[1].strip()
        elif head.startswith("Ý:") or head.startswith("Ý CHÍNH:"):
            part, line = "items", line.split(":", 1)[1].strip()
        if not line:
            continue
        clean = re.sub(r"^\s*(?:[-*•]+|\d+[.)])\s*", "", line).replace("**", "").strip()
        if part == "items":
            if clean:
                items.append(clean[:80])
        else:
            speech.append(clean)
    return title[:100], " ".join(speech), items


def _guided_extra(text: str) -> tuple[str, str]:
    """The hook line and the graph line of a guided answer, each empty when the model left it out."""
    hook = plot = ""
    for raw in text.splitlines():
        line = re.sub(r"^[*_#\s]+", "", raw.strip()).replace("**", "").strip()
        head = line.upper()
        value = line.split(":", 1)[1].strip().strip('"`') if ":" in line else ""
        if head.startswith("HOOK:"):
            hook = value
        elif head.startswith("ĐỒ THỊ:") and value and not value.startswith("<"):
            plot = value
    return (hook if 3 <= len(hook) <= 120 else ""), plot


def draft_lesson_guided(intake: dict[str, Any], *, model: str = "qwen3:4b",
                        base_url: str = "http://127.0.0.1:11434",
                        output_profile: str = "vertical_9_16",
                        voice_mode: str = "local_tts") -> dict[str, Any]:
    """BHT's five parts are fixed here and the model only writes plain text for each one.
    A 4B model breaks a large JSON shape often; it rarely breaks a short text template, and every
    video gets the same structure."""
    lesson = build_intake_scaffold(intake, output_profile=output_profile, voice_mode=voice_mode)
    source_id = intake["sources"][0]["id"]
    question = " ".join(str(row.get("text") or "") for row in intake["excerpts"]
                        if row.get("source_id") == "user-prompt")[:400]
    context = "\n".join(str(row.get("text") or "") for row in intake["excerpts"])[:3000]
    sections, title, before = [], "", ""
    for section_id, label, cue_type, ask, want_items in GUIDED_SECTIONS:
        form = ("TIÊU ĐỀ: <tên video dưới 10 chữ>\nHOOK: <một câu hỏi gây tò mò dưới 12 chữ, hiện to trên màn hình>\n"
                if section_id == "hook" else "") + "LỜI:\n<lời thoại>"
        if want_items:
            form += "\nÝ:\n" + "\n".join("- <ý ngắn dưới 8 chữ>" for _ in range(want_items))
        if section_id in GRAPH_SECTIONS:
            form += ("\nĐỒ THỊ: <chỉ khi bài có hàm số hoặc miền, ví dụ y = x^2 - 1, x từ -3 đến 3 "
                     "hoặc x^2 + y^2 <= 4; không có thì bỏ hẳn dòng này>")
        prompt = (
            "/no_think\nBạn viết lời cho video ngắn của Ban Học tập Khoa Hệ thống Thông tin, UIT, "
            "giảng cho sinh viên năm nhất như anh chị khóa trên. Câu hỏi của bạn ấy: " + (question or "xem tài liệu")
            + "\nTài liệu bạn ấy gửi:\n" + context
            + ("\nPhần trước đã nói: " + before[:400] if before else "")
            + "\nBây giờ viết phần \"" + label + "\". " + ask
            + " Mỗi câu dưới 20 chữ, văn nói tự nhiên, đúng kiến thức giáo trình đại học, không bịa số liệu hay "
            "trích dẫn, giữ nguyên thuật ngữ tiếng Anh. Trả lời đúng theo mẫu, không thêm gì khác:\n" + form
        )
        # Keep the line breaks: the template is read line by line.
        raw = _ollama_raw(base_url, model, prompt)
        new_title, speech, items = _parse_guided(raw)
        if len(speech.split()) < 8:
            raise ValueError("Mô hình không viết được phần " + label + ". Mô hình trả: " + raw[:300])
        title = title or new_title
        hook, plot = _guided_extra(raw)
        cue: dict[str, Any] = {"type": cue_type, "description": label + ": " + (items[0] if items else speech[:80]),
                               "source_refs": [source_id]}
        if hook and section_id == "hook":
            cue["hook"] = hook
        if plot and section_id in GRAPH_SECTIONS:
            try:
                plot_figure(plot)
                cue["plot"] = plot
            except PlotError:
                pass  # A graph the model wrote wrong is dropped; the scene still works without it.
        if items and cue_type != "title":
            cue["items"] = items[:8]
        elif cue_type in {"flow", "recap"}:
            cue["type"] = "step"
        sections.append({"id": section_id, "label": label, "narration": speech,
                         "estimated_duration_seconds": min(120, max(3, round(len(speech.split()) / 2.6, 1))),
                         "fact_refs": [], "source_refs": [source_id], "visual_cues": [cue]})
        before = speech
    lesson["title"] = title if len(title) >= 3 else (question[:1].upper() + question[1:])[:100] or "Bài giảng BHT"
    lesson["kicker"] = "Giải đáp cùng BHT"
    lesson["sections"] = sections
    lesson["audience"] = "Sinh viên năm nhất, năm hai UIT"
    lesson["learning_objectives"] = ["Hiểu và tự giải thích lại được: " + (question or lesson["title"])[:200]]
    lesson["target_duration_seconds"] = max(15, min(1800, round(sum(s["estimated_duration_seconds"] for s in sections))))
    lesson["script_review"] = {"status": "draft", "notes": "Lời do mô hình local viết; cần người duyệt kiểm tra kiến thức."}
    jsonschema.validate(lesson, json.loads(SCHEMA.read_text(encoding="utf-8")))
    return lesson


def build_intake_scaffold(intake: dict[str, Any], *, output_profile: str = "vertical_9_16",
                          voice_mode: str = "local_tts") -> dict[str, Any]:
    sections = []
    facts = []
    selected_excerpts = intake["excerpts"][:8]
    section_duration = max(8, min(15, 60 // max(1, len(selected_excerpts))))
    for index, excerpt in enumerate(selected_excerpts, 1):
        source = next(row for row in intake["sources"] if row["id"] == excerpt["source_id"])
        sentence = re.split(r"(?<=[.!?])\s+", excerpt["text"].strip())[0][:700]
        fact_id = "input-" + str(index)
        facts.append({"id": fact_id, "claim": sentence or "Nội dung trích từ " + source["title"],
                      "provenance_type": "user_supplied", "source_ids": [source["id"]]})
        sections.append({"id": "section-" + str(index), "label": "Phần " + str(index),
            "narration": "Tài liệu " + source["title"] + " nêu: " + sentence
                + ". Cần biên tập thành lời giảng và duyệt trước khi sản xuất.",
            "estimated_duration_seconds": section_duration, "fact_refs": [fact_id], "source_refs": [source["id"]],
            "visual_cues": [{"type": "step",
                "description": "Nội dung trích từ tài liệu nguồn; cần người soạn chọn cách minh họa.",
                "fact_refs": [fact_id], "source_refs": [source["id"]]}]})
    lesson = {"title": "Bản nháp bài giảng từ tài liệu đầu vào", "language": "vi",
        "audience": "Sinh viên UIT; cần xác nhận trình độ đầu vào.",
        "learning_objectives": ["Biên tập và xác nhận mục tiêu học tập trước khi sản xuất."],
        "target_duration_seconds": max(15, min(120, section_duration * len(sections))),
        "output_profile": output_profile, "voice_mode": _validate_voice_mode(voice_mode),
        "brand_profile": "ban-hoc-tap-httt", "sources": intake["sources"],
        "facts": facts, "sections": sections,
        "script_review": {"status": "draft", "notes": "Scaffold trích dẫn, không phải script hoàn chỉnh."}}
    jsonschema.validate(lesson, json.loads(SCHEMA.read_text(encoding="utf-8")))
    return lesson
