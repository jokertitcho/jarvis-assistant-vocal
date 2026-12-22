"""Réglages de Jarvis, lus dans config.json (fichier personnel, jamais envoyé sur Git)."""
import json
import os
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
FICHIER_CONFIG = RACINE / "config.json"

# Données créées par Jarvis pendant son utilisation
DOSSIER_DONNEES = RACINE / "donnees"
RAPPELS_FILE = DOSSIER_DONNEES / "rappels.json"
AGENDA_FILE = DOSSIER_DONNEES / "agenda.json"
JOURNAL_FILE = DOSSIER_DONNEES / "journal.json"

WINDOWS = os.name == "nt"

# Applications que Jarvis sait ouvrir. config.json peut en ajouter ou les remplacer.
APPLICATIONS_PAR_DEFAUT = {
    "chrome": "C:/Program Files/Google/Chrome/Application/chrome.exe" if WINDOWS else "google-chrome",
    "firefox": "C:/Program Files/Mozilla Firefox/firefox.exe" if WINDOWS else "firefox",
    "notepad": "notepad.exe" if WINDOWS else "gedit",
    "la calculatrice": "calc.exe" if WINDOWS else "gnome-calculator",
    "calculatrice": "calc.exe" if WINDOWS else "gnome-calculator",
    "google": "https://www.google.com",
    "vs code": "%LOCALAPPDATA%/Programs/Microsoft VS Code/Code.exe",
    "vscode": "%LOCALAPPDATA%/Programs/Microsoft VS Code/Code.exe",
    "whatsapp": "whatsapp:",  # Le chemin WindowsApps change à chaque mise à jour
    "explorateur": "explorer.exe" if WINDOWS else "nautilus",
    "explorateur de fichiers": "explorer.exe" if WINDOWS else "nautilus",
    "fichiers": "explorer.exe" if WINDOWS else "nautilus",
    "mes fichiers": "explorer.exe" if WINDOWS else "nautilus",
}


def lire_config(fichier=FICHIER_CONFIG):
    """Lit config.json. Sans ce fichier, Jarvis utilise les réglages par défaut."""
    try:
        with open(fichier, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}
    except (OSError, json.JSONDecodeError) as e:
        print(f"config.json est illisible, réglages par défaut utilisés : {e}")
        return {}


_config = lire_config()

CLE_OPENWEATHER = os.environ.get("OPENWEATHER_API_KEY") or _config.get("cle_openweather", "")
VILLE_PAR_DEFAUT = _config.get("ville_par_defaut", "Paris,FR")
APPLICATIONS = {
    nom: os.path.expandvars(chemin)
    for nom, chemin in {**APPLICATIONS_PAR_DEFAUT, **_config.get("applications", {})}.items()
}
