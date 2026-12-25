# Mac AI Video Enhancer

A local macOS desktop app using Real-ESRGAN for AI frame enhancement and FFmpeg for video/audio handling.

## Features
- AI enhancement with Real-ESRGAN x4plus.
- 360p, 480p, 720p and 1080p source support.
- 4K UHD (3840x2160) MP4 output.
- Original audio stream preserved when present.
- Progress display, cancellation, temporary-file cleanup.
- No watermark; processing is local after model download.

**Performance note:** AI cannot recover exact detail that was never recorded. 360p-to-4K is computationally demanding. On an Intel MacBook Pro, Real-ESRGAN generally runs on CPU and can be much slower than the video's duration. VideoToolbox accelerates supported encoding, not neural-network inference.

## Requirements
- macOS; Python 3.10 recommended. For Intel Macs, this project pins PyTorch 2.2.2 and torchvision 0.17.2 because official macOS x86_64 PyTorch wheels stopped after the 2.2 release line.
- FFmpeg and FFprobe: install compatible macOS Intel binaries and ensure both are on PATH.
- 16 GB RAM recommended.
- Internet for the first model-weight download.

## Install
```bash
cd mac_ai_video_enhancer
python3.10 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip wheel setuptools
pip install -r requirements.txt
python main.py
```

The Real-ESRGAN x4plus weights download automatically on first run. Subsequent runs use the cached weights.

## Troubleshooting
- If `ffmpeg` or `ffprobe` is missing, install macOS Intel-compatible static binaries and add their folder to PATH.
- If package installation fails, use Python 3.10 in a fresh virtual environment.
- If processing is slow, that is expected on CPU-only Intel hardware; close other heavy apps.
- Keep several GB of free disk space for extracted and enhanced frames.

## Technical notes
The app extracts frames to temporary storage, enhances one frame at a time, then encodes the sequence and maps the source audio. This avoids holding the entire video in RAM. The current version exports to a fixed 16:9 3840x2160 canvas; non-16:9 sources are stretched. Third-party model/library licenses apply; review them before redistribution or commercial use.

## Intel Mac compatibility
PyTorch stopped publishing official macOS x86_64 wheels after the 2.2 release line. The requirements therefore pin torch 2.2.2 and torchvision 0.17.2 for Intel Macs. The app uses CPU inference; no NVIDIA CUDA acceleration is available on this Mac.
