"""Audio input capture with streaming support and voice activity detection."""

import pyaudio
import numpy as np
import queue
import threading
from typing import Callable, Optional
import time


class AudioInputStream:
    """Captures audio from input device and streams to callback."""

    def __init__(
        self,
        device_index: Optional[int] = None,
        sample_rate: int = 48000,
        channels: int = 1,
        sample_width: int = 2,
        chunk_duration_ms: int = 100,
        # Voice Activity Detection parameters
        enable_vad: bool = True,
        speech_threshold: float = 0.02,
        pause_duration: float = 2.0,
        silence_injection_duration: float = 1.0
    ):
        self.device_index = device_index
        self.sample_rate = sample_rate
        self.channels = channels
        self.sample_width = sample_width
        self.chunk_duration_ms = chunk_duration_ms
        self.chunk_size = int(sample_rate * chunk_duration_ms / 1000)

        # Voice Activity Detection parameters
        self.enable_vad = enable_vad
        self.speech_threshold = speech_threshold
        self.pause_duration = pause_duration
        self.silence_injection_duration = silence_injection_duration

        self.pa = pyaudio.PyAudio()
        self.stream: Optional[pyaudio.Stream] = None
        self.is_recording = False
        self.audio_queue = queue.Queue()
        self.callback: Optional[Callable[[bytes, float], None]] = None
        self._thread: Optional[threading.Thread] = None
        self._current_level = 0.0
        self._level_callback: Optional[Callable[[float], None]] = None

        # VAD state
        self._last_speech_time: Optional[float] = None
        self._in_pause = False
        self._silence_chunk = np.zeros(self.chunk_size, dtype=np.int16).tobytes()

    def start(self, callback: Callable[[bytes, float], None]):
        """Start audio capture.

        Args:
            callback: Function called with (audio_data, timestamp) for each chunk
        """
        if self.is_recording:
            return

        self.callback = callback
        self.is_recording = True

        # Open audio stream
        self.stream = self.pa.open(
            format=self.pa.get_format_from_width(self.sample_width),
            channels=self.channels,
            rate=self.sample_rate,
            input=True,
            input_device_index=self.device_index,
            frames_per_buffer=self.chunk_size,
            stream_callback=self._audio_callback
        )

        self.stream.start_stream()

        # Start processing thread
        self._thread = threading.Thread(target=self._process_audio, daemon=True)
        self._thread.start()

    def _audio_callback(self, in_data, frame_count, time_info, status):
        """PyAudio stream callback."""
        if status:
            print(f"Audio input status: {status}")

        timestamp = time.time()
        self.audio_queue.put((in_data, timestamp))

        return (None, pyaudio.paContinue)

    def _process_audio(self):
        """Process audio chunks from queue with voice activity detection."""
        while self.is_recording:
            try:
                audio_data, timestamp = self.audio_queue.get(timeout=0.1)

                # Calculate audio level
                audio_array = np.frombuffer(audio_data, dtype=np.int16)
                rms = np.sqrt(np.mean(audio_array.astype(np.float32) ** 2))
                # Normalize to 0.0-1.0 range (assuming 16-bit audio)
                self._current_level = min(rms / 32768.0, 1.0)

                # Notify level callback
                if self._level_callback:
                    self._level_callback(self._current_level)

                # Voice Activity Detection
                if self.enable_vad:
                    current_time = time.time()
                    is_speech = self._current_level > self.speech_threshold

                    if is_speech:
                        # Speech detected - reset pause state
                        self._last_speech_time = current_time
                        self._in_pause = False
                    else:
                        # Silence detected
                        if self._last_speech_time is not None:
                            silence_duration = current_time - self._last_speech_time

                            # Check if we've been in pause long enough
                            if silence_duration >= self.pause_duration and not self._in_pause:
                                # Pause detected! Inject silence to trigger STT segmentation
                                self._in_pause = True
                                print(f"[VAD] Pause detected ({silence_duration:.1f}s), injecting {self.silence_injection_duration}s silence")

                                # Send original audio first
                                if self.callback:
                                    self.callback(audio_data, timestamp)

                                # Then inject silence chunks to signal end of utterance
                                num_silence_chunks = int(
                                    self.silence_injection_duration * 1000 / self.chunk_duration_ms
                                )
                                for i in range(num_silence_chunks):
                                    silence_timestamp = timestamp + (i + 1) * (self.chunk_duration_ms / 1000.0)
                                    if self.callback:
                                        self.callback(self._silence_chunk, silence_timestamp)

                                continue  # Skip normal callback since we already sent it

                # Send audio to callback (if not already sent via VAD)
                if self.callback:
                    self.callback(audio_data, timestamp)

            except queue.Empty:
                continue

    def stop(self):
        """Stop audio capture."""
        if not self.is_recording:
            return

        self.is_recording = False

        if self.stream:
            self.stream.stop_stream()
            self.stream.close()
            self.stream = None

        if self._thread:
            self._thread.join(timeout=2)
            self._thread = None

    def change_device(self, device_index: int):
        """Change input device on the fly."""
        was_recording = self.is_recording
        callback = self.callback

        if was_recording:
            self.stop()

        self.device_index = device_index

        if was_recording and callback:
            self.start(callback)

    def get_current_level(self) -> float:
        """Get current audio level (0.0 to 1.0)."""
        return self._current_level

    def set_level_callback(self, callback: Optional[Callable[[float], None]]):
        """Set callback for audio level updates.

        Args:
            callback: Function called with audio level (0.0 to 1.0) for each chunk
        """
        self._level_callback = callback

    def close(self):
        """Clean up resources."""
        self.stop()
        self.pa.terminate()
