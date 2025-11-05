"""Main pipeline orchestrator that connects all components."""

from typing import Optional, Callable
import time
import threading

from ..audio.input import AudioInputStream
from ..audio.output import AudioOutputStream
from ..services.stt import StreamingSTTService
from ..services.translation import TranslationService
from ..services.tts import TTSService
from .metrics import MetricsCollector


class TranslationPipeline:
    """Orchestrates the complete translation pipeline."""

    def __init__(
        self,
        google_service_account: str,
        gemini_api_key: str,
        style_prompt: str,
        audio_config: dict
    ):
        """Initialize pipeline.

        Args:
            google_service_account: Path to Google Cloud service account JSON
            gemini_api_key: Gemini API key
            style_prompt: Style prompt for translation
            audio_config: Audio configuration dict
        """
        # Audio I/O
        vad_config = audio_config.get('vad', {})
        self.audio_input = AudioInputStream(
            sample_rate=audio_config['sample_rate'],
            channels=audio_config['channels'],
            sample_width=audio_config['sample_width'],
            chunk_duration_ms=audio_config['chunk_duration_ms'],
            device_index=audio_config.get('input_device_index'),
            # Voice Activity Detection parameters
            enable_vad=vad_config.get('enabled', True),
            speech_threshold=vad_config.get('speech_threshold', 0.02),
            pause_duration=vad_config.get('pause_duration', 2.0),
            silence_injection_duration=vad_config.get('silence_injection_duration', 1.0)
        )

        self.audio_output = AudioOutputStream(
            sample_rate=audio_config['sample_rate'],
            channels=audio_config['channels'],
            sample_width=audio_config['sample_width'],
            device_index=audio_config.get('output_device_index')
        )

        # Services (initialized later with language pair)
        self.stt_service: Optional[StreamingSTTService] = None
        self.translation_service = TranslationService(
            gemini_api_key=gemini_api_key,
            google_service_account_path=google_service_account,
            style_prompt=style_prompt
        )
        self.tts_service = TTSService(
            gemini_api_key=gemini_api_key,
            google_service_account_path=google_service_account
        )

        # Metrics
        self.metrics = MetricsCollector()

        # Configuration
        self.google_service_account = google_service_account
        self.source_language: Optional[str] = None
        self.target_language: Optional[str] = None
        self._segment_counter = 0

        # Callbacks for UI updates
        self.on_interim_result: Optional[Callable] = None
        self.on_final_result: Optional[Callable] = None
        self.on_translation: Optional[Callable] = None
        self.on_playback_start: Optional[Callable] = None

        # Status callbacks for LED indicators
        self.on_audio_level: Optional[Callable[[float], None]] = None
        self.on_stt_status: Optional[Callable[[str], None]] = None
        self.on_translation_status: Optional[Callable[[str], None]] = None
        self.on_tts_status: Optional[Callable[[str], None]] = None

        # State
        self.is_running = False

    def start(self, source_lang: str, target_lang: str):
        """Start the translation pipeline.

        Args:
            source_lang: Source language code ('de', 'en', 'ru')
            target_lang: Target language code ('de', 'en', 'ru')
        """
        if self.is_running:
            return

        self.source_language = source_lang
        self.target_language = target_lang
        self.is_running = True
        self._segment_counter = 0

        # Initialize STT service
        self.stt_service = StreamingSTTService(
            service_account_path=self.google_service_account,
            source_language=source_lang
        )

        # Start audio output
        self.audio_output.start()

        # Set audio level callback
        if self.on_audio_level:
            self.audio_input.set_level_callback(self.on_audio_level)

        # Start STT service
        self.stt_service.start(callback=self._on_stt_result)
        if self.on_stt_status:
            self.on_stt_status("idle")

        # Start audio input (which feeds STT)
        self.audio_input.start(callback=self._on_audio_input)

    def stop(self):
        """Stop the translation pipeline."""
        if not self.is_running:
            return

        self.is_running = False

        # Stop audio input
        self.audio_input.stop()

        # Stop STT
        if self.stt_service:
            self.stt_service.stop()

        # Stop audio output
        self.audio_output.stop()

        # Turn off status LEDs
        if self.on_stt_status:
            self.on_stt_status("off")
        if self.on_translation_status:
            self.on_translation_status("off")
        if self.on_tts_status:
            self.on_tts_status("off")

    def _on_audio_input(self, audio_data: bytes, timestamp: float):
        """Callback when audio is captured."""
        if self.stt_service and self.is_running:
            self.stt_service.add_audio(audio_data, timestamp)

    def _on_stt_result(self, result: dict):
        """Callback when STT produces a result."""
        if not self.is_running:
            return

        # Blink STT LED to show activity
        if self.on_stt_status:
            self.on_stt_status("active")

        text = result['text']
        is_final = result['is_final']

        # Send interim results to UI
        if not is_final and self.on_interim_result:
            self.on_interim_result(text)
            return

        # Handle final result
        if is_final and text.strip():
            self._segment_counter += 1

            # Start new segment tracking
            self.metrics.start_segment(
                segment_id=self._segment_counter,
                audio_start_time=result['segment_start']
            )

            # Record STT completion
            self.metrics.record_stt_final(
                text=text,
                confidence=result['confidence'],
                segment_end_time=result['segment_end']
            )

            # Notify UI
            if self.on_final_result:
                self.on_final_result(text)

            # Start translation in background thread
            threading.Thread(
                target=self._process_translation,
                args=(text,),
                daemon=True
            ).start()

    def _process_translation(self, text: str):
        """Process translation and TTS."""
        try:
            # Translate
            self.metrics.record_translation_start()

            # Blink translation LED
            if self.on_translation_status:
                self.on_translation_status("active")

            translation_result = self.translation_service.translate(
                text=text,
                source_lang=self.source_language,
                target_lang=self.target_language
            )

            translated_text = translation_result['translated_text']

            # Record translation
            self.metrics.record_translation(
                translated_text=translated_text,
                engine=translation_result['engine'],
                source_lang=self.source_language,
                target_lang=self.target_language
            )

            # Notify UI
            if self.on_translation:
                self.on_translation(translated_text)

            # Synthesize speech
            self.metrics.record_tts_start()

            # Blink TTS LED
            if self.on_tts_status:
                self.on_tts_status("active")

            tts_result = self.tts_service.synthesize(
                text=translated_text,
                language=self.target_language
            )

            self.metrics.record_tts_end()

            # Play audio
            audio_data = tts_result['audio_data']

            def on_playback_start(timestamp):
                self.metrics.record_playback_start()
                self.metrics.finish_segment()

                if self.on_playback_start:
                    self.on_playback_start(timestamp)

            self.audio_output.play(audio_data, callback=on_playback_start)

        except Exception as e:
            print(f"Translation processing error: {e}")
            # Still finish segment on error
            if self.metrics.get_current_segment():
                self.metrics.finish_segment()

    def change_language_pair(self, source_lang: str, target_lang: str):
        """Change language pair on the fly."""
        was_running = self.is_running

        if was_running:
            self.stop()

        self.source_language = source_lang
        self.target_language = target_lang

        if was_running:
            self.start(source_lang, target_lang)

    def set_translation_engine(self, use_gemini: bool):
        """Switch translation engine."""
        self.translation_service.set_engine(use_gemini)

    def set_tts_voice(self, voice_name: str):
        """Change TTS voice."""
        self.tts_service.set_voice(voice_name)

    def change_input_device(self, device_index: int):
        """Change audio input device."""
        self.audio_input.change_device(device_index)

    def change_output_device(self, device_index: int):
        """Change audio output device."""
        self.audio_output.change_device(device_index)

    def get_metrics(self):
        """Get current metrics collector."""
        return self.metrics

    def cleanup(self):
        """Clean up all resources."""
        self.stop()
        self.audio_input.close()
        self.audio_output.close()
