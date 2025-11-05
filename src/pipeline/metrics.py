"""Metrics collection and statistics tracking."""

import time
from typing import Dict, List, Optional
import statistics


class MetricsCollector:
    """Collects and calculates latency metrics."""

    def __init__(self):
        self.segments: List[Dict] = []
        self._current_segment: Optional[Dict] = None

    def start_segment(self, segment_id: int, audio_start_time: float):
        """Start tracking a new segment.

        Args:
            segment_id: Unique segment identifier
            audio_start_time: Timestamp when audio input started
        """
        self._current_segment = {
            'segment_id': segment_id,
            't_audio_input_start': audio_start_time,
            't_stt_final': None,
            't_translate_start': None,
            't_translate_end': None,
            't_tts_start': None,
            't_tts_end': None,
            't_audio_play_start': None,
            'stt_segment_end_time': None,
            'original_text': '',
            'translated_text': '',
            'source_lang': '',
            'target_lang': '',
            'translation_engine': '',
            'confidence': 0.0
        }

    def record_stt_final(
        self,
        text: str,
        confidence: float,
        segment_end_time: Optional[float] = None
    ):
        """Record STT final result.

        Args:
            text: Transcribed text
            confidence: Recognition confidence
            segment_end_time: End time of segment from word timing
        """
        if self._current_segment:
            self._current_segment['t_stt_final'] = time.time()
            self._current_segment['original_text'] = text
            self._current_segment['confidence'] = confidence
            if segment_end_time:
                self._current_segment['stt_segment_end_time'] = segment_end_time

    def record_translation(
        self,
        translated_text: str,
        engine: str,
        source_lang: str,
        target_lang: str
    ):
        """Record translation result.

        Args:
            translated_text: Translated text
            engine: Translation engine used
            source_lang: Source language code
            target_lang: Target language code
        """
        if self._current_segment:
            self._current_segment['t_translate_end'] = time.time()
            self._current_segment['translated_text'] = translated_text
            self._current_segment['translation_engine'] = engine
            self._current_segment['source_lang'] = source_lang
            self._current_segment['target_lang'] = target_lang

    def record_translation_start(self):
        """Record when translation started."""
        if self._current_segment:
            self._current_segment['t_translate_start'] = time.time()

    def record_tts_start(self):
        """Record when TTS started."""
        if self._current_segment:
            self._current_segment['t_tts_start'] = time.time()

    def record_tts_end(self):
        """Record when TTS finished."""
        if self._current_segment:
            self._current_segment['t_tts_end'] = time.time()

    def record_playback_start(self):
        """Record when audio playback started."""
        if self._current_segment:
            self._current_segment['t_audio_play_start'] = time.time()

    def finish_segment(self):
        """Finish current segment and calculate metrics."""
        if not self._current_segment:
            return

        seg = self._current_segment

        # Calculate latencies
        if seg['t_stt_final'] and seg['t_audio_input_start']:
            seg['latency_stt'] = seg['t_stt_final'] - seg['t_audio_input_start']

        if seg['t_translate_end'] and seg['t_translate_start']:
            seg['latency_translate'] = seg['t_translate_end'] - seg['t_translate_start']

        if seg['t_tts_end'] and seg['t_tts_start']:
            seg['latency_tts'] = seg['t_tts_end'] - seg['t_tts_start']

        if seg['t_audio_play_start'] and seg['t_audio_input_start']:
            seg['latency_total'] = seg['t_audio_play_start'] - seg['t_audio_input_start']

        # Calculate drift
        if seg['t_audio_play_start'] and seg['stt_segment_end_time']:
            seg['drift'] = seg['t_audio_play_start'] - seg['stt_segment_end_time']

        # Store segment
        self.segments.append(seg)
        self._current_segment = None

    def get_current_segment(self) -> Optional[Dict]:
        """Get current segment being tracked."""
        return self._current_segment

    def get_statistics(self) -> Dict:
        """Calculate statistics across all segments.

        Returns:
            Dict with mean, median, p95, max for each metric
        """
        if not self.segments:
            return {}

        stats = {}

        # Metrics to calculate
        metrics = [
            'latency_stt',
            'latency_translate',
            'latency_tts',
            'latency_total',
            'drift'
        ]

        for metric in metrics:
            values = [
                seg[metric] for seg in self.segments
                if metric in seg and seg[metric] is not None
            ]

            if values:
                sorted_values = sorted(values)
                p95_index = int(len(sorted_values) * 0.95)

                stats[metric] = {
                    'mean': statistics.mean(values),
                    'median': statistics.median(values),
                    'p95': sorted_values[p95_index] if sorted_values else 0,
                    'max': max(values),
                    'min': min(values),
                    'count': len(values)
                }

        return stats

    def get_segments(self) -> List[Dict]:
        """Get all recorded segments."""
        return self.segments

    def get_latest_segment(self) -> Optional[Dict]:
        """Get most recent completed segment."""
        return self.segments[-1] if self.segments else None

    def clear(self):
        """Clear all collected metrics."""
        self.segments = []
        self._current_segment = None
