"""Agenda : ajout d'événements, rappels automatiques et résumé du jour."""
import datetime
import re

from .config import AGENDA_FILE, RAPPELS_FILE
from .dates import DATE, normaliser_commande, parser_date_intelligente
from .rappels import ajouter_rappel_simple
from .stockage import charger_donnees, sauvegarder_donnees


def analyser_commande_agenda(commande):
    """Sépare une commande d'agenda en (date, heure, description)"""
    texte = normaliser_commande(commande)
    heure = None
    match = re.search(r"\bà\s+(\d{1,2}h\d{0,2})", texte)
    if match:
        heure = match.group(1)
        texte = texte.replace(match.group(), " ", 1)
    date = "aujourd'hui"
    match = re.search(rf"(?:\bpour\s+)?(?:\ble\s+)?(?<!\w)({DATE})(?!\w)", texte)
    if match:
        date = match.group(1)
        texte = texte.replace(match.group(), " ", 1)
    texte = re.sub(r"\b(?:à|dans|sur)\s+(?:mon|l'|le)\s*(?:agenda|calendrier|planning)\b", " ", texte)
    texte = re.sub(r"^\s*(?:ajoute|note|enregistre|mets|met)\b", " ", texte)
    return date, heure, " ".join(texte.split())


def ajouter_evenement_agenda_ameliore(date, heure, description, rappel_auto=True):
    """
    Ajoute un événement à l'agenda avec possibilité de créer des rappels automatiques

    Args:
        date (str): La date de l'événement
        heure (str): L'heure de l'événement (format HH:MM)
        description (str): La description de l'événement
        rappel_auto (bool): Créer automatiquement des rappels

    Returns:
        str: Message de confirmation
    """
    agenda = charger_donnees(AGENDA_FILE)
    maintenant = datetime.datetime.now()

    # Parser la date avec la nouvelle fonction
    date_event = parser_date_intelligente(date)
    if not date_event:
        return "Je n'ai pas compris la date. Essayez un format comme '30 juin 2025' ou '30/06/2025'."

    # Parser l'heure
    try:
        if heure:
            # Nettoyer l'heure
            heure_clean = heure.replace('h', ':').replace('H', ':')
            if ':' not in heure_clean:
                heure_clean += ':00'

            parts = heure_clean.split(':')
            heures = int(parts[0])
            minutes = int(parts[1]) if len(parts) > 1 and parts[1] else 0

            # Créer le datetime complet
            datetime_event = datetime.datetime.combine(date_event, datetime.time(heures, minutes))
        else:
            # Si pas d'heure spécifiée, mettre à 9h par défaut
            datetime_event = datetime.datetime.combine(date_event, datetime.time(9, 0))
    except Exception as e:
        return f"Erreur avec l'heure: {e}"

    # Formater la clé de date pour l'agenda
    date_cle = date_event.strftime("%Y-%m-%d")

    # Ajouter à l'agenda
    if date_cle not in agenda:
        agenda[date_cle] = []

    evenement = {
        "description": description,
        "heure": datetime_event.strftime("%H:%M"),
        "ajoute_le": maintenant.strftime("%Y-%m-%d %H:%M:%S"),
        "rappels_crees": False
    }

    agenda[date_cle].append(evenement)

    messages = []

    # Sauvegarder l'agenda
    if sauvegarder_donnees(agenda, AGENDA_FILE):
        messages.append(f"Événement ajouté pour le {date_event.strftime('%d/%m/%Y')} à {datetime_event.strftime('%H:%M')}")

        # Créer des rappels automatiques si demandé et si l'événement est dans le futur
        if rappel_auto and datetime_event > maintenant:
            moteur = None

            # Rappel la veille à 20h
            if datetime_event.date() > maintenant.date():
                date_rappel_veille = datetime_event - datetime.timedelta(days=1)
                date_rappel_veille = date_rappel_veille.replace(hour=20, minute=0, second=0)

                if date_rappel_veille > maintenant:
                    texte_veille = f"Rappel: Demain vous avez '{description}' à {datetime_event.strftime('%H:%M')}"
                    if ajouter_rappel_simple(moteur, texte_veille, date_rappel_veille):
                        messages.append("J'ai créé un rappel pour la veille à 20h")

            # Rappel 1 heure avant
            rappel_1h_avant = datetime_event - datetime.timedelta(hours=1)
            if rappel_1h_avant > maintenant:
                texte_1h = f"Attention: '{description}' dans 1 heure à {datetime_event.strftime('%H:%M')}"
                if ajouter_rappel_simple(moteur, texte_1h, rappel_1h_avant):
                    messages.append("J'ai créé un rappel 1 heure avant")

            # Rappel 15 minutes avant
            rappel_15min_avant = datetime_event - datetime.timedelta(minutes=15)
            if rappel_15min_avant > maintenant:
                texte_15min = f"Urgent: '{description}' dans 15 minutes!"
                if ajouter_rappel_simple(moteur, texte_15min, rappel_15min_avant):
                    messages.append("J'ai créé un rappel 15 minutes avant")

    return ". ".join(messages)


