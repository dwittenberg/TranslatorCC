"""Audio device management and enumeration."""

import pyaudio
from typing import List, Dict, Optional


class AudioDeviceManager:
    """Manages audio device enumeration and selection."""

    def __init__(self):
        self.pa = pyaudio.PyAudio()

    def list_input_devices(self) -> List[Dict]:
        """List all available input devices."""
        devices = []
        for i in range(self.pa.get_device_count()):
            info = self.pa.get_device_info_by_index(i)
            if info['maxInputChannels'] > 0:
                devices.append({
                    'index': i,
                    'name': info['name'],
                    'channels': info['maxInputChannels'],
                    'sample_rate': int(info['defaultSampleRate'])
                })
        return devices

    def list_output_devices(self) -> List[Dict]:
        """List all available output devices."""
        devices = []
        for i in range(self.pa.get_device_count()):
            info = self.pa.get_device_info_by_index(i)
            if info['maxOutputChannels'] > 0:
                devices.append({
                    'index': i,
                    'name': info['name'],
                    'channels': info['maxOutputChannels'],
                    'sample_rate': int(info['defaultSampleRate'])
                })
        return devices

    def get_default_input_device(self) -> Optional[Dict]:
        """Get default input device."""
        try:
            info = self.pa.get_default_input_device_info()
            return {
                'index': info['index'],
                'name': info['name'],
                'channels': info['maxInputChannels'],
                'sample_rate': int(info['defaultSampleRate'])
            }
        except Exception:
            devices = self.list_input_devices()
            return devices[0] if devices else None

    def get_default_output_device(self) -> Optional[Dict]:
        """Get default output device."""
        try:
            info = self.pa.get_default_output_device_info()
            return {
                'index': info['index'],
                'name': info['name'],
                'channels': info['maxOutputChannels'],
                'sample_rate': int(info['defaultSampleRate'])
            }
        except Exception:
            devices = self.list_output_devices()
            return devices[0] if devices else None

    def close(self):
        """Clean up PyAudio instance."""
        self.pa.terminate()
