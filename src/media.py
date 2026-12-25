import json
import subprocess
from pathlib import Path


def run_checked(args):
    proc = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if proc.returncode:
        raise RuntimeError(proc.stderr[-4000:] or f"Command failed: {args[0]}")
    return proc.stdout


def probe_video(path):
    raw = run_checked([
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height,r_frame_rate:format=duration",
        "-of", "json", str(path)
    ])
    data = json.loads(raw)
    stream = data["streams"][0]
    numerator, denominator = stream.get("r_frame_rate", "30/1").split("/")
    fps = float(numerator) / max(float(denominator), 1.0)
    return {
        "width": int(stream["width"]), "height": int(stream["height"]),
        "fps": fps, "duration": float(data.get("format", {}).get("duration", 0))
    }


def has_audio(path):
    proc = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a:0",
         "-show_entries", "stream=index", "-of", "csv=p=0", str(path)],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
    )
    return proc.returncode == 0 and bool(proc.stdout.strip())


def extract_frames(input_path, frames_dir, cancel_event):
    frames_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(input_path),
        "-map", "0:v:0", "-vsync", "0", str(frames_dir / "%09d.png")
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    while proc.poll() is None:
        if cancel_event.wait(0.2):
            proc.terminate()
            try:
                proc.wait(timeout=4)
            except subprocess.TimeoutExpired:
                proc.kill()
            raise RuntimeError("Cancelled by user.")
    error = proc.stderr.read() if proc.stderr else ""
    if proc.returncode:
        raise RuntimeError(error[-3000:] or "Frame extraction failed.")
    frames = sorted(frames_dir.glob("*.png"))
    if not frames:
        raise RuntimeError("No video frames were extracted.")
    return frames


def encode_video(frames_dir, input_path, output_path, fps, cancel_event):
    audio = has_audio(input_path)
    base = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-framerate", f"{fps:.8f}", "-i", str(frames_dir / "%09d.png")
    ]
    if audio:
        base += ["-i", str(input_path), "-map", "0:v:0", "-map", "1:a:0?"]
    else:
        base += ["-map", "0:v:0"]
    common = ["-vf", "scale=3840:2160:flags=lanczos", "-pix_fmt", "yuv420p"]
    common += ["-c:a", "aac", "-b:a", "192k", "-shortest"] if audio else ["-an"]

    attempts = [
        base + common + ["-c:v", "h264_videotoolbox", "-b:v", "18M",
                         "-movflags", "+faststart", str(output_path)],
        base + common + ["-c:v", "libx264", "-preset", "medium", "-crf", "18",
                         "-movflags", "+faststart", str(output_path)]
    ]
    last_error = ""
    for command in attempts:
        if cancel_event.is_set():
            raise RuntimeError("Cancelled by user.")
        proc = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        while proc.poll() is None:
            if cancel_event.wait(0.2):
                proc.terminate()
                try:
                    proc.wait(timeout=4)
                except subprocess.TimeoutExpired:
                    proc.kill()
                raise RuntimeError("Cancelled by user.")
        error = proc.stderr.read() if proc.stderr else ""
        if proc.returncode == 0:
            return
        last_error = error[-3000:]
        Path(output_path).unlink(missing_ok=True)
    raise RuntimeError("Video encoding failed:\n" + last_error)