def obtenir_briefing_intelligent():
    """
    Génère un briefing intelligent au démarrage qui inclut :
    - Les événements du jour avec rappels si nécessaire
    - Les événements de demain
    - Les rappels actifs
    """
    maintenant = datetime.datetime.now()

    # Formater la date manuellement pour être sûr
    jour_semaine = ['Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi', 'Dimanche']
    mois_noms = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin',
                 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre']

    jour = jour_semaine[maintenant.weekday()]
    jour_num = maintenant.day
    mois = mois_noms[maintenant.month - 1]
    annee = maintenant.year
    heure_str = maintenant.strftime("%H:%M")

    briefing = f"Bonjour! Nous sommes le {jour} {jour_num} {mois} {annee}, il est {heure_str}.\n\n"

    # Charger l'agenda
    agenda = charger_donnees(AGENDA_FILE)

    # Événements d'aujourd'hui
    date_aujourdhui = maintenant.strftime("%Y-%m-%d")
    if date_aujourdhui in agenda and agenda[date_aujourdhui]:
        briefing += "📅 Aujourd'hui vous avez:\n"

        for evt in sorted(agenda[date_aujourdhui], key=lambda x: x.get('heure', '00:00')):
            heure_evt = evt.get('heure', 'heure non définie')
            description = evt['description']

            # Vérifier si l'événement est dans le futur
            try:
                h, m = map(int, heure_evt.split(':'))
                heure_evenement = maintenant.replace(hour=h, minute=m, second=0)

                if heure_evenement > maintenant:
                    temps_restant = heure_evenement - maintenant
                    heures_restantes = temps_restant.seconds // 3600
                    minutes_restantes = (temps_restant.seconds % 3600) // 60

                    if heures_restantes > 0:
                        briefing += f"- À {heure_evt}: {description} (dans {heures_restantes}h{minutes_restantes:02d})\n"
                    else:
                        briefing += f"- À {heure_evt}: {description} (dans {minutes_restantes} minutes!)\n"
                else:
                    briefing += f"- ✓ {heure_evt}: {description} (passé)\n"
            except ValueError:
                briefing += f"- {description}\n"
    else:
        briefing += "Vous n'avez pas d'événements prévus aujourd'hui.\n"

    briefing += "\n"

    # Événements de demain
    date_demain = (maintenant + datetime.timedelta(days=1)).strftime("%Y-%m-%d")
    if date_demain in agenda and agenda[date_demain]:
        briefing += "📅 Demain vous avez:\n"
        for evt in sorted(agenda[date_demain], key=lambda x: x.get('heure', '00:00')):
            heure_evt = evt.get('heure', '')
            if heure_evt:
                briefing += f"- À {heure_evt}: {evt['description']}\n"
            else:
                briefing += f"- {evt['description']}\n"
        briefing += "\n"

    # Rappels actifs pour les prochaines 24h
    rappels = charger_donnees(RAPPELS_FILE)
    rappels_proches = []

    for rappel_id, info in rappels.items():
        if info["statut"] == "actif":
            try:
                date_rappel = datetime.datetime.strptime(info["timestamp"], "%Y-%m-%d %H:%M:%S")
                if maintenant < date_rappel <= maintenant + datetime.timedelta(hours=24):
                    rappels_proches.append((date_rappel, info["texte"]))
            except ValueError:
                continue

    if rappels_proches:
        briefing += "⏰ Rappels dans les prochaines 24h:\n"
        for date_rappel, texte in sorted(rappels_proches):
            if date_rappel.date() == maintenant.date():
                briefing += f"- Aujourd'hui à {date_rappel.strftime('%H:%M')}: {texte}\n"
            else:
                briefing += f"- Demain à {date_rappel.strftime('%H:%M')}: {texte}\n"

    return briefing
