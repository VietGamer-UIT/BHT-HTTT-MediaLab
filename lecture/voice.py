"""Clean speech: DeepFilterNet removes the noise, then a light voice polish."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
import wave
from pathlib import Path

from lecture.project import ffmpeg
from lib.models import denoiser

RATE = 48000
CHUNK = 300 * RATE
WARMUP = RATE  # the filter adapts during the first second of each chunk
# Rumble out, voice forward, loud and quiet words closer together.
POLISH = ("highpass=f=80,equalizer=f=250:t=q:w=1:g=-2,equalizer=f=3500:t=q:w=1:g=2.5,"
          "acompressor=threshold=-24dB:ratio=2.5:attack=10:release=200")


def clean_voice(source: Path, output: Path) -> None:
    """Write the first audio track of `source` as clean 48 kHz mono, same length."""
    with tempfile.TemporaryDirectory(dir=output.parent) as folder:
        raw, quiet = Path(folder) / "raw.wav", Path(folder) / "quiet.wav"
        ffmpeg("-i", source, "-map", "0:a:0", "-ac", "1", "-af", f"aresample={RATE}:async=1:first_pts=0",
               "-c:a", "pcm_s16le", raw)
        tool = denoiser()
        if tool:
            _denoise(tool, raw, quiet, Path(folder))
        else:
            ffmpeg("-i", raw, "-af", "afftdn=nr=12:nf=-40:tn=1", "-c:a", "pcm_s16le", quiet)
        ffmpeg("-i", quiet, "-af", POLISH, "-ar", RATE, "-c:a", "pcm_s16le", output)


def _denoise(tool: str, raw: Path, output: Path, folder: Path) -> None:
    """In chunks, because the tool loads whole files into memory."""
    with wave.open(str(raw)) as audio, wave.open(str(output), "wb") as out:
        out.setparams((1, 2, RATE, 0, "NONE", ""))
        total = audio.getnframes()
        for start in range(0, total, CHUNK):
            lead = min(start, WARMUP)
            audio.setpos(start - lead)
            size = min(CHUNK, total - start)
            part, done = folder / "part.wav", folder / "done"
            with wave.open(str(part), "wb") as f:
                f.setparams((1, 2, RATE, 0, "NONE", ""))
                # Padding: a clip shorter than the filter's window must not fail.
                f.writeframes(audio.readframes(lead + size) + b"\0" * RATE)
            # 30 dB is enough to hide a fan; removing everything makes voices metallic.
            proc = subprocess.run([tool, "-D", "-a", "30", "-o", str(done), str(part)], capture_output=True, text=True,
                                  errors="replace", stdin=subprocess.DEVNULL)
            if proc.returncode:
                raise RuntimeError(f"Lọc ồn lỗi: {proc.stderr[-500:]}")
            with wave.open(str(done / "part.wav")) as f:
                f.setpos(lead)
                out.writeframes(f.readframes(size).ljust(size * 2, b"\0"))
            shutil.rmtree(done)
