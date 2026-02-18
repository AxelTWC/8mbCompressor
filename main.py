import sys
import os
import subprocess
import json
from pathlib import Path
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QLineEdit, QFileDialog, QProgressBar,
    QSpinBox, QMessageBox, QTextEdit, QGroupBox, QFormLayout,
    QComboBox, QRadioButton, QButtonGroup
)
from PyQt5.QtCore import QThread, pyqtSignal, Qt
from PyQt5.QtGui import QFont, QIcon


class CompressionWorker(QThread):
    """Worker thread for video compression"""
    progress = pyqtSignal(int)
    finished = pyqtSignal(bool, str)
    log = pyqtSignal(str)
    
    def __init__(self, input_file, output_file, target_size_mb, compression_mode='balanced'):
        super().__init__()
        self.input_file = input_file
        self.output_file = output_file
        self.target_size_mb = target_size_mb
        self.compression_mode = compression_mode
        
    def run(self):
        try:
            # Check if FFmpeg is installed
            try:
                result = subprocess.run(['ffmpeg', '-version'], 
                                      capture_output=True, timeout=5)
                if result.returncode != 0:
                    raise FileNotFoundError("FFmpeg not found")
            except FileNotFoundError:
                self.log.emit("ERROR: FFmpeg is not installed or not in PATH")
                self.finished.emit(False, "FFmpeg is required but not installed. "
                                 "Please install FFmpeg from https://ffmpeg.org/download.html")
                return
            
            # Get video duration
            self.log.emit(f"Analyzing video: {self.input_file}")
            duration_cmd = [
                'ffmpeg', '-i', self.input_file
            ]
            
            result = subprocess.run(duration_cmd, capture_output=True, text=True)
            duration_str = None
            for line in result.stderr.split('\n'):
                if 'Duration:' in line:
                    duration_str = line.split('Duration:')[1].split(',')[0].strip()
                    break
            
            if not duration_str:
                raise ValueError("Could not determine video duration")
            
            # Parse duration (HH:MM:SS.MS format)
            parts = duration_str.split(':')
            hours = int(parts[0])
            minutes = int(parts[1])
            seconds = float(parts[2])
            total_seconds = hours * 3600 + minutes * 60 + seconds
            
            self.log.emit(f"Video duration: {duration_str}")
            
            # Calculate required bitrate
            # target_size_mb is the desired final file size
            # formula: bitrate (kb/s) = (target_size * 8 * 1024) / duration_seconds
            target_size_bytes = self.target_size_mb * 1024 * 1024
            target_bitrate_kbps = int((target_size_bytes * 8) / total_seconds / 1024)
            
            # Ensure minimum bitrate for quality
            if target_bitrate_kbps < 100:
                target_bitrate_kbps = 100
            
            self.log.emit(f"Target size: {self.target_size_mb}MB")
            self.log.emit(f"Calculated bitrate: {target_bitrate_kbps}kbps")
            self.log.emit(f"Compression mode: {self.compression_mode}")
            self.log.emit("Starting compression...")
            
            # Build compression command based on mode
            compress_cmd = ['ffmpeg', '-i', self.input_file]
            
            if self.compression_mode == 'quality':
                # Quality Priority: Reduce frame rate to maintain quality
                self.log.emit("Using Quality Priority - Reducing frame rate for better quality")
                compress_cmd.extend([
                    '-r', '18',  # Reduce to 18 fps
                    '-b:v', f'{int(target_bitrate_kbps * 1.2)}k',  # Slightly higher video bitrate
                    '-b:a', '48k',  # Lower audio bitrate to save space
                    '-codec:v', 'libx264',
                    '-preset', 'slow',  # Better compression quality
                    '-crf', '23',  # Lower CRF = better quality
                ])
            elif self.compression_mode == 'framerate':
                # Frame Rate Priority: Maintain frame rate but reduce quality
                self.log.emit("Using Frame Rate Priority - Maintaining frame rate")
                compress_cmd.extend([
                    '-b:v', f'{int(target_bitrate_kbps * 0.85)}k',  # Lower video bitrate
                    '-b:a', '32k',  # Even lower audio bitrate
                    '-codec:v', 'libx264',
                    '-preset', 'veryfast',  # Faster encoding, less compression
                    '-crf', '28',  # Higher CRF = lower quality but faster
                    '-maxrate', f'{target_bitrate_kbps}k',
                    '-bufsize', f'{target_bitrate_kbps * 2}k',
                ])
            else:
                # Balanced mode (default)
                self.log.emit("Using Balanced mode")
                compress_cmd.extend([
                    '-b:v', f'{target_bitrate_kbps}k',
                    '-b:a', '64k',
                    '-codec:v', 'libx264',
                    '-preset', 'medium',
                ])
            
            compress_cmd.extend(['-y', self.output_file])  # Overwrite output file
            
            process = subprocess.Popen(
                compress_cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                universal_newlines=True
            )
            
            # Monitor progress
            for line in process.stderr:
                if 'frame=' in line:
                    # Extract frame information and calculate progress
                    try:
                        # Parse lines like: frame=1500 fps=600 q=25.0 Lsize=...
                        frame_str = [x for x in line.split() if 'frame=' in x][0]
                        frame_num = int(frame_str.split('=')[1])
                        
                        # Estimate fps from the output
                        fps_str = [x for x in line.split() if 'fps=' in x]
                        if fps_str:
                            fps = int(float(fps_str[0].split('=')[1]))
                            # Calculate progress percentage
                            progress_percent = int((frame_num / (total_seconds * 30)) * 100)
                            if progress_percent > 100:
                                progress_percent = 100
                            if progress_percent >= 0:
                                self.progress.emit(progress_percent)
                    except:
                        pass
                    
                    self.log.emit(line.strip())
                elif 'error' in line.lower():
                    self.log.emit(f"ERROR: {line.strip()}")
            
            process.wait()
            
            if process.returncode != 0:
                raise subprocess.CalledProcessError(process.returncode, compress_cmd)
            
            # Check output file size
            output_size_mb = os.path.getsize(self.output_file) / (1024 * 1024)
            self.log.emit(f"Compression complete!")
            self.log.emit(f"Output file size: {output_size_mb:.2f}MB")
            
            self.progress.emit(100)
            self.finished.emit(True, f"Compression successful!\n"
                             f"Output: {self.output_file}\n"
                             f"Size: {output_size_mb:.2f}MB")
            
        except Exception as e:
            self.log.emit(f"ERROR: {str(e)}")
            self.finished.emit(False, f"Compression failed: {str(e)}")


