import threading
import tempfile
import shutil
from pathlib import Path
from PySide6.QtCore import QThread, Signal
from src.media import probe_video, extract_frames, encode_video
from src.enhancer import RealESRGANEnhancer


class VideoWorker(QThread):
    progress = Signal(int)
    status = Signal(str)
    finished_ok = Signal(str)
    failed = Signal(str)

    def __init__(self, input_path, output_path):
        super().__init__()
        self.input_path = input_path
        self.output_path = output_path
        self.cancel_event = threading.Event()

    def cancel(self):
        self.cancel_event.set()

    def run(self):
        temp_root = Path(tempfile.mkdtemp(prefix="mac_ai_enhancer_"))
        try:
            self.status.emit("Reading video metadata…")
            metadata = probe_video(self.input_path)
            self.status.emit("Loading Real-ESRGAN AI model…")
            enhancer = RealESRGANEnhancer()

            source_dir = temp_root / "source"
            enhanced_dir = temp_root / "enhanced"
            enhanced_dir.mkdir(parents=True, exist_ok=True)
            self.status.emit("Extracting frames…")
            frames = extract_frames(self.input_path, source_dir, self.cancel_event)
            total = len(frames)

            for index, frame in enumerate(frames, 1):
                if self.cancel_event.is_set():
                    raise RuntimeError("Cancelled by user.")
                enhancer.enhance(frame, enhanced_dir / frame.name)
                self.progress.emit(min(90, int(index * 90 / total)))
                if index == 1 or index % 5 == 0 or index == total:
                    self.status.emit(f"AI enhancing frame {index:,} of {total:,}…")

            self.status.emit("Encoding 4K video and restoring audio…")
            encode_video(enhanced_dir, self.input_path, self.output_path,
                         metadata["fps"], self.cancel_event)
            self.progress.emit(100)
            self.finished_ok.emit(self.output_path)
        except Exception as exc:
            self.failed.emit(str(exc))
        finally:
            shutil.rmtree(temp_root, ignore_errors=True)
