"""Configuration management with encryption support."""

import json
import os
import platform
from pathlib import Path
from typing import Dict, Any, Optional
from cryptography.fernet import Fernet
import base64
import hashlib


class ConfigManager:
    """Manages application configuration with encrypted credential storage."""

    def __init__(self, config_path: str = "config.json"):
        self.config_path = Path(config_path)
        self.config: Dict[str, Any] = {}
        self._cipher: Optional[Fernet] = None
        self._setup_encryption()
        self.load()

    def _setup_encryption(self):
        """Setup encryption using machine-specific key."""
        # Use machine-specific data to generate encryption key
        # platform.node() and platform.machine() work on Windows, Linux, and macOS
        machine_id = platform.node() + platform.machine()
        key = base64.urlsafe_b64encode(
            hashlib.sha256(machine_id.encode()).digest()
        )
        self._cipher = Fernet(key)

    def _encrypt_value(self, value: str) -> str:
        """Encrypt a string value."""
        if not value:
            return ""
        return self._cipher.encrypt(value.encode()).decode()

    def _decrypt_value(self, encrypted: str) -> str:
        """Decrypt a string value."""
        if not encrypted:
            return ""
        try:
            return self._cipher.decrypt(encrypted.encode()).decode()
        except Exception:
            return ""

    def load(self) -> bool:
        """Load configuration from file."""
        if not self.config_path.exists():
            self.config = self._get_default_config()
            return False

        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                self.config = json.load(f)

            # Decrypt sensitive fields
            if 'gemini' in self.config and 'api_key_encrypted' in self.config['gemini']:
                self.config['gemini']['api_key'] = self._decrypt_value(
                    self.config['gemini']['api_key_encrypted']
                )

            return True
        except Exception as e:
            print(f"Error loading config: {e}")
            self.config = self._get_default_config()
            return False

    def save(self):
        """Save configuration to file with encryption."""
        save_config = self.config.copy()

        # Encrypt Gemini API key
        if 'gemini' in save_config and 'api_key' in save_config['gemini']:
            api_key = save_config['gemini']['api_key']
            if api_key:
                save_config['gemini']['api_key_encrypted'] = self._encrypt_value(api_key)
                del save_config['gemini']['api_key']

        with open(self.config_path, 'w', encoding='utf-8') as f:
            json.dump(save_config, f, indent=2, ensure_ascii=False)

    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration."""
        return {
            "google_cloud": {
                "service_account_json": ""
            },
            "gemini": {
                "api_key": ""
            },
            "audio": {
                "sample_rate": 48000,
                "channels": 1,
                "sample_width": 2,
                "chunk_duration_ms": 100,
                "input_device_index": None,
                "output_device_index": None,
                "vad": {
                    "enabled": True,
                    "speech_threshold": 0.02,
                    "pause_duration": 2.0,
                    "silence_injection_duration": 1.0
                }
            },
            "translation": {
                "default_engine": "gemini",
                "style_prompt": "Übersetze natürlich und in einfacher Sprache, geeignet für Zuhörer in Gottesdiensten."
            },
            "tts": {
                "default_voice": "Laomedeia"
            },
            "output": {
                "base_path": "./output"
            }
        }

    def get(self, key_path: str, default: Any = None) -> Any:
        """Get configuration value using dot notation."""
        keys = key_path.split('.')
        value = self.config
        for key in keys:
            if isinstance(value, dict):
                value = value.get(key)
            else:
                return default
            if value is None:
                return default
        return value

    def set(self, key_path: str, value: Any):
        """Set configuration value using dot notation."""
        keys = key_path.split('.')
        config = self.config
        for key in keys[:-1]:
            if key not in config:
                config[key] = {}
            config = config[key]
        config[keys[-1]] = value

    def is_configured(self) -> bool:
        """Check if essential configuration is present."""
        return bool(
            self.get('google_cloud.service_account_json') and
            self.get('gemini.api_key')
        )


# Global config instance
_config_manager: Optional[ConfigManager] = None


def get_config() -> ConfigManager:
    """Get global configuration manager instance."""
    global _config_manager
    if _config_manager is None:
        _config_manager = ConfigManager()
    return _config_manager
