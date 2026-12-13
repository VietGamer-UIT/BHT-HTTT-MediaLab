"""The MediaLab helper in the hub's corner: local Ollama when it is running, built-in answers otherwise."""
from __future__ import annotations

import json
import re
import unicodedata
import urllib.request
from typing import Any

from tools.video.bht_intake import _local_ollama_url, _open_ollama

OLLAMA_URL = "http://127.0.0.1:11434"
PREFERRED = ("qwen3:4b", "qwen3:8b", "qwen2.5:7b", "llama3.2:3b")

SYSTEM = (
    "/no_think Bạn là MediaLab, trợ lý của ứng dụng MediaLab do Ban Học tập Khoa Hệ thống Thông tin (UIT) "
    "dùng để làm video học tập. Trả lời ngắn gọn bằng tiếng Việt, tối đa 5 câu, thân thiện. "
    "Ứng dụng có hai việc: 'Tạo video giải bài' (gõ câu hỏi ngắn, đề bài hoặc thêm tài liệu PDF/ảnh, "
    "app viết lời giảng, đọc bằng giọng nam VieNeu-TTS và dựng video dọc 9:16 hoặc ngang 16:9) và "
    "'Sửa video bài giảng' (chọn file video, app tạo phụ đề bằng Whisper, cắt khoảng lặng, gắn logo, intro, outro). "
    "Mọi thứ chạy trên máy, miễn phí, không cần API key. Video xong nằm trong thư mục MediaLab\\renders "
    "của người dùng. Nếu không biết, nói thật và gợi ý xem docs/MEMBER_GUIDE.md."
)

FAQ: list[tuple[tuple[str, ...], str]] = [
    (("cai", "setup", "khoi dong", "mo app", "chay app"),
     "Bấm đúp MediaLab.cmd ở thư mục repo. Lần đầu app tự cài mọi thứ (Python, Node, FFmpeg, giọng đọc), "
     "xong thì trình duyệt tự mở trang này. Những lần sau bấm đúp là vào luôn."),
    (("giai bai", "explainer", "de bai", "cau hoi", "prompt"),
     "Vào thẻ Tạo video giải bài, gõ câu hỏi hoặc dán đề, có thể thêm PDF hoặc ảnh. Chọn khung dọc 9:16 "
     "hoặc ngang 16:9 rồi bấm tạo. App viết lời giảng, đọc bằng giọng nam và dựng video có logo, phụ đề."),
    (("bai giang", "lecture", "cat", "khoang lang", "sua video"),
     "Vào thẻ Sửa video bài giảng, chọn file video. App nghe và tạo phụ đề, cắt khoảng lặng, gắn logo, "
     "intro, outro của BHT. Bạn xem lại phụ đề trước khi xuất bản cuối."),
    (("giong", "tts", "doc", "vieneu"),
     "Giọng đọc là VieNeu-TTS, giọng nam Hải Đăng, chạy trên CPU và miễn phí. Từ tiếng Anh được đọc đúng, "
     "ký hiệu như Δ hay FIFO đã có cách đọc riêng."),
    (("phu de", "subtitle", "whisper", "srt"),
     "Phụ đề do Whisper tạo, chạy trên máy. Mỗi video có thêm file .srt cạnh file .mp4 để bạn sửa hoặc đăng kèm."),
    (("ollama", "ai", "model"),
     "Ollama không bắt buộc. Có Ollama thì lời giảng viết hay hơn; không có thì app dùng khung bài offline "
     "và vẫn ra video."),
    (("doc", "9:16", "tiktok", "reels", "ngang", "16:9", "khung"),
     "Video dọc 9:16 là mặc định cho TikTok, Reels, Shorts. Muốn đăng YouTube thì chọn ngang 16:9."),
    (("logo", "intro", "outro", "thuong hieu", "brand"),
     "Logo, intro, outro nằm trong assets\\branding\\ban-hoc-tap-httt. Thay file intro.mp4 hoặc outro.mp4 là "
     "mọi video sau dùng bản mới. Bản dọc riêng đặt tên intro-doc.mp4 và outro-doc.mp4."),
    (("o dau", "thu muc", "file", "luu"),
     "Video xong nằm trong thư mục MediaLab\\renders trong thư mục người dùng của bạn. Trang dự án cũng có nút mở file."),
    (("loi", "error", "fail", "khong chay"),
     "Mở dự án bị lỗi và xem phần nhật ký ở cuối trang. Chụp màn hình đoạn chữ đỏ gửi cho người phụ trách. "
     "Lỗi thiếu công cụ thì chạy lại MediaLab.cmd để cài tiếp."),
]

FALLBACK = ("Mình trả lời được các câu về cài đặt, tạo video giải bài, sửa video bài giảng, giọng đọc, phụ đề, "
            "logo và khung hình. Bật Ollama trên máy thì mình trả lời được nhiều câu hơn.")


def _plain(text: str) -> str:
    text = unicodedata.normalize("NFD", text.lower()).replace("đ", "d")
    return "".join(ch for ch in text if unicodedata.category(ch) != "Mn")


def offline_answer(message: str) -> str:
    plain = _plain(message)
    best, score = FALLBACK, 0
    for keys, answer in FAQ:
        hits = sum(1 for key in keys if key in plain)
        if hits > score:
            best, score = answer, hits
    return best


def _pick_model(base: str) -> str | None:
    request = urllib.request.Request(base + "/api/tags", headers={"Accept": "application/json"})
    with _open_ollama(request, timeout=2) as response:
        names = [row.get("name") for row in json.loads(response.read().decode("utf-8")).get("models", [])]
    for name in PREFERRED:
        if name in names:
            return name
    return names[0] if names else None


def answer(message: str, history: list[dict[str, str]] | None = None, *, url: str = OLLAMA_URL) -> dict[str, Any]:
    message = message.strip()[:1000]
    if not message:
        return {"reply": "Bạn hỏi gì về MediaLab nè?", "source": "offline"}
    try:
        base = _local_ollama_url(url)
        model = _pick_model(base)
        if not model:
            raise RuntimeError("no model")
        turns = [m for m in (history or [])[-6:] if m.get("role") in {"user", "assistant"}]
        body = json.dumps({"model": model, "stream": False, "options": {"temperature": 0.3},
                           "messages": [{"role": "system", "content": SYSTEM}, *turns,
                                        {"role": "user", "content": message}]}).encode("utf-8")
        request = urllib.request.Request(base + "/api/chat", data=body, method="POST",
                                         headers={"Content-Type": "application/json"})
        with _open_ollama(request, timeout=90) as response:
            content = json.loads(response.read().decode("utf-8")).get("message", {}).get("content", "")
        content = re.sub(r"<think>.*?</think>", "", content, flags=re.S).strip()
        if content:
            return {"reply": content, "source": "ollama", "model": model}
    except Exception:
        pass
    return {"reply": offline_answer(message), "source": "offline"}
