# Installation Guide - TranslatorCC

## Schnellstart (Linux/Ubuntu)

```bash
# 1. System-Dependencies
sudo apt-get update
sudo apt-get install -y portaudio19-dev python3-venv python3-pip

# 2. Repository klonen
git clone <repository-url>
cd TranslatorCC

# 3. Virtual Environment
python3 -m venv venv
source venv/bin/activate

# 4. Python Dependencies
pip install --upgrade pip
pip install -r requirements.txt

# 5. Anwendung starten
python main.py
```

## Detaillierte Installation nach Betriebssystem

### Ubuntu/Debian Linux

```bash
# System-Pakete
sudo apt-get update
sudo apt-get install -y \
    portaudio19-dev \
    python3-dev \
    python3-venv \
    python3-pip \
    build-essential

# Virtual Environment
python3 -m venv venv
source venv/bin/activate

# Python Packages
pip install --upgrade pip setuptools wheel
pip install -r requirements.txt

# Starten
python main.py
```

### macOS

```bash
# Homebrew installieren (falls nicht vorhanden)
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Dependencies
brew install portaudio python@3.14

# Virtual Environment
python3 -m venv venv
source venv/bin/activate

# Python Packages
pip install --upgrade pip
pip install -r requirements.txt

# Starten
python main.py
```

### Windows

```powershell
# Python 3.14 von python.org installieren

# Virtual Environment (in PowerShell)
python -m venv venv
.\venv\Scripts\Activate.ps1

# Falls Execution Policy Fehler:
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

# Dependencies
pip install --upgrade pip
pip install -r requirements.txt

# PyAudio kann Probleme machen - Alternative:
# Download wheel von: https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio
# pip install PyAudio‑0.2.14‑cp314‑cp314‑win_amd64.whl

# Starten
python main.py
```

## API-Konfiguration

Nach dem ersten Start:

1. **Google Cloud Setup**:
   - Gehen Sie zu: https://console.cloud.google.com
   - Erstellen Sie ein neues Projekt
   - Aktivieren Sie APIs:
     - Cloud Speech-to-Text API
     - Cloud Translation API
     - Cloud Text-to-Speech API
   - Erstellen Sie Service Account:
     - IAM & Admin → Service Accounts → Create
     - Rolle: "Project → Editor" oder spezifische API-Rollen
     - Create Key → JSON → Download

2. **Gemini API Key**:
   - Gehen Sie zu: https://aistudio.google.com/app/apikey
   - Erstellen Sie API Key
   - Kopieren Sie den Key

3. **In TranslatorCC konfigurieren**:
   - Klicken Sie auf "API Konfiguration"
   - Service Account JSON: Wählen Sie heruntergeladene Datei
   - Gemini API Key: Fügen Sie Key ein
   - Speichern

## Troubleshooting

### PyAudio Installation schlägt fehl

**Linux**:
```bash
sudo apt-get install portaudio19-dev python3-dev
pip install --upgrade pip
pip install pyaudio
```

**macOS**:
```bash
brew install portaudio
pip install pyaudio
```

**Windows**:
- Download pre-compiled wheel von:
  https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio
- Installieren mit: `pip install PyAudio-*.whl`

### Qt Platform Plugin Fehler

```bash
# Linux
sudo apt-get install libxcb-xinerama0

# Falls weitere Qt-Fehler:
pip install --upgrade PyQt6 PyQt6-Qt6
```

### "Permission denied" bei Audio-Zugriff

**Linux**:
```bash
# User zur audio-Gruppe hinzufügen
sudo usermod -a -G audio $USER
# Logout/Login erforderlich
```

**macOS**:
- System Preferences → Security & Privacy → Microphone
- TranslatorCC/Python erlauben

**Windows**:
- Settings → Privacy → Microphone
- "Allow apps to access your microphone" aktivieren

## Entwicklung

### Tests ausführen

```bash
# Aktuell keine Tests implementiert
# TODO: pytest hinzufügen
```

### Lokale Änderungen

```bash
# Branch erstellen
git checkout -b feature/meine-aenderung

# Änderungen committen
git add .
git commit -m "Beschreibung der Änderung"

# Push
git push origin feature/meine-aenderung
```

## Aktualisierung

```bash
# Repository aktualisieren
git pull origin main

# Virtual Environment aktivieren
source venv/bin/activate  # Linux/Mac
# oder
.\venv\Scripts\Activate.ps1  # Windows

# Dependencies aktualisieren
pip install --upgrade -r requirements.txt
```
