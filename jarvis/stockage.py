"""Lecture et écriture des fichiers JSON."""
import json
import os


def charger_donnees(fichier):
    """Charge les données depuis un fichier JSON"""
    if os.path.exists(fichier):
        try:
            with open(fichier, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"Erreur lors du chargement du fichier {fichier}: {e}")
            return {}
    return {}


def sauvegarder_donnees(donnees, fichier):
    """Sauvegarde des données dans un fichier JSON"""
    try:
        os.makedirs(os.path.dirname(os.path.abspath(fichier)), exist_ok=True)
        with open(fichier, 'w', encoding='utf-8') as f:
            json.dump(donnees, f, ensure_ascii=False, indent=4)
        return True
    except Exception as e:
        print(f"Erreur lors de la sauvegarde du fichier {fichier}: {e}")
        return False
