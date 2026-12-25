import sys
import shutil
from pathlib import Path
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFileDialog, QLineEdit, QProgressBar, QMessageBox
)
from src.worker import VideoWorker
from src.media import probe_video


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Mac AI Video Enhancer")
        self.setMinimumSize(700, 480)
        self.input_path = ""
        self.output_path = ""
        self.worker = None

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(28, 26, 28, 26)
        layout.setSpacing(14)

        title = QLabel("AI VIDEO ENHANCER")
        title.setObjectName("title")
        subtitle = QLabel("Local AI upscaling · 4K export · No watermark")
        subtitle.setObjectName("muted")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        self.input_edit = QLineEdit()
        self.input_edit.setReadOnly(True)
        self.input_edit.setPlaceholderText("Choose a video to enhance")
        row = QHBoxLayout()
        row.addWidget(self.input_edit, 1)
        browse = QPushButton("Choose video")
        browse.clicked.connect(self.choose_input)
        row.addWidget(browse)
        layout.addLayout(row)

        self.info = QLabel("Select a video to inspect its resolution and duration.")
        self.info.setObjectName("muted")
        layout.addWidget(self.info)

        self.output_edit = QLineEdit()
        self.output_edit.setReadOnly(True)
        self.output_edit.setPlaceholderText("Output path")
        row = QHBoxLayout()
        row.addWidget(self.output_edit, 1)
        save = QPushButton("Save as…")
        save.clicked.connect(self.choose_output)
        row.addWidget(save)
        layout.addLayout(row)

        self.status = QLabel("Ready")
        self.status.setObjectName("status")
        layout.addWidget(self.status)
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        layout.addWidget(self.progress)

        row = QHBoxLayout()
        self.start_btn = QPushButton("Enhance to 4K")
        self.start_btn.setObjectName("primary")
        self.start_btn.clicked.connect(self.start)
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.clicked.connect(self.cancel)
        row.addWidget(self.start_btn, 1)
        row.addWidget(self.cancel_btn)
        layout.addLayout(row)

        note = QLabel(
            "Real-ESRGAN reconstructs plausible detail; it cannot restore the exact "
            "information missing from a low-resolution source. Intel CPU processing can be slow."
        )
        note.setWordWrap(True)
        note.setObjectName("muted")
        layout.addWidget(note)
        layout.addStretch(1)

        self.setStyleSheet("""
            QMainWindow { background: #111318; }
            QWidget { color: #f3f4f6; font-size: 13px; }
            QLabel#title { font-size: 23px; font-weight: 700; letter-spacing: 2px; }
            QLabel#muted { color: #9ca3af; }
            QLabel#status { color: #d1d5db; padding-top: 8px; }
            QLineEdit {
                background: #1c2028; border: 1px solid #343a46; border-radius: 9px;
                padding: 11px; color: #f3f4f6;
            }
            QPushButton {
                background: #292f3a; border: 1px solid #3b4351; border-radius: 9px;
                padding: 11px 16px; font-weight: 600;
            }
            QPushButton:hover { background: #343c49; }
            QPushButton:disabled { color: #707784; background: #20242c; }
            QPushButton#primary { background: #e5e7eb; color: #111318; border: none; }
            QPushButton#primary:hover { background: #ffffff; }
            QProgressBar {
                border: 1px solid #343a46; border-radius: 7px; background: #1c2028;
                height: 14px; text-align: center; color: transparent;
            }
            QProgressBar::chunk { background: #a3aab7; border-radius: 6px; }
        """)

    def choose_input(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Choose video", str(Path.home()),
            "Video files (*.mp4 *.mov *.mkv *.avi *.webm *.m4v);;All files (*)"
        )
        if not path:
            return
        self.input_path = path
        self.input_edit.setText(path)
        self.output_path = str(Path(path).with_name(Path(path).stem + "_4k_enhanced.mp4"))
        self.output_edit.setText(self.output_path)
        try:
            data = probe_video(path)
            self.info.setText(
                f"{data['width']} × {data['height']} · {data['fps']:.2f} FPS · "
                f"{data['duration']:.1f} seconds"
            )
        except Exception as exc:
            self.info.setText(f"Metadata error: {exc}")

    def choose_output(self):
        default = self.output_path or str(Path.home() / "enhanced_4k.mp4")
        path, _ = QFileDialog.getSaveFileName(self, "Save enhanced video", default, "MP4 video (*.mp4)")
        if path:
            if not path.lower().endswith(".mp4"):
                path += ".mp4"
            self.output_path = path
            self.output_edit.setText(path)

    def start(self):
        if not self.input_path or not Path(self.input_path).is_file():
            QMessageBox.warning(self, "Choose a video", "Choose a valid source video first.")
            return
        if not self.output_path:
            QMessageBox.warning(self, "Choose output", "Choose an output path first.")
            return
        if Path(self.input_path).resolve() == Path(self.output_path).resolve():
            QMessageBox.warning(self, "Invalid output", "Output must be different from the source.")
            return
        if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
            QMessageBox.critical(
                self, "FFmpeg required",
                "FFmpeg and FFprobe are missing. Install Intel-compatible macOS binaries "
                "and make sure both commands are available in PATH."
            )
            return

        self.start_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)
        self.progress.setValue(0)
        self.status.setText("Starting AI model… first run downloads model weights.")
        self.worker = VideoWorker(self.input_path, self.output_path)
        self.worker.progress.connect(self.progress.setValue)
        self.worker.status.connect(self.status.setText)
        self.worker.finished_ok.connect(self.on_success)
        self.worker.failed.connect(self.on_failure)
        self.worker.start()

    def cancel(self):
        if self.worker:
            self.worker.cancel()
            self.status.setText("Cancellation requested…")

    def reset(self):
        self.start_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)

    def on_success(self, path):
        self.reset()
        self.progress.setValue(100)
        self.status.setText("Finished successfully.")
        QMessageBox.information(self, "Complete", f"Saved video:\n{path}")

    def on_failure(self, message):
        self.reset()
        self.status.setText("Could not complete.")
        QMessageBox.critical(self, "Enhancement failed", message)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
