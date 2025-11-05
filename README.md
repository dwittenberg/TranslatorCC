# TranslatorCC - Simultanübersetzungs-System

Ein lokales Echtzeit-Übersetzungssystem für kontinuierliche Audio-Übersetzung mit vollständiger Latenz-Analyse.

## 🎯 Features

### Kernfunktionen
- **Echtzeit-Simultanübersetzung** von kontinuierlichem Audio
- **5 Sprachrichtungen**:
  - Deutsch ↔ Englisch
  - Deutsch ↔ Russisch
  - Russisch ↔ Englisch
- **Vollständig lokal** auf einem PC (keine externen Clients)
- **Stabile Verarbeitung** von Beiträgen bis zu 20+ Minuten

### Audio-Verarbeitung
- **48 kHz, 16-Bit, Mono** PCM Audio
- Auswählbare Audio-Ein- und Ausgänge
- 100ms Audio-Chunks für niedrige Latenz
- Live-Wechsel von Audio-Geräten während des Betriebs

### KI-Services
- **Speech-to-Text**: Google Cloud Speech-to-Text Streaming API
- **Übersetzung**:
  - Gemini API (Standard, mit Style-Control)
  - Google Cloud Translation (Fallback/Alternative)
- **Text-to-Speech**: Google Cloud TTS mit auswählbaren Stimmen
  - Laomedeia (weiblich)
  - Rasalgethi (männlich)

### Latenz-Tracking & Analyse
Für jedes Segment werden präzise gemessen:
- `t_audio_input_start` - Erster Audio-Frame
- `t_stt_final` - STT-Ergebnis empfangen
- `t_translate_start/end` - Übersetzungsdauer
- `t_tts_start/end` - TTS-Synthese-Dauer
- `t_audio_play_start` - Start der Wiedergabe
- `stt_segment_end_time` - Ende des Segments laut STT

**Berechnete Metriken**:
- Latenz pro Komponente (STT, Translation, TTS)
- End-zu-End Gesamtlatenz
- Drift (Wiedergabe vs. Original-Timing)
- Statistiken: Durchschnitt, Median, P95, Maximum

### Datenexport
Alle Daten werden lokal gespeichert:
- **segments.jsonl** - Alle Rohdaten pro Segment
- **latency.csv** - Tabellarische Latenz-Übersicht mit Statistiken
- **original.srt** - Original-Transkript mit Zeitstempeln
- **translated.srt** - Übersetzung mit Zeitstempeln

### GUI
- Live-Anzeige von Original und Übersetzung
- Echtzeit Latenz-Metriken und Drift-Überwachung
- Konfiguration von Sprachrichtung, Engine, Stimme
- Audio-Geräte-Auswahl
- Ein-Klick Export aller Dateien

## 📋 Systemanforderungen

- **Python 3.10+** (getestet mit Python 3.14)
- **Linux/Windows/macOS**
- **Moderner PC** (< 30% CPU-Auslastung erwartet)
- **Internetverbindung** für API-Zugriff
- **Audio-Geräte** (Line-In oder Mikrofon + Ausgabegerät)

## 🚀 Installation

### 1. Repository klonen

```bash
git clone <repository-url>
cd TranslatorCC
```

### 2. Python Virtual Environment erstellen

```bash
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# oder
venv\Scripts\activate  # Windows
```

### 3. Dependencies installieren

```bash
pip install -r requirements.txt
```

### 4. PyAudio installieren (systemabhängig)

**Linux (Debian/Ubuntu)**:
```bash
sudo apt-get install portaudio19-dev python3-pyaudio
pip install pyaudio
```

**macOS**:
```bash
brew install portaudio
pip install pyaudio
```

**Windows**:
```bash
pip install pyaudio
# Falls Fehler: Download pre-built wheel von
# https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio
```

## 🔑 API-Konfiguration

### Benötigte API-Keys

1. **Google Cloud Project**:
   - Aktivieren Sie folgende APIs:
     - Cloud Speech-to-Text API
     - Cloud Translation API
     - Cloud Text-to-Speech API
   - Erstellen Sie ein Service Account mit JSON-Key
   - Laden Sie die JSON-Datei herunter (z.B. `service-account.json`)

