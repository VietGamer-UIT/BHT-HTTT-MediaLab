"""MediaLab hub: one localhost app that owns projects, jobs and their state."""

import lecture  # noqa: F401  (puts the FFmpeg and Node.js that setup.ps1 downloaded on PATH)

# Bump when the hub API changes, so an old window still running is noticed.
VERSION = "2026.12.13"
