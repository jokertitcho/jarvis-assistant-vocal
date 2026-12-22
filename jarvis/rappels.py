"""Création, analyse et annonce des rappels."""
import datetime
import re
import threading
import time

from .config import RAPPELS_FILE
from .dates import DATE, normaliser_commande, parser_date_intelligente
from .stockage import charger_donnees, sauvegarder_donnees
from .voix import ecouter_commande, parler

rappel_thread_actif = False
verrou_rappels = threading.Lock()


def ajouter_rappel_simple(moteur, texte, date_heure):
    """
    Ajoute un rappel simple à une date et heure précise
    """
    # Le verrou évite que le thread des rappels écrive dans le fichier en même temps
    with verrou_rappels:
        rappels = charger_donnees(RAPPELS_FILE)

        # Identifiant unique (nanosecondes : plusieurs rappels peuvent être créés d'affilée)
        rappel_id = str(time.time_ns())
        while rappel_id in rappels:
            rappel_id += "0"

        rappels[rappel_id] = {
            "texte": texte,
            "timestamp": date_heure.strftime("%Y-%m-%d %H:%M:%S"),
            "statut": "actif",
            "type": "simple"
        }
        return sauvegarder_donnees(rappels, RAPPELS_FILE)


def verifier_rappels_ameliore(moteur):
    """
    Annonce les rappels arrivés à l'heure (tourne dans son propre thread)
    """
    global rappel_thread_actif
    print("Thread de vérification des rappels démarré")

    while rappel_thread_actif:
        try:
            a_annoncer = []
            # Le verrou est gardé le moins longtemps possible : on parle APRÈS l'avoir rendu
            with verrou_rappels:
                rappels = charger_donnees(RAPPELS_FILE)
                maintenant = datetime.datetime.now()
                for rappel_id, info in rappels.items():
                    if info["statut"] != "actif":
                        continue
                    try:
                        date_rappel = datetime.datetime.strptime(info["timestamp"], "%Y-%m-%d %H:%M:%S")
                    except ValueError as e:
                        print(f"Erreur lors du traitement du rappel {rappel_id}: {e}")
                        continue
                    if date_rappel <= maintenant:
                        a_annoncer.append(info["texte"])
                        info["statut"] = "terminé"
                if a_annoncer:
                    sauvegarder_donnees(rappels, RAPPELS_FILE)

            for texte in a_annoncer:
                parler(moteur, f"🔔 Rappel: {texte}")

            time.sleep(5)

        except Exception as e:
            print(f"Erreur dans le thread de rappels: {e}")
            time.sleep(60)


def demarrer_thread_rappels(moteur):
    """Démarre le thread de vérification des rappels de manière sécurisée"""
    global rappel_thread_actif

    if not rappel_thread_actif:
        rappel_thread_actif = True
        thread = threading.Thread(target=verifier_rappels_ameliore, args=(moteur,))
        thread.daemon = True
        thread.start()
        return True
    return False


def arreter_thread_rappels():
    """Arrête proprement le thread de rappels"""
    global rappel_thread_actif
    rappel_thread_actif = False


