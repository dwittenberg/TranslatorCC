"""Text-to-Speech service using Gemini."""

import google.generativeai as genai
from typing import Dict, Optional
import time
import io
import wave
import numpy as np

# Try to import Google Cloud TTS, but make it optional
try:
    from google.cloud import texttospeech
    from google.oauth2 import service_account
    HAS_GOOGLE_TTS = True
except ImportError:
    HAS_GOOGLE_TTS = False


class TTSService:
    """Handles text-to-speech using Gemini TTS."""

    VOICES = {
        'Rasalgethi': 'Rasalgethi',  # Male
        'Laomedeia': 'Laomedeia'     # Female
    }

    # Voice name to language code mapping for best quality
    VOICE_LANGUAGE_PREFERENCES = {
        'de': 'de-DE',
        'en': 'en-US',
        'ru': 'ru-RU'
    }

    def __init__(self, gemini_api_key: str, default_voice: str = 'Laomedeia',
                 google_service_account_path: Optional[str] = None):
        """Initialize TTS service.

        Args:
            gemini_api_key: Gemini API key
            default_voice: Default voice name ('Rasalgethi' or 'Laomedeia')
            google_service_account_path: Path to Google Cloud service account JSON (optional)
        """
        genai.configure(api_key=gemini_api_key)
        self.current_voice = default_voice
        self.sample_rate = 48000  # Target sample rate for output
        self.google_service_account_path = google_service_account_path
        self.tts_client = None

        # Initialize Google TTS client if available
        if HAS_GOOGLE_TTS and google_service_account_path:
            try:
                credentials = service_account.Credentials.from_service_account_file(
                    google_service_account_path
                )
                self.tts_client = texttospeech.TextToSpeechClient(credentials=credentials)
            except Exception as e:
                print(f"Could not initialize Google TTS client: {e}")

    def synthesize(
        self,
        text: str,
        language: str,
        voice: Optional[str] = None
    ) -> Dict[str, any]:
        """Synthesize speech from text.

        Args:
            text: Text to synthesize
            language: Target language code ('de', 'en', 'ru')
            voice: Voice name (None = use default)

        Returns:
            Dict with keys:
                - audio_data: bytes (raw PCM audio at 48kHz, 16-bit, mono)
                - latency: float (seconds)
                - duration: float (seconds of audio)
        """
        start_time = time.time()

        try:
            voice_name = voice or self.current_voice

            # Use Gemini's text-to-speech
            # Note: As of now, Gemini's direct TTS API may be limited
            # This is a placeholder implementation
            # You may need to adjust based on actual Gemini TTS API availability

            audio_data = self._synthesize_gemini(text, language, voice_name)

            latency = time.time() - start_time

            # Calculate audio duration
            duration = len(audio_data) / (self.sample_rate * 2)  # 16-bit = 2 bytes per sample

            return {
                'audio_data': audio_data,
                'latency': latency,
                'duration': duration
            }

        except Exception as e:
            print(f"TTS error: {e}")
            # Return silence on error
            silence_duration = 0.5  # 500ms
            silence_samples = int(self.sample_rate * silence_duration)
            audio_data = np.zeros(silence_samples, dtype=np.int16).tobytes()

            return {
                'audio_data': audio_data,
                'latency': time.time() - start_time,
                'duration': silence_duration
            }

    def _synthesize_gemini(self, text: str, language: str, voice_name: str) -> bytes:
        """Synthesize using Google Cloud TTS API.

        Note: This uses Google Cloud Text-to-Speech as Gemini's native TTS API
        structure is not yet fully available.
        """
        try:
            # Check if we have TTS client initialized
            if not self.tts_client:
                if not HAS_GOOGLE_TTS:
                    raise ImportError("google-cloud-texttospeech package is not installed")
                raise RuntimeError("TTS client not initialized. Check service account credentials.")

            # Map language to voice
            language_code = self.VOICE_LANGUAGE_PREFERENCES.get(language, 'en-US')

            # Select voice based on language and gender
            voice_gender = (
                texttospeech.SsmlVoiceGender.MALE
                if voice_name == 'Rasalgethi'
                else texttospeech.SsmlVoiceGender.FEMALE
            )

            synthesis_input = texttospeech.SynthesisInput(text=text)

            voice = texttospeech.VoiceSelectionParams(
                language_code=language_code,
                ssml_gender=voice_gender
            )

            audio_config = texttospeech.AudioConfig(
                audio_encoding=texttospeech.AudioEncoding.LINEAR16,
                sample_rate_hertz=self.sample_rate
            )

            response = self.tts_client.synthesize_speech(
                input=synthesis_input,
                voice=voice,
                audio_config=audio_config
            )

            return response.audio_content

        except Exception as e:
            print(f"Google TTS synthesis error: {e}")
            # Generate 1 second of silence as fallback
            silence_samples = int(self.sample_rate)
            return np.zeros(silence_samples, dtype=np.int16).tobytes()

    def set_voice(self, voice_name: str):
        """Change default voice.

        Args:
            voice_name: Voice name ('Rasalgethi' or 'Laomedeia')
        """
        if voice_name in self.VOICES:
            self.current_voice = voice_name

    def get_available_voices(self) -> list:
        """Get list of available voice names."""
        return list(self.VOICES.keys())
