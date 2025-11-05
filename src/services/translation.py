"""Translation services using Gemini and Google Cloud Translation."""

import google.generativeai as genai
from google.cloud import translate_v2 as translate
from google.oauth2 import service_account
from typing import Optional, Dict
import time


class TranslationService:
    """Handles translation using Gemini API or Google Cloud Translation."""

    # Language name mappings
    LANGUAGE_NAMES = {
        'de': 'Deutsch',
        'en': 'English',
        'ru': 'Русский'
    }

    def __init__(
        self,
        gemini_api_key: str,
        google_service_account_path: str,
        style_prompt: str = "Übersetze natürlich und in einfacher Sprache."
    ):
        """Initialize translation service.

        Args:
            gemini_api_key: Gemini API key
            google_service_account_path: Path to Google Cloud service account JSON
            style_prompt: Style instructions for translation
        """
        # Setup Gemini
        genai.configure(api_key=gemini_api_key)
        self.gemini_model = genai.GenerativeModel('gemini-2.0-flash-exp')

        # Setup Google Cloud Translation
        credentials = service_account.Credentials.from_service_account_file(
            google_service_account_path
        )
        self.google_translate = translate.Client(credentials=credentials)

        self.style_prompt = style_prompt
        self.use_gemini = True  # Default to Gemini

    def translate(
        self,
        text: str,
        source_lang: str,
        target_lang: str
    ) -> Dict[str, any]:
        """Translate text from source to target language.

        Args:
            text: Text to translate
            source_lang: Source language code ('de', 'en', 'ru')
            target_lang: Target language code ('de', 'en', 'ru')

        Returns:
            Dict with keys:
                - translated_text: str
                - latency: float (seconds)
                - engine: str ('gemini' or 'google')
        """
        start_time = time.time()

        try:
            if self.use_gemini:
                translated = self._translate_gemini(text, source_lang, target_lang)
                engine = 'gemini'
            else:
                translated = self._translate_google(text, source_lang, target_lang)
                engine = 'google'

            latency = time.time() - start_time

            return {
                'translated_text': translated,
                'latency': latency,
                'engine': engine
            }

        except Exception as e:
            print(f"Translation error: {e}")
            # Fallback to Google if Gemini fails
            if self.use_gemini:
                try:
                    translated = self._translate_google(text, source_lang, target_lang)
                    latency = time.time() - start_time
                    return {
                        'translated_text': translated,
                        'latency': latency,
                        'engine': 'google_fallback'
                    }
                except Exception as e2:
                    print(f"Fallback translation also failed: {e2}")

            return {
                'translated_text': text,
                'latency': time.time() - start_time,
                'engine': 'failed'
            }

    def _translate_gemini(
        self,
        text: str,
        source_lang: str,
        target_lang: str
    ) -> str:
        """Translate using Gemini API."""
        source_name = self.LANGUAGE_NAMES.get(source_lang, source_lang)
        target_name = self.LANGUAGE_NAMES.get(target_lang, target_lang)

        prompt = f"""Du bist ein professioneller Übersetzer für Gottesdienste und religiöse Veranstaltungen.

{self.style_prompt}

Übersetze den folgenden Text von {source_name} nach {target_name}.
Gib NUR die Übersetzung aus, ohne zusätzliche Kommentare oder Erklärungen.

Text: {text}

Übersetzung:"""

        response = self.gemini_model.generate_content(
            prompt,
            generation_config=genai.GenerationConfig(
                temperature=0.3,  # Lower temperature for more consistent translation
                max_output_tokens=1000,
            )
        )

        return response.text.strip()

    def _translate_google(
        self,
        text: str,
        source_lang: str,
        target_lang: str
    ) -> str:
        """Translate using Google Cloud Translation API."""
        result = self.google_translate.translate(
            text,
            source_language=source_lang,
            target_language=target_lang
        )

        return result['translatedText']

    def set_engine(self, use_gemini: bool):
        """Switch between Gemini and Google translation.

        Args:
            use_gemini: True for Gemini, False for Google Cloud Translation
        """
        self.use_gemini = use_gemini

    def set_style_prompt(self, style_prompt: str):
        """Update style prompt for Gemini translation.

        Args:
            style_prompt: New style instructions
        """
        self.style_prompt = style_prompt