def analyser_commande_rappel(commande):
    """
    Analyse une commande de rappel.
    Retourne (texte_rappel, datetime_rappel) ou (None, None) si échec
    """
    maintenant = datetime.datetime.now()
    commande_lower = normaliser_commande(commande)

    DEBUT = r"rappel(?:le|les|er|ez)?[\-\s]?moi\s+"
    LIEN = r"(?:de\s+|d'|pour\s+)?"
    HEURE = r"à\s+(\d{1,2})[h:]?(\d{0,2})"

    # Pattern 1: "rappelle-moi [date] à [heure] de [texte]"
    pattern1 = rf"{DEBUT}(?:le\s+)?({DATE})\s+{HEURE}\s+{LIEN}(.+)"

    # Pattern 2: "rappelle-moi de [texte] [date] à [heure]"
    pattern2 = rf"{DEBUT}{LIEN}(.+?)\s+(?:le\s+)?({DATE})\s+{HEURE}(?!\d)"

    # Pattern 3: "rappelle-moi à [heure] de [texte]" (aujourd'hui)
    pattern3 = rf"{DEBUT}{HEURE}\s+{LIEN}(.+)"

    # Pattern 4: "rappelle-moi de [texte] à [heure]" (aujourd'hui)
    pattern4 = rf"{DEBUT}{LIEN}(.+?)\s+{HEURE}(?:\s|$)"

    # Pattern 7: "rappelle-moi dans [délai] de [texte]"
    pattern7 = rf"{DEBUT}dans\s+(\d+)\s+(minute|heure|jour)s?\s+{LIEN}(.+)"

    # Pattern 9: "rappelle-moi de [texte] dans [délai]"
    pattern9 = rf"{DEBUT}{LIEN}(.+?)\s+dans\s+(\d+)\s+(minute|heure|jour)s?$"

    # Pattern 8: Simple "rappel" ou "rappelle-moi" sans autre info
    pattern8 = r'^rappel(?:le|les|er|ez)?[\-\s]?moi\s*$|^rappel\s*$'

    patterns = [
        (pattern1, "pattern1"),
        (pattern2, "pattern2"),
        (pattern3, "pattern3"),
        (pattern4, "pattern4"),
        (pattern7, "pattern7"),
        (pattern9, "pattern9"),
        (pattern8, "pattern8")
    ]

    for pattern, nom_pattern in patterns:
        match = re.search(pattern, commande_lower)
        if match:
            try:
                if nom_pattern == "pattern1":
                    date_str = match.group(1).strip()
                    heures = int(match.group(2))
                    minutes = int(match.group(3)) if match.group(3) else 0
                    texte = match.group(4).strip()

                    date_parsed = parser_date_intelligente(date_str)
                    if date_parsed:
                        datetime_rappel = datetime.datetime.combine(date_parsed, datetime.time(heures, minutes))
                        if datetime_rappel > maintenant:
                            return texte, datetime_rappel

                elif nom_pattern == "pattern2":
                    texte = match.group(1).strip()
                    date_str = match.group(2).strip()
                    heures = int(match.group(3))
                    minutes = int(match.group(4)) if match.group(4) else 0

                    date_parsed = parser_date_intelligente(date_str)
                    if date_parsed:
                        datetime_rappel = datetime.datetime.combine(date_parsed, datetime.time(heures, minutes))
                        if datetime_rappel > maintenant:
                            return texte, datetime_rappel

                elif nom_pattern == "pattern3":
                    heures = int(match.group(1))
                    minutes = int(match.group(2)) if match.group(2) else 0
                    texte = match.group(3).strip()

                    date_rappel = maintenant.replace(hour=heures, minute=minutes, second=0, microsecond=0)
                    if date_rappel <= maintenant:
                        date_rappel += datetime.timedelta(days=1)
                    return texte, date_rappel

                elif nom_pattern == "pattern4":
                    texte = match.group(1).strip()
                    heures = int(match.group(2))
                    minutes = int(match.group(3)) if match.group(3) else 0

                    # Vérifier que le texte ne contient pas d'indications temporelles
                    mots_temps = ['demain', 'aujourd\'hui', 'lundi', 'mardi', 'mercredi', 'jeudi', 'vendredi', 'samedi', 'dimanche']
                    if any(mot in texte.lower() for mot in mots_temps):
                        continue

                    date_rappel = maintenant.replace(hour=heures, minute=minutes, second=0, microsecond=0)
                    if date_rappel <= maintenant:
                        date_rappel += datetime.timedelta(days=1)
                    return texte, date_rappel

                elif nom_pattern in ("pattern7", "pattern9"):
                    if nom_pattern == "pattern7":
                        nombre, unite, texte = match.groups()
                    else:
                        texte, nombre, unite = match.groups()
                    nombre = int(nombre)
                    texte = texte.strip()

                    if 'minute' in unite:
                        date_rappel = maintenant + datetime.timedelta(minutes=nombre)
                    elif 'heure' in unite:
                        date_rappel = maintenant + datetime.timedelta(hours=nombre)
                    elif 'jour' in unite:
                        date_rappel = maintenant + datetime.timedelta(days=nombre)

                    return texte, date_rappel

                elif nom_pattern == "pattern8":
                    # Commande incomplète
                    return "INCOMPLETE", None

            except (ValueError, OverflowError):
                continue  # Heure ou date impossible (ex : 27h)

    return None, None


def gerer_rappel_ameliore(moteur, commande):
    """
    Gestion améliorée des rappels avec interaction utilisateur
    """
    try:
        print(f"Commande de rappel détectée: {commande}")
        texte_rappel, date_rappel = analyser_commande_rappel(commande)

        if texte_rappel == "INCOMPLETE":
            # Commande incomplète, demander plus d'informations
            parler(moteur, "Pour quoi voulez-vous que je vous rappelle?")

            # Écouter la description
            description = ecouter_commande()
            if description and not description.startswith("__"):
                parler(moteur, "À quelle heure? Par exemple: '14h30' ou 'demain à 9h'")

                # Écouter l'heure
                heure_commande = ecouter_commande()
                if heure_commande and not heure_commande.startswith("__"):
                    # Reformer la commande complète ("14h30" devient "à 14h30")
                    if heure_commande[0].isdigit():
                        heure_commande = f"à {heure_commande}"
                    commande_complete = f"rappelle-moi de {description} {heure_commande}"
                    return gerer_rappel_ameliore(moteur, commande_complete)

            parler(moteur, "Je n'ai pas pu créer le rappel. Essayez une commande comme 'rappelle-moi demain à 9h de prendre rendez-vous'")
            return

        elif texte_rappel and date_rappel:
            if ajouter_rappel_simple(moteur, texte_rappel, date_rappel):
                # Générer le message de confirmation
                maintenant = datetime.datetime.now()

                if date_rappel.date() == maintenant.date():
                    if date_rappel <= maintenant + datetime.timedelta(hours=1):
                        temps_restant = date_rappel - maintenant
                        minutes = round(temps_restant.total_seconds() / 60)
                        message = f"D'accord, je vous rappellerai '{texte_rappel}' dans {minutes} minutes"
                    else:
                        message = f"D'accord, je vous rappellerai '{texte_rappel}' aujourd'hui à {date_rappel.strftime('%H:%M')}"

                elif date_rappel.date() == (maintenant + datetime.timedelta(days=1)).date():
                    message = f"D'accord, je vous rappellerai '{texte_rappel}' demain à {date_rappel.strftime('%H:%M')}"
                else:
                    message = f"D'accord, je vous rappellerai '{texte_rappel}' le {date_rappel.strftime('%d/%m/%Y à %H:%M')}"

                parler(moteur, message)
            else:
                parler(moteur, "Je n'ai pas pu créer ce rappel.")
        else:
            parler(moteur, "Je n'ai pas bien compris votre demande de rappel. Essayez par exemple: 'rappelle-moi demain à 9h de prendre rendez-vous'")

    except Exception as e:
        print(f"Erreur dans gerer_rappel_ameliore: {e}")
        parler(moteur, "Je n'ai pas pu traiter votre demande de rappel.")
