"""Audio output playback with queue management."""

import pyaudio
import queue
import threading
from typing import Optional
import time


class AudioOutputStream:
    """Plays audio to output device with queue management."""

    def __init__(
        self,
        device_index: Optional[int] = None,
        sample_rate: int = 48000,
        channels: int = 1,
        sample_width: int = 2
    ):
        self.device_index = device_index
        self.sample_rate = sample_rate
        self.channels = channels
        self.sample_width = sample_width

        self.pa = pyaudio.PyAudio()
        self.stream: Optional[pyaudio.Stream] = None
        self.is_playing = False
        self.audio_queue = queue.Queue()
        self._thread: Optional[threading.Thread] = None
        self._current_playback_start: Optional[float] = None

    def start(self):
        """Start audio output stream."""
        if self.is_playing:
            return

        self.is_playing = True

        # Open audio stream
        self.stream = self.pa.open(
            format=self.pa.get_format_from_width(self.sample_width),
            channels=self.channels,
            rate=self.sample_rate,
            output=True,
            output_device_index=self.device_index
        )

        # Start playback thread
        self._thread = threading.Thread(target=self._playback_loop, daemon=True)
        self._thread.start()

    def _playback_loop(self):
        """Main playback loop."""
        while self.is_playing:
            try:
                audio_data, callback = self.audio_queue.get(timeout=0.1)

                if audio_data and self.stream:
                    # Record playback start time
                    self._current_playback_start = time.time()

                    # Play audio
                    self.stream.write(audio_data)

                    # Call callback if provided
                    if callback:
                        callback(self._current_playback_start)

            except queue.Empty:
                continue
            except Exception as e:
                print(f"Playback error: {e}")

    def play(self, audio_data: bytes, callback=None):
        """Queue audio data for playback.

        Args:
            audio_data: Raw audio bytes
            callback: Optional callback(timestamp) called when playback starts
        """
        if not self.is_playing:
            self.start()

        self.audio_queue.put((audio_data, callback))

    def stop(self):
        """Stop audio output."""
        if not self.is_playing:
            return

        self.is_playing = False

        if self._thread:
            self._thread.join(timeout=2)
            self._thread = None

        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
            self.stream = None

    def change_device(self, device_index: int):
        """Change output device on the fly."""
        was_playing = self.is_playing

        if was_playing:
            self.stop()

        self.device_index = device_index

        if was_playing:
            self.start()

    def clear_queue(self):
        """Clear pending audio from queue."""
        while not self.audio_queue.empty():
            try:
                self.audio_queue.get_nowait()
            except queue.Empty:
                break

    def get_queue_size(self) -> int:
        """Get number of audio chunks waiting to be played."""
        return self.audio_queue.qsize()

    def close(self):
        """Clean up resources."""
        self.stop()
        self.pa.terminate()