class VideoCompressorApp(QMainWindow):
    """Main application window"""
    
    def __init__(self):
        super().__init__()
        self.worker = None
        self.init_ui()
        
    def init_ui(self):
        """Initialize the UI"""
        self.setWindowTitle("MP4 Video Compressor")
        self.setGeometry(100, 100, 900, 700)
        
        # Main widget
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        layout = QVBoxLayout()
        
        # Title
        title = QLabel("MP4 Video Compressor")
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title.setFont(title_font)
        layout.addWidget(title)
        
        # Input file selection
        input_group = QGroupBox("Select Video")
        input_layout = QHBoxLayout()
        self.input_line = QLineEdit()
        self.input_line.setPlaceholderText("Select an MP4 file...")
        self.input_line.setReadOnly(True)
        input_btn = QPushButton("Browse")
        input_btn.clicked.connect(self.select_input_file)
        input_layout.addWidget(QLabel("Input:"))
        input_layout.addWidget(self.input_line)
        input_layout.addWidget(input_btn)
        input_group.setLayout(input_layout)
        layout.addWidget(input_group)
        
        # Output file selection
        output_group = QGroupBox("Save Location")
        output_layout = QHBoxLayout()
        self.output_line = QLineEdit()
        self.output_line.setPlaceholderText("Output file path...")
        output_btn = QPushButton("Browse")
        output_btn.clicked.connect(self.select_output_file)
        output_layout.addWidget(QLabel("Output:"))
        output_layout.addWidget(self.output_line)
        output_layout.addWidget(output_btn)
        output_group.setLayout(output_layout)
        layout.addWidget(output_group)
        
        # Settings
        settings_group = QGroupBox("Compression Settings")
        settings_layout = QFormLayout()
        
        self.size_spinbox = QSpinBox()
        self.size_spinbox.setMinimum(1)
        self.size_spinbox.setMaximum(100)
        self.size_spinbox.setValue(8)
        self.size_spinbox.setSuffix(" MB")
        settings_layout.addRow("Target Size:", self.size_spinbox)
        
        # Compression mode selection
        mode_label = QLabel("Compression Mode:")
        self.mode_combo = QComboBox()
        self.mode_combo.addItem("⚖️ Balanced", "balanced")
        self.mode_combo.addItem("🎨 Quality Priority (Reduce FPS)", "quality")
        self.mode_combo.addItem("🎬 Frame Rate Priority (Reduce Quality)", "framerate")
        self.mode_combo.setCurrentIndex(0)
        self.mode_combo.currentIndexChanged.connect(self.update_mode_description)
        settings_layout.addRow(mode_label, self.mode_combo)
        
        # Mode description
        self.mode_desc = QLabel("Balanced quality and frame rate")
        self.mode_desc.setStyleSheet("color: #666; font-size: 10px; font-style: italic;")
        self.mode_desc.setWordWrap(True)
        settings_layout.addRow("", self.mode_desc)
        
        settings_group.setLayout(settings_layout)
        layout.addWidget(settings_group)
        
        # Progress section
        progress_group = QGroupBox("Compression Progress")
        progress_layout = QVBoxLayout()
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        progress_layout.addWidget(self.progress_bar)
        
        progress_group.setLayout(progress_layout)
        layout.addWidget(progress_group)
        
        # Log section
        log_group = QGroupBox("Log")
        log_layout = QVBoxLayout()
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMaximumHeight(150)
        log_layout.addWidget(self.log_text)
        log_group.setLayout(log_layout)
        layout.addWidget(log_group)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        self.compress_btn = QPushButton("Start Compression")
        self.compress_btn.setStyleSheet(
            "QPushButton { background-color: #4CAF50; color: white; "
            "padding: 10px; font-weight: bold; border-radius: 5px; }"
        )
        self.compress_btn.clicked.connect(self.start_compression)
        
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.clicked.connect(self.cancel_compression)
        
        self.open_output_btn = QPushButton("Open Output Folder")
        self.open_output_btn.setEnabled(False)
        self.open_output_btn.clicked.connect(self.open_output_folder)
        
        button_layout.addWidget(self.compress_btn)
        button_layout.addWidget(self.cancel_btn)
        button_layout.addWidget(self.open_output_btn)
        
        layout.addLayout(button_layout)
        
        main_widget.setLayout(layout)
        
    def update_mode_description(self):
        """Update the description based on selected mode"""
        mode = self.mode_combo.currentData()
        descriptions = {
            'balanced': 'Balanced quality and frame rate - good for general use',
            'quality': 'Reduces frame rate (~18 FPS) but maintains better visual quality - best for content where detail matters more than motion',
            'framerate': 'Maintains original frame rate but reduces quality - best for action or sports videos where smooth motion is critical'
        }
        self.mode_desc.setText(descriptions.get(mode, ''))
    
    def select_input_file(self):
        """Select input MP4 file"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select MP4 Video", "", "MP4 Files (*.mp4);;All Files (*)"
        )
        if file_path:
            self.input_line.setText(file_path)
            # Auto-fill output path
            base_name = Path(file_path).stem
            output_path = str(Path(file_path).parent / f"{base_name}_compressed.mp4")
            self.output_line.setText(output_path)
    
    def select_output_file(self):
        """Select output file path"""
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Save Compressed Video", "", "MP4 Files (*.mp4)"
        )
        if file_path:
            if not file_path.endswith('.mp4'):
                file_path += '.mp4'
            self.output_line.setText(file_path)
    
    def start_compression(self):
        """Start video compression"""
        input_file = self.input_line.text().strip()
        output_file = self.output_line.text().strip()
        target_size = self.size_spinbox.value()
        
        # Validation
        if not input_file:
            QMessageBox.warning(self, "Error", "Please select an input file")
            return
        
        if not os.path.exists(input_file):
            QMessageBox.warning(self, "Error", "Input file does not exist")
            return
        
        if not output_file:
            QMessageBox.warning(self, "Error", "Please specify an output file path")
            return
        
        # Check if output file exists
        if os.path.exists(output_file):
            reply = QMessageBox.question(
                self, "File Exists",
                f"Output file already exists. Overwrite?",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.No:
                return
        
        # Get compression mode
        compression_mode = self.mode_combo.currentData()
        
        # Disable UI
        self.compress_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)
        self.input_line.setEnabled(False)
        self.output_line.setEnabled(False)
        self.size_spinbox.setEnabled(False)
        self.mode_combo.setEnabled(False)
        self.progress_bar.setValue(0)
        self.log_text.clear()
        
        # Start worker thread
        self.worker = CompressionWorker(input_file, output_file, target_size, compression_mode)
        self.worker.progress.connect(self.update_progress)
        self.worker.finished.connect(self.compression_finished)
        self.worker.log.connect(self.log_message)
        self.worker.start()
    
    def cancel_compression(self):
        """Cancel compression"""
        if self.worker and self.worker.isRunning():
            self.worker.terminate()
            self.worker.wait()
            self.log_text.append("Compression cancelled by user")
            self.reset_ui()
    
    def update_progress(self, value):
        """Update progress bar"""
        self.progress_bar.setValue(value)
    
    def log_message(self, message):
        """Add message to log"""
        self.log_text.append(message)
        # Auto-scroll to bottom
        self.log_text.verticalScrollBar().setValue(
            self.log_text.verticalScrollBar().maximum()
        )
    
    def compression_finished(self, success, message):
        """Called when compression finishes"""
        self.reset_ui()
        
        if success:
            result = QMessageBox.information(
                self, "Success", message + "\n\nOpen output folder?",
                QMessageBox.Yes | QMessageBox.No
            )
            if result == QMessageBox.Yes:
                self.open_output_folder()
            self.open_output_btn.setEnabled(True)
        else:
            QMessageBox.critical(self, "Error", message)
    
    def reset_ui(self):
        """Reset UI after compression"""
        self.compress_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        self.input_line.setEnabled(True)
        self.output_line.setEnabled(True)
        self.size_spinbox.setEnabled(True)
        self.mode_combo.setEnabled(True)
    
    def open_output_folder(self):
        """Open output folder in file explorer"""
        output_file = self.output_line.text().strip()
        if output_file and os.path.exists(output_file):
            output_dir = os.path.dirname(output_file)
            os.startfile(output_dir)


def main():
    app = QApplication(sys.argv)
    window = VideoCompressorApp()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
