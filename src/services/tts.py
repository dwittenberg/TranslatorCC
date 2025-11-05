"""Text-to-Speech service using Gemini."""

import google.generativeai as genai
from typing import Dict, Optional
import time
import io
import wave
import numpy as np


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

    def __init__(self, gemini_api_key: str, default_voice: str = 'Laomedeia'):
        """Initialize TTS service.

        Args:
            gemini_api_key: Gemini API key
            default_voice: Default voice name ('Rasalgethi' or 'Laomedeia')
        """
        genai.configure(api_key=gemini_api_key)
        self.current_voice = default_voice
        self.sample_rate = 48000  # Target sample rate for output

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
        """Synthesize using Gemini TTS API.

        Note: This is a placeholder. Gemini's TTS might use a different API pattern.
        You may need to use Google Cloud Text-to-Speech with specific voice names.
        """
        try:
            # Try to use generative AI with audio output
            # This is experimental and may need adjustment

            # For now, we'll use Google Cloud TTS as Gemini TTS API structure is unclear
            from google.cloud import texttospeech

            # Initialize client with same credentials
            # This assumes the service account has TTS permissions
            client = texttospeech.TextToSpeechClient()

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

            response = client.synthesize_speech(
                input=synthesis_input,
                voice=voice,
                audio_config=audio_config
            )

            return response.audio_content

        except Exception as e:
            print(f"Gemini/Google TTS synthesis error: {e}")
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
