"""Configuration dialog for API credentials."""

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QFileDialog, QMessageBox
)
from PyQt6.QtCore import Qt


class ConfigDialog(QDialog):
    """Dialog for configuring API credentials."""

    def __init__(self, config_manager, parent=None):
        super().__init__(parent)
        self.config_manager = config_manager
        self.setWindowTitle("API Konfiguration")
        self.setModal(True)
        self.setMinimumWidth(600)

        self._init_ui()
        self._load_values()

    def _init_ui(self):
        """Initialize UI components."""
        layout = QVBoxLayout()

        # Google Cloud Service Account
        layout.addWidget(QLabel("<b>Google Cloud Service Account</b>"))

        gc_layout = QHBoxLayout()
        self.gc_path_edit = QLineEdit()
        self.gc_path_edit.setPlaceholderText("Pfad zur Service Account JSON-Datei")
        gc_browse_btn = QPushButton("Durchsuchen...")
        gc_browse_btn.clicked.connect(self._browse_gc_file)

        gc_layout.addWidget(self.gc_path_edit)
        gc_layout.addWidget(gc_browse_btn)
        layout.addLayout(gc_layout)

        layout.addSpacing(20)

        # Gemini API Key
        layout.addWidget(QLabel("<b>Gemini API Key</b>"))

        self.gemini_key_edit = QLineEdit()
        self.gemini_key_edit.setPlaceholderText("Gemini API Key eingeben")
        self.gemini_key_edit.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(self.gemini_key_edit)

        show_key_btn = QPushButton("Anzeigen/Verbergen")
        show_key_btn.clicked.connect(self._toggle_key_visibility)
        layout.addWidget(show_key_btn)

        layout.addSpacing(30)

        # Buttons
        btn_layout = QHBoxLayout()
        save_btn = QPushButton("Speichern")
        save_btn.clicked.connect(self._save_config)
        cancel_btn = QPushButton("Abbrechen")
        cancel_btn.clicked.connect(self.reject)

        btn_layout.addStretch()
        btn_layout.addWidget(cancel_btn)
        btn_layout.addWidget(save_btn)

        layout.addLayout(btn_layout)

        self.setLayout(layout)

    def _load_values(self):
        """Load existing configuration values."""
        gc_path = self.config_manager.get('google_cloud.service_account_json', '')
        gemini_key = self.config_manager.get('gemini.api_key', '')

        self.gc_path_edit.setText(gc_path)
        self.gemini_key_edit.setText(gemini_key)

    def _browse_gc_file(self):
        """Browse for Google Cloud service account file."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Google Cloud Service Account JSON wählen",
            "",
            "JSON Files (*.json)"
        )

        if file_path:
            self.gc_path_edit.setText(file_path)

    def _toggle_key_visibility(self):
        """Toggle API key visibility."""
        if self.gemini_key_edit.echoMode() == QLineEdit.EchoMode.Password:
            self.gemini_key_edit.setEchoMode(QLineEdit.EchoMode.Normal)
        else:
            self.gemini_key_edit.setEchoMode(QLineEdit.EchoMode.Password)

    def _save_config(self):
        """Save configuration."""
        gc_path = self.gc_path_edit.text().strip()
        gemini_key = self.gemini_key_edit.text().strip()

        if not gc_path or not gemini_key:
            QMessageBox.warning(
                self,
                "Fehlende Eingaben",
                "Bitte füllen Sie alle Felder aus."
            )
            return

        # Update config
        self.config_manager.set('google_cloud.service_account_json', gc_path)
        self.config_manager.set('gemini.api_key', gemini_key)

        try:
            self.config_manager.save()
            QMessageBox.information(
                self,
                "Erfolg",
                "Konfiguration wurde gespeichert."
            )
            self.accept()
        except Exception as e:
            QMessageBox.critical(
                self,
                "Fehler",
                f"Fehler beim Speichern: {str(e)}"
            )
