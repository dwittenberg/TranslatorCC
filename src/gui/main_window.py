"""Main application window."""

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QTextEdit, QComboBox,
    QGroupBox, QGridLayout, QMessageBox, QFileDialog
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QThread
from PyQt6.QtGui import QFont
import sys
import traceback

from ..config import get_config
from ..pipeline.orchestrator import TranslationPipeline
from ..audio.device_manager import AudioDeviceManager
from ..storage.exporter import DataExporter
from .config_dialog import ConfigDialog
from .status_led import StatusLED


class MainWindow(QMainWindow):
    """Main application window for simultaneous translation."""

    # Signals for thread-safe UI updates
    interim_signal = pyqtSignal(str)
    final_signal = pyqtSignal(str)
    translation_signal = pyqtSignal(str)
    metrics_signal = pyqtSignal()

    # Signals for status LEDs
    audio_level_signal = pyqtSignal(float)
    stt_status_signal = pyqtSignal(str)
    translation_status_signal = pyqtSignal(str)
    tts_status_signal = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("TranslatorCC - Simultanübersetzung")
        self.setMinimumSize(1200, 800)

        self.config_manager = get_config()
        self.pipeline: TranslationPipeline = None
        self.device_manager = AudioDeviceManager()
        self.exporter = DataExporter(
            self.config_manager.get('output.base_path', './output')
        )

        # Language pairs
        self.language_pairs = {
            "Deutsch → Englisch": ("de", "en"),
            "Deutsch → Russisch": ("de", "ru"),
            "Russisch → Deutsch": ("ru", "de"),
            "Russisch → Englisch": ("ru", "en"),
            "Englisch → Russisch": ("en", "ru")
        }

        # Check configuration on startup
        if not self.config_manager.is_configured():
            self._show_config_dialog()

        self._init_ui()
        self._setup_signals()
        self._start_metrics_timer()

    def _init_ui(self):
        """Initialize user interface."""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout()
        central_widget.setLayout(main_layout)

        # Control Panel
        control_group = self._create_control_panel()
        main_layout.addWidget(control_group)

        # Status Panel with LEDs
        status_group = self._create_status_panel()
        main_layout.addWidget(status_group)

        # Text Display
        text_group = self._create_text_display()
        main_layout.addWidget(text_group, stretch=3)

        # Metrics Display
        metrics_group = self._create_metrics_display()
        main_layout.addWidget(metrics_group, stretch=1)

        # Export Panel
        export_group = self._create_export_panel()
        main_layout.addWidget(export_group)

    def _create_control_panel(self) -> QGroupBox:
        """Create control panel."""
        group = QGroupBox("Steuerung")
        layout = QGridLayout()

        # Language pair selection
        layout.addWidget(QLabel("Sprachrichtung:"), 0, 0)
        self.language_combo = QComboBox()
        self.language_combo.addItems(self.language_pairs.keys())
        layout.addWidget(self.language_combo, 0, 1)

        # Translation engine
        layout.addWidget(QLabel("Übersetzung:"), 0, 2)
        self.engine_combo = QComboBox()
        self.engine_combo.addItems(["Gemini", "Google Cloud"])
        layout.addWidget(self.engine_combo, 0, 3)

        # TTS Voice
        layout.addWidget(QLabel("Stimme:"), 0, 4)
        self.voice_combo = QComboBox()
        self.voice_combo.addItems(["Laomedeia (weiblich)", "Rasalgethi (männlich)"])
        layout.addWidget(self.voice_combo, 0, 5)

        # Audio devices
        layout.addWidget(QLabel("Audio-Eingang:"), 1, 0)
        self.input_device_combo = QComboBox()
        self._populate_input_devices()
        layout.addWidget(self.input_device_combo, 1, 1, 1, 2)

        layout.addWidget(QLabel("Audio-Ausgang:"), 1, 3)
        self.output_device_combo = QComboBox()
        self._populate_output_devices()
        layout.addWidget(self.output_device_combo, 1, 4, 1, 2)

        # Start/Stop button
        self.start_stop_btn = QPushButton("Start")
        self.start_stop_btn.clicked.connect(self._toggle_translation)
        self.start_stop_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                padding: 10px;
                font-size: 16px;
                font-weight: bold;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        """)
        layout.addWidget(self.start_stop_btn, 2, 0, 1, 3)

        # Config button
        config_btn = QPushButton("API Konfiguration")
        config_btn.clicked.connect(self._show_config_dialog)
        layout.addWidget(config_btn, 2, 3, 1, 3)

        group.setLayout(layout)
        return group

    def _create_status_panel(self) -> QGroupBox:
        """Create status panel with LED indicators."""
        group = QGroupBox("Komponentenstatus")
        layout = QHBoxLayout()

        # Audio Input LED with level indicator
        self.audio_led = StatusLED("Audio\nEingang", show_level=True)
        layout.addWidget(self.audio_led)

        # STT LED
        self.stt_led = StatusLED("STT\n(Sprache→Text)")
        layout.addWidget(self.stt_led)

        # Translation LED
        self.translation_led = StatusLED("Übersetzung\n(Gemini/GCloud)")
        layout.addWidget(self.translation_led)

        # TTS LED
        self.tts_led = StatusLED("TTS\n(Text→Sprache)")
        layout.addWidget(self.tts_led)

        layout.addStretch()

        group.setLayout(layout)
        return group

    def _create_text_display(self) -> QGroupBox:
        """Create text display area."""
        group = QGroupBox("Live-Übersetzung")
        layout = QVBoxLayout()

        # Original text
        layout.addWidget(QLabel("<b>Original:</b>"))
        self.original_text = QTextEdit()
        self.original_text.setReadOnly(True)
        self.original_text.setMaximumHeight(150)
        font = QFont("Courier", 11)
        self.original_text.setFont(font)
        layout.addWidget(self.original_text)

        # Interim result (smaller, gray)
        self.interim_label = QLabel("<i>Zwischenergebnis...</i>")
        self.interim_label.setStyleSheet("color: gray; font-style: italic;")
        self.interim_label.setWordWrap(True)
        layout.addWidget(self.interim_label)

        # Translated text
        layout.addWidget(QLabel("<b>Übersetzung:</b>"))
        self.translated_text = QTextEdit()
        self.translated_text.setReadOnly(True)
        self.translated_text.setMaximumHeight(150)
        self.translated_text.setFont(font)
        layout.addWidget(self.translated_text)

        group.setLayout(layout)
        return group

    def _create_metrics_display(self) -> QGroupBox:
        """Create metrics display area."""
        group = QGroupBox("Latenz-Metriken")
        layout = QGridLayout()

        # Current metrics
        layout.addWidget(QLabel("<b>Aktuell:</b>"), 0, 0)
        self.current_metrics_label = QLabel("---")
        layout.addWidget(self.current_metrics_label, 0, 1, 1, 3)

        # Statistics
        layout.addWidget(QLabel("<b>Durchschnitt:</b>"), 1, 0)
        self.avg_metrics_label = QLabel("---")
        layout.addWidget(self.avg_metrics_label, 1, 1, 1, 3)

        layout.addWidget(QLabel("<b>Median:</b>"), 2, 0)
        self.median_metrics_label = QLabel("---")
        layout.addWidget(self.median_metrics_label, 2, 1, 1, 3)

        layout.addWidget(QLabel("<b>P95:</b>"), 3, 0)
        self.p95_metrics_label = QLabel("---")
        layout.addWidget(self.p95_metrics_label, 3, 1, 1, 3)

        layout.addWidget(QLabel("<b>Segmente:</b>"), 4, 0)
        self.segment_count_label = QLabel("0")
        layout.addWidget(self.segment_count_label, 4, 1)

        layout.addWidget(QLabel("<b>Drift:</b>"), 4, 2)
        self.drift_label = QLabel("---")
        layout.addWidget(self.drift_label, 4, 3)

        group.setLayout(layout)
        return group

    def _create_export_panel(self) -> QGroupBox:
        """Create export panel."""
        group = QGroupBox("Datenexport")
        layout = QHBoxLayout()

        export_btn = QPushButton("Alle Dateien exportieren")
        export_btn.clicked.connect(self._export_all)
        layout.addWidget(export_btn)

        open_folder_btn = QPushButton("Ausgabeordner öffnen")
        open_folder_btn.clicked.connect(self._open_output_folder)
        layout.addWidget(open_folder_btn)

        layout.addStretch()

        self.export_status_label = QLabel("")
        layout.addWidget(self.export_status_label)

        group.setLayout(layout)
        return group

    def _setup_signals(self):
        """Setup signal connections."""
        self.interim_signal.connect(self._update_interim_text)
        self.final_signal.connect(self._update_final_text)
        self.translation_signal.connect(self._update_translation_text)
        self.metrics_signal.connect(self._update_metrics_display)

        # Status LED signals
        self.audio_level_signal.connect(self._update_audio_level)
        self.stt_status_signal.connect(self._update_stt_status)
        self.translation_status_signal.connect(self._update_translation_status)
        self.tts_status_signal.connect(self._update_tts_status)

    def _start_metrics_timer(self):
        """Start timer for periodic metrics updates."""
        self.metrics_timer = QTimer()
        self.metrics_timer.timeout.connect(lambda: self.metrics_signal.emit())
        self.metrics_timer.start(1000)  # Update every second

    def _populate_input_devices(self):
        """Populate input device dropdown."""
        devices = self.device_manager.list_input_devices()
        self.input_device_combo.clear()

        for device in devices:
            self.input_device_combo.addItem(
                f"{device['name']} ({device['sample_rate']} Hz)",
                device['index']
            )

        # Select default
        default = self.device_manager.get_default_input_device()
        if default:
            for i in range(self.input_device_combo.count()):
                if self.input_device_combo.itemData(i) == default['index']:
                    self.input_device_combo.setCurrentIndex(i)
                    break

    def _populate_output_devices(self):
        """Populate output device dropdown."""
        devices = self.device_manager.list_output_devices()
        self.output_device_combo.clear()

        for device in devices:
            self.output_device_combo.addItem(
                f"{device['name']} ({device['sample_rate']} Hz)",
                device['index']
            )

        # Select default
        default = self.device_manager.get_default_output_device()
        if default:
            for i in range(self.output_device_combo.count()):
                if self.output_device_combo.itemData(i) == default['index']:
                    self.output_device_combo.setCurrentIndex(i)
                    break

    def _show_config_dialog(self):
        """Show configuration dialog."""
        dialog = ConfigDialog(self.config_manager, self)
        if dialog.exec():
            # Reload configuration
            self.config_manager.load()

    def _toggle_translation(self):
        """Toggle translation on/off."""
        if self.pipeline is None or not self.pipeline.is_running:
            self._start_translation()
        else:
            self._stop_translation()

    def _start_translation(self):
        """Start translation pipeline."""
        try:
            # Check configuration
            if not self.config_manager.is_configured():
                QMessageBox.warning(
                    self,
                    "Konfiguration fehlt",
                    "Bitte konfigurieren Sie zuerst die API-Zugangsdaten."
                )
                self._show_config_dialog()
                return

            # Get selected language pair
            lang_pair_name = self.language_combo.currentText()
            source_lang, target_lang = self.language_pairs[lang_pair_name]

            # Get audio configuration
            audio_config = self.config_manager.get('audio')
            audio_config['input_device_index'] = self.input_device_combo.currentData()
            audio_config['output_device_index'] = self.output_device_combo.currentData()

            # Initialize pipeline
            self.pipeline = TranslationPipeline(
                google_service_account=self.config_manager.get('google_cloud.service_account_json'),
                gemini_api_key=self.config_manager.get('gemini.api_key'),
                style_prompt=self.config_manager.get('translation.style_prompt'),
                audio_config=audio_config
            )

            # Set callbacks
            self.pipeline.on_interim_result = lambda text: self.interim_signal.emit(text)
            self.pipeline.on_final_result = lambda text: self.final_signal.emit(text)
            self.pipeline.on_translation = lambda text: self.translation_signal.emit(text)

            # Set status callbacks for LEDs
            self.pipeline.on_audio_level = lambda level: self.audio_level_signal.emit(level)
            self.pipeline.on_stt_status = lambda status: self.stt_status_signal.emit(status)
            self.pipeline.on_translation_status = lambda status: self.translation_status_signal.emit(status)
            self.pipeline.on_tts_status = lambda status: self.tts_status_signal.emit(status)

            # Set translation engine
            use_gemini = self.engine_combo.currentText() == "Gemini"
            self.pipeline.set_translation_engine(use_gemini)

            # Set voice
            voice_text = self.voice_combo.currentText()
            voice = "Laomedeia" if "Laomedeia" in voice_text else "Rasalgethi"
            self.pipeline.set_tts_voice(voice)

            # Start new export session
            self.exporter.start_session()

            # Start pipeline
            self.pipeline.start(source_lang, target_lang)

            # Set audio LED to idle state
            self.audio_led.set_state("idle")

            # Update UI
            self.start_stop_btn.setText("Stop")
            self.start_stop_btn.setStyleSheet("""
                QPushButton {
                    background-color: #f44336;
                    color: white;
                    padding: 10px;
                    font-size: 16px;
                    font-weight: bold;
                    border-radius: 5px;
                }
                QPushButton:hover {
                    background-color: #da190b;
                }
            """)

            # Disable configuration changes during operation
            self.language_combo.setEnabled(False)
            self.input_device_combo.setEnabled(False)
            self.output_device_combo.setEnabled(False)

        except Exception as e:
            QMessageBox.critical(
                self,
                "Fehler beim Start",
                f"Fehler beim Starten der Übersetzung:\n{str(e)}\n\n{traceback.format_exc()}"
            )

    def _stop_translation(self):
        """Stop translation pipeline."""
        if self.pipeline:
            self.pipeline.stop()

        # Reset all LEDs
        self.audio_led.set_state("off")
        self.audio_led.set_level(0.0)
        self.stt_led.set_state("off")
        self.translation_led.set_state("off")
        self.tts_led.set_state("off")

        # Update UI
        self.start_stop_btn.setText("Start")
        self.start_stop_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                padding: 10px;
                font-size: 16px;
                font-weight: bold;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        """)

        # Re-enable controls
        self.language_combo.setEnabled(True)
        self.input_device_combo.setEnabled(True)
        self.output_device_combo.setEnabled(True)

        # Auto-export on stop
        self._export_all()

    def _update_interim_text(self, text: str):
        """Update interim result display."""
        self.interim_label.setText(f"<i>{text}</i>")

    def _update_final_text(self, text: str):
        """Update final original text display."""
        self.interim_label.setText("<i>Zwischenergebnis...</i>")
        self.original_text.append(text)
        self.original_text.ensureCursorVisible()

    def _update_translation_text(self, text: str):
        """Update translation text display."""
        self.translated_text.append(text)
        self.translated_text.ensureCursorVisible()

    def _update_audio_level(self, level: float):
        """Update audio level indicator."""
        self.audio_led.set_level(level)

    def _update_stt_status(self, status: str):
        """Update STT status LED."""
        if status == "active":
            self.stt_led.blink()
        else:
            self.stt_led.set_state(status)

    def _update_translation_status(self, status: str):
        """Update translation status LED."""
        if status == "active":
            self.translation_led.blink()
        else:
            self.translation_led.set_state(status)

    def _update_tts_status(self, status: str):
        """Update TTS status LED."""
        if status == "active":
            self.tts_led.blink()
        else:
            self.tts_led.set_state(status)

    def _update_metrics_display(self):
        """Update metrics display."""
        if not self.pipeline:
            return

        metrics = self.pipeline.get_metrics()
        segments = metrics.get_segments()

        # Update segment count
        self.segment_count_label.setText(str(len(segments)))

        if not segments:
            return

        # Get latest segment
        latest = metrics.get_latest_segment()
        if latest:
            current_text = f"Total: {latest.get('latency_total', 0):.2f}s | "
            current_text += f"STT: {latest.get('latency_stt', 0):.2f}s | "
            current_text += f"Trans: {latest.get('latency_translate', 0):.2f}s | "
            current_text += f"TTS: {latest.get('latency_tts', 0):.2f}s"
            self.current_metrics_label.setText(current_text)

            if latest.get('drift') is not None:
                self.drift_label.setText(f"{latest.get('drift'):.2f}s")

        # Get statistics
        stats = metrics.get_statistics()
        if 'latency_total' in stats:
            avg_text = f"{stats['latency_total']['mean']:.2f}s"
            self.avg_metrics_label.setText(avg_text)

            median_text = f"{stats['latency_total']['median']:.2f}s"
            self.median_metrics_label.setText(median_text)

            p95_text = f"{stats['latency_total']['p95']:.2f}s"
            self.p95_metrics_label.setText(p95_text)

    def _export_all(self):
        """Export all data to files."""
        if not self.pipeline:
            return

        try:
            metrics = self.pipeline.get_metrics()
            segments = metrics.get_segments()

            if not segments:
                self.export_status_label.setText("Keine Daten zum Exportieren")
                return

            statistics = metrics.get_statistics()

            # Export all formats
            files = self.exporter.export_all(segments, statistics)

            self.export_status_label.setText(
                f"✓ Exportiert: {len(files)} Dateien"
            )

        except Exception as e:
            QMessageBox.critical(
                self,
                "Export-Fehler",
                f"Fehler beim Exportieren: {str(e)}"
            )

    def _open_output_folder(self):
        """Open output folder in file manager."""
        import subprocess
        import platform

        folder_path = self.exporter.get_session_path()

        try:
            if platform.system() == "Windows":
                subprocess.run(["explorer", folder_path])
            elif platform.system() == "Darwin":  # macOS
                subprocess.run(["open", folder_path])
            else:  # Linux
                subprocess.run(["xdg-open", folder_path])
        except Exception as e:
            QMessageBox.warning(
                self,
                "Fehler",
                f"Ordner konnte nicht geöffnet werden:\n{folder_path}\n\n{str(e)}"
            )

    def closeEvent(self, event):
        """Handle window close event."""
        if self.pipeline and self.pipeline.is_running:
            reply = QMessageBox.question(
                self,
                "Übersetzung läuft",
                "Die Übersetzung läuft noch. Wirklich beenden?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )

            if reply == QMessageBox.StandardButton.Yes:
                self._stop_translation()
                if self.pipeline:
                    self.pipeline.cleanup()
                self.device_manager.close()
                event.accept()
            else:
                event.ignore()
        else:
            if self.pipeline:
                self.pipeline.cleanup()
            self.device_manager.close()
            event.accept()
