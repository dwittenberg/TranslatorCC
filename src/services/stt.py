"""Google Cloud Speech-to-Text streaming service."""

from google.cloud import speech
from google.oauth2 import service_account
import queue
import threading
from typing import Callable, Optional, Dict
import time
import io


class StreamingSTTService:
    """Handles streaming speech-to-text using Google Cloud."""

    # Language code mappings
    LANGUAGE_CODES = {
        'de': 'de-DE',
        'en': 'en-US',
        'ru': 'ru-RU'
    }

    def __init__(self, service_account_path: str, source_language: str = 'de'):
        """Initialize STT service.

        Args:
            service_account_path: Path to Google Cloud service account JSON
            source_language: Source language code ('de', 'en', 'ru')
        """
        credentials = service_account.Credentials.from_service_account_file(
            service_account_path
        )
        self.client = speech.SpeechClient(credentials=credentials)

        self.source_language = source_language
        self.language_code = self.LANGUAGE_CODES.get(source_language, 'de-DE')

        self.audio_queue = queue.Queue()
        self.is_running = False
        self._thread: Optional[threading.Thread] = None
        self.callback: Optional[Callable[[Dict], None]] = None

        # For tracking segments
        self._current_segment_start: Optional[float] = None
        self._last_final_time: Optional[float] = None

    def start(self, callback: Callable[[Dict], None]):
        """Start streaming recognition.

        Args:
            callback: Function called with recognition results
                     Dict contains: {
                         'text': str,
                         'is_final': bool,
                         'confidence': float,
                         'timestamp': float (when received),
                         'segment_start': float (audio start time),
                         'segment_end': float (end time from word timing)
                     }
        """
        if self.is_running:
            return

        self.callback = callback
        self.is_running = True
        self._last_final_time = time.time()

        self._thread = threading.Thread(target=self._streaming_recognize, daemon=True)
        self._thread.start()

    def _streaming_recognize(self):
        """Main streaming recognition loop."""
        # Configure streaming request
        config = speech.RecognitionConfig(
            encoding=speech.RecognitionConfig.AudioEncoding.LINEAR16,
            sample_rate_hertz=48000,
            language_code=self.language_code,
            enable_automatic_punctuation=True,
            enable_word_time_offsets=True,
            model='latest_long'
        )

        streaming_config = speech.StreamingRecognitionConfig(
            config=config,
            interim_results=True,
            single_utterance=False
        )

        # Generator for audio requests
        # In newer API versions, only audio data is sent via requests
        # Config is passed separately
        def request_generator():
            while self.is_running:
                try:
                    chunk, timestamp = self.audio_queue.get(timeout=0.1)

                    # Track segment start time
                    if self._current_segment_start is None:
                        self._current_segment_start = timestamp

                    yield speech.StreamingRecognizeRequest(audio_content=chunk)
                except queue.Empty:
                    continue

        try:
            # Start streaming
            # Newer versions of google-cloud-speech require config as first parameter
            responses = self.client.streaming_recognize(
                streaming_config,
                request_generator(),
                timeout=1200  # 20 minutes
            )

            # Process responses
            for response in responses:
                if not self.is_running:
                    break

                for result in response.results:
                    if not result.alternatives:
                        continue

                    alternative = result.alternatives[0]
                    timestamp = time.time()

                    # Calculate segment end from word timing
                    segment_end = None
                    if result.is_final and alternative.words:
                        last_word = alternative.words[-1]
                        # Convert to absolute timestamp
                        offset_seconds = (
                            last_word.end_time.seconds +
                            last_word.end_time.microseconds / 1e6
                        )
                        if self._current_segment_start:
                            segment_end = self._current_segment_start + offset_seconds

                    result_dict = {
                        'text': alternative.transcript,
                        'is_final': result.is_final,
                        'confidence': alternative.confidence if result.is_final else 0.0,
                        'timestamp': timestamp,
                        'segment_start': self._current_segment_start,
                        'segment_end': segment_end
                    }

                    if self.callback:
                        self.callback(result_dict)

                    # Reset segment start after final result
                    if result.is_final:
                        self._current_segment_start = None
                        self._last_final_time = timestamp

        except Exception as e:
            print(f"STT streaming error: {e}")
            # Try to restart if still running
            if self.is_running:
                time.sleep(1)
                self._streaming_recognize()

    def add_audio(self, audio_data: bytes, timestamp: float):
        """Add audio data to recognition queue.

        Args:
            audio_data: Raw audio bytes (48kHz, 16-bit, mono)
            timestamp: Timestamp when audio was captured
        """
        if self.is_running:
            self.audio_queue.put((audio_data, timestamp))

    def stop(self):
        """Stop streaming recognition."""
        self.is_running = False
        if self._thread:
            self._thread.join(timeout=2)
            self._thread = None

    def change_language(self, source_language: str):
        """Change source language.

        Args:
            source_language: New language code ('de', 'en', 'ru')
        """
        was_running = self.is_running
        callback = self.callback

        if was_running:
            self.stop()

        self.source_language = source_language
        self.language_code = self.LANGUAGE_CODES.get(source_language, 'de-DE')

        if was_running and callback:
            self.start(callback)