2. **Gemini API Key**:
   - Erstellen Sie einen API Key bei [Google AI Studio](https://aistudio.google.com/app/apikey)

### Konfiguration

Beim ersten Start öffnet sich automatisch der Konfigurations-Dialog.
Sie können ihn auch später über den Button "API Konfiguration" öffnen.

**Eingaben**:
- Pfad zur Google Cloud Service Account JSON-Datei
- Gemini API Key

Die Konfiguration wird verschlüsselt in `config.json` gespeichert.

## 📖 Verwendung

### Anwendung starten

```bash
python main.py
```

### Workflow

1. **Konfiguration prüfen**
   - Stellen Sie sicher, dass API-Credentials konfiguriert sind

2. **Sprachrichtung wählen**
   - Wählen Sie aus 5 unterstützten Sprachpaaren

3. **Audio-Geräte auswählen**
   - Eingang: Mikrofon oder Line-In
   - Ausgang: Lautsprecher, Kopfhörer oder Funk-Sender

4. **Optionen einstellen**
   - Übersetzungs-Engine: Gemini (empfohlen) oder Google Cloud
   - Stimme: Laomedeia (weiblich) oder Rasalgethi (männlich)

5. **Start drücken**
   - Die Übersetzung startet sofort
   - Original und Übersetzung werden live angezeigt
   - Latenz-Metriken werden in Echtzeit aktualisiert

6. **Stop drücken**
   - Beendet die Übersetzung
   - Daten werden automatisch exportiert

7. **Daten exportieren**
   - Klicken Sie "Alle Dateien exportieren"
   - Öffnen Sie den Ausgabeordner mit "Ausgabeordner öffnen"

## 📁 Projektstruktur

```
TranslatorCC/
├── main.py                 # Entry point
├── requirements.txt        # Python dependencies
├── config.example.json     # Example configuration
├── src/
│   ├── config.py          # Configuration management
│   ├── audio/
│   │   ├── device_manager.py    # Audio device enumeration
│   │   ├── input.py             # Audio capture
│   │   └── output.py            # Audio playback
│   ├── services/
│   │   ├── stt.py               # Google Cloud STT streaming
│   │   ├── translation.py       # Gemini + Google Translation
│   │   └── tts.py               # Google TTS
│   ├── pipeline/
│   │   ├── orchestrator.py      # Main pipeline controller
│   │   └── metrics.py           # Latency tracking
│   ├── storage/
│   │   └── exporter.py          # Data export (JSONL, CSV, SRT)
│   └── gui/
│       ├── main_window.py       # Main application window
│       └── config_dialog.py     # Configuration dialog
└── output/                      # Output directory (created automatically)
    └── session_YYYYMMDD_HHMMSS/
        ├── segments.jsonl
        ├── latency.csv
        ├── original.srt
        └── translated.srt
```

## 🎨 Style-Control für Übersetzung

Das System verwendet einen vordefinierten Style-Prompt für natürliche Übersetzungen:

> "Übersetze natürlich und in einfacher Sprache, geeignet für Zuhörer in Gottesdiensten."

Dieser Prompt kann in der `config.json` angepasst werden:

```json
{
  "translation": {
    "style_prompt": "Ihr eigener Style-Prompt hier..."
  }
}
```

## 📊 Metriken-Analyse

Die exportierten Daten ermöglichen detaillierte Analysen:

### segments.jsonl
Jede Zeile ist ein JSON-Objekt mit allen Daten eines Segments:
- Original- und übersetzter Text
- Alle Zeitstempel
- Berechnete Latenzen
- Confidence-Score
- Verwendete Engine

### latency.csv
Tabellarische Übersicht mit:
- Pro-Segment Metriken
- Statistiken (Mean, Median, P95, Max)

### SRT-Dateien
Standard-Untertitel-Format für:
- Video-Synchronisation
- Analyse in Video-Tools
- Archivierung

## 🛠️ Troubleshooting

### Audio-Probleme

**"No audio devices found"**:
- Prüfen Sie, dass Audio-Geräte angeschlossen sind
- Linux: Installieren Sie `portaudio19-dev`
- Prüfen Sie System-Audio-Einstellungen

**Kein Audio-Input**:
- Prüfen Sie Mikrofon-Berechtigungen
- Testen Sie das Gerät mit anderen Apps
- Prüfen Sie die Auswahl im Dropdown

### API-Probleme

**"Authentication error"**:
- Prüfen Sie, dass die Service Account JSON-Datei korrekt ist
- Stellen Sie sicher, dass alle APIs im Google Cloud Project aktiviert sind
- Prüfen Sie Gemini API Key

**"Quota exceeded"**:
- Google Cloud APIs haben Limits
- Prüfen Sie Ihr Quota im Cloud Console
- Warten Sie oder erhöhen Sie Limits

### Performance-Probleme

**Hohe Latenz (> 3 Sekunden)**:
- Prüfen Sie Ihre Internetverbindung
- Testen Sie mit Google Cloud Translation statt Gemini
- Reduzieren Sie andere Netzwerk-Last

**CPU-Last zu hoch**:
- Schließen Sie andere rechenintensive Programme
- Prüfen Sie Audio-Buffer-Größe in `config.json`

## 📝 Lizenz

[Lizenz hier einfügen]

## 🤝 Beiträge

Beiträge sind willkommen! Bitte erstellen Sie einen Issue oder Pull Request.

## 📧 Support

Bei Problemen oder Fragen erstellen Sie bitte einen Issue im Repository.

---

**Entwickelt für Simultanübersetzung bei Gottesdiensten und religiösen Veranstaltungen.**
