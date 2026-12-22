"""Point d'entrée : python -m jarvis"""
import sys
import time

from .agenda import obtenir_briefing_intelligent
from .commandes import traiter_commande
from .rappels import arreter_thread_rappels, demarrer_thread_rappels
from .voix import ecouter_commande, ecouter_nom, initialiser_voix, parler, regler_seuil_micro

# La reconnaissance vocale entend parfois un nom proche
VARIATIONS_NOM = ["jarvis", "jarvi", "davis", "jarvice"]


def main():
    print("=== DÉMARRAGE DE JARVIS ===")
    moteur = initialiser_voix()
    try:
        regler_seuil_micro()
    except Exception as e:
        print(f"❌ Impossible d'ouvrir le micro: {type(e).__name__} {e}")

    try:
        parler(moteur, obtenir_briefing_intelligent())
    except Exception as e:
        print(f"Erreur lors du briefing: {e}")
        parler(moteur, "Bonjour, si vous avez besoin de moi, appelez-moi.")

    # Après le briefing, pour que les rappels en retard ne le coupent pas
    demarrer_thread_rappels(moteur)

    while True:
        try:
            texte = ecouter_nom()
            if not any(variation in texte for variation in VARIATIONS_NOM):
                continue  # Nom non détecté : on ne dit rien et on réécoute
            parler(moteur, "Oui monsieur?")
            if not traiter_commande(moteur, ecouter_commande()):
                break
        except KeyboardInterrupt:
            print("\n=== ARRÊT DEMANDÉ PAR L'UTILISATEUR ===")
            break
        except Exception as e:
            print(f"❌ ERREUR DANS LA BOUCLE PRINCIPALE: {e}")
            time.sleep(1)

    arreter_thread_rappels()
    print("=== Jarvis est arrêté ===")


if __name__ == "__main__":
    # Affiche chaque ligne tout de suite, sans planter sur les emojis
    sys.stdout.reconfigure(errors="replace", line_buffering=True)
    main()
