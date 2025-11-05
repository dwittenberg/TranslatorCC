"""Data export to various formats."""

import json
import csv
from pathlib import Path
from typing import List, Dict
from datetime import datetime


class DataExporter:
    """Exports metrics and transcripts to files."""

    def __init__(self, output_base_path: str = "./output"):
        """Initialize exporter.

        Args:
            output_base_path: Base directory for output files
        """
        self.base_path = Path(output_base_path)
        self.session_path: Path = None
        self.session_id: str = None

    def start_session(self):
        """Create new session directory with timestamp."""
        self.session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.session_path = self.base_path / f"session_{self.session_id}"
        self.session_path.mkdir(parents=True, exist_ok=True)

    def export_segments_jsonl(self, segments: List[Dict]) -> str:
        """Export segments to JSONL file.

        Args:
            segments: List of segment dictionaries

        Returns:
            Path to created file
        """
        if not self.session_path:
            self.start_session()

        filepath = self.session_path / "segments.jsonl"

        with open(filepath, 'w', encoding='utf-8') as f:
            for segment in segments:
                json.dump(segment, f, ensure_ascii=False)
                f.write('\n')

        return str(filepath)

    def export_latency_csv(self, segments: List[Dict], statistics: Dict) -> str:
        """Export latency data to CSV.

        Args:
            segments: List of segment dictionaries
            statistics: Statistics dictionary

        Returns:
            Path to created file
        """
        if not self.session_path:
            self.start_session()

        filepath = self.session_path / "latency.csv"

        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)

            # Header
            writer.writerow([
                'segment_id',
                'latency_stt',
                'latency_translate',
                'latency_tts',
                'latency_total',
                'drift',
                'confidence',
                'translation_engine'
            ])

            # Data rows
            for seg in segments:
                writer.writerow([
                    seg.get('segment_id', ''),
                    seg.get('latency_stt', ''),
                    seg.get('latency_translate', ''),
                    seg.get('latency_tts', ''),
                    seg.get('latency_total', ''),
                    seg.get('drift', ''),
                    seg.get('confidence', ''),
                    seg.get('translation_engine', '')
                ])

            # Add statistics summary
            writer.writerow([])
            writer.writerow(['Statistics Summary'])
            writer.writerow([])

            for metric, stats in statistics.items():
                writer.writerow([f'{metric}:'])
                for stat_name, value in stats.items():
                    writer.writerow(['', stat_name, f'{value:.4f}'])
                writer.writerow([])

        return str(filepath)

    def export_original_srt(self, segments: List[Dict]) -> str:
        """Export original text as SRT subtitle file.

        Args:
            segments: List of segment dictionaries

        Returns:
            Path to created file
        """
        if not self.session_path:
            self.start_session()

        filepath = self.session_path / "original.srt"

        with open(filepath, 'w', encoding='utf-8') as f:
            for i, seg in enumerate(segments, start=1):
                # Get timing
                start_time = seg.get('t_audio_input_start', 0)
                end_time = seg.get('stt_segment_end_time') or seg.get('t_stt_final', start_time)

                # Convert to relative time (from first segment)
                if i == 1:
                    self._srt_time_offset = start_time

                rel_start = start_time - self._srt_time_offset
                rel_end = end_time - self._srt_time_offset

                # Write SRT entry
                f.write(f"{i}\n")
                f.write(f"{self._format_srt_time(rel_start)} --> {self._format_srt_time(rel_end)}\n")
                f.write(f"{seg.get('original_text', '')}\n")
                f.write("\n")

        return str(filepath)

    def export_translated_srt(self, segments: List[Dict]) -> str:
        """Export translated text as SRT subtitle file.

        Args:
            segments: List of segment dictionaries

        Returns:
            Path to created file
        """
        if not self.session_path:
            self.start_session()

        filepath = self.session_path / "translated.srt"

        with open(filepath, 'w', encoding='utf-8') as f:
            for i, seg in enumerate(segments, start=1):
                # Get timing (use playback timing for translation)
                start_time = seg.get('t_audio_play_start') or seg.get('t_tts_start', 0)
                # Estimate end time based on TTS duration or next segment start
                if i < len(segments):
                    end_time = segments[i].get('t_audio_play_start', start_time + 5)
                else:
                    end_time = start_time + 5  # Default 5 seconds for last segment

                # Convert to relative time
                if i == 1:
                    self._srt_time_offset_trans = start_time

                rel_start = start_time - self._srt_time_offset_trans
                rel_end = end_time - self._srt_time_offset_trans

                # Write SRT entry
                f.write(f"{i}\n")
                f.write(f"{self._format_srt_time(rel_start)} --> {self._format_srt_time(rel_end)}\n")
                f.write(f"{seg.get('translated_text', '')}\n")
                f.write("\n")

        return str(filepath)

    def _format_srt_time(self, seconds: float) -> str:
        """Format time in SRT format (HH:MM:SS,mmm).

        Args:
            seconds: Time in seconds

        Returns:
            Formatted time string
        """
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        secs = int(seconds % 60)
        millis = int((seconds % 1) * 1000)

        return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"

    def export_all(self, segments: List[Dict], statistics: Dict) -> Dict[str, str]:
        """Export all formats at once.

        Args:
            segments: List of segment dictionaries
            statistics: Statistics dictionary

        Returns:
            Dictionary mapping format name to file path
        """
        return {
            'jsonl': self.export_segments_jsonl(segments),
            'csv': self.export_latency_csv(segments, statistics),
            'original_srt': self.export_original_srt(segments),
            'translated_srt': self.export_translated_srt(segments)
        }

    def get_session_path(self) -> str:
        """Get current session output directory path."""
        if not self.session_path:
            self.start_session()
        return str(self.session_path)
