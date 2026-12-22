"""Aiguillage : relie la phrase entendue à la bonne action."""
import datetime
import re
import subprocess
import time

from .agenda import ajouter_evenement_agenda_ameliore, analyser_commande_agenda
from .calculs import repondre_question
from .config import AGENDA_FILE, JOURNAL_FILE, RAPPELS_FILE
from .dates import contient_mot, parser_date_intelligente
from .internet import extraire_ville, obtenir_meteo, rechercher_sur_internet
from .rappels import ajouter_rappel_simple, gerer_rappel_ameliore, verrou_rappels
from .stockage import charger_donnees, sauvegarder_donnees
from .systeme import (eteindre_pc, fermer_application, obtenir_date, obtenir_heure,
                      ouvrir_application, regler_volume)
from .voix import dicter_texte, ecouter_commande, ecrire_texte, parler


def traiter_commande(moteur, commande):
    """Exécute une commande. Retourne False si Jarvis doit s'arrêter, True sinon."""
    # Gérer les différents cas d'erreur
    if commande == "silence" or commande == "__timeout__" or commande == "":
        parler(moteur, "Je n'ai rien entendu. Pouvez-vous répéter?")
        return True
    elif commande == "incompréhensible":
        parler(moteur, "Je n'ai pas compris. Pouvez-vous reformuler?")
        return True
    elif commande.startswith("erreur") or commande.startswith("__error__"):
        parler(moteur, "J'ai rencontré un problème technique. Essayons à nouveau.")
        return True

    # SECTION 1: COMMANDES SYSTÈME
    # Éteindre l'ordinateur
    elif any(phrase in commande for phrase in ["éteins le pc", "éteins l'ordinateur", "arrête le pc", "arrête l'ordinateur", "éteindre le pc", "éteindre l'ordinateur"]):
        reponse = eteindre_pc(30)  # 30 secondes : le temps de pouvoir annuler
        parler(moteur, reponse)

    # Annuler l'extinction
    elif re.search(r"\bannuler? (?:l')?(?:extinction|arrêt)\b", commande):
        try:
            subprocess.Popen("shutdown /a", shell=True)
            parler(moteur, "J'ai annulé l'extinction de l'ordinateur.")
        except Exception as e:
            parler(moteur, f"Je n'ai pas pu annuler l'extinction. Erreur: {str(e)}")

    # Quitter Jarvis (phrase exacte, sinon "arrête chrome" fermerait Jarvis)
    elif "au revoir" in commande or commande in ["stop", "arrête", "arrête-toi", "arrête toi", "stop jarvis", "arrête jarvis"]:
        parler(moteur, "Au revoir ! À bientôt.")
        return False

    # À PARTIR D'ICI L'ORDRE COMPTE : le premier test vrai gagne.
    # Les commandes précises passent donc avant les mots courants ("heure", "temps"...)

    # SECTION 2: DICTÉE ET RECHERCHE (la suite de la phrase est libre)
    elif commande.startswith(("écris", "tape", "dicte", "écrire")) and "journal" not in commande:
        if ":" in commande:
            texte_a_ecrire = commande.split(":", 1)[1].strip()
            reponse = ecrire_texte(texte_a_ecrire)
        else:
            reponse = dicter_texte(moteur)  # Activer la dictée si aucun texte n'est précisé
        parler(moteur, reponse)

    elif contient_mot(commande, ["recherche", "cherche"]):
        requete = re.split(r"\b(?:recherche|cherche)\b", commande, maxsplit=1)[1].strip()
        if requete:
            parler(moteur, rechercher_sur_internet(requete))
        else:
            parler(moteur, "Que voulez-vous rechercher?")

    # SECTION 3: RAPPELS
    elif "test rappel" in commande or "test de rappel" in commande:
        test_time = datetime.datetime.now() + datetime.timedelta(seconds=10)
        if ajouter_rappel_simple(moteur, "Test de rappel", test_time):
            parler(moteur, "Test de rappel créé, vous devriez l'entendre dans 10 secondes.")
        else:
            parler(moteur, "Erreur lors de la création du test de rappel.")

    # Supprimer les rappels
    elif contient_mot(commande, ["rappels"]) and contient_mot(commande, ["supprime", "efface", "annule"]):
        if "tous" in commande or "tout" in commande:
            # Supprimer tous les rappels
            with verrou_rappels:
                rappels = charger_donnees(RAPPELS_FILE)
                actifs = [info for info in rappels.values() if info["statut"] == "actif"]
                count = len(actifs)
                for info in actifs:
                    info["statut"] = "annulé"
                sauvegarde_ok = sauvegarder_donnees(rappels, RAPPELS_FILE)

            if count > 0:
                if sauvegarde_ok:
                    reponse = f"J'ai supprimé {count} rappel{'s' if count > 1 else ''} actif{'s' if count > 1 else ''}."
                else:
                    reponse = "Erreur lors de la suppression des rappels."
            else:
                reponse = "Vous n'avez aucun rappel actif à supprimer."
        else:
            reponse = "Voulez-vous supprimer tous vos rappels? Dites 'supprime tous les rappels' pour confirmer."

        parler(moteur, reponse)

    # Consulter les rappels
    elif contient_mot(commande, ["rappels"]):
        rappels = charger_donnees(RAPPELS_FILE)
        rappels_actifs = []
        maintenant = datetime.datetime.now()

        for rappel_id, info in rappels.items():
            if info["statut"] == "actif":
                try:
                    date_rappel = datetime.datetime.strptime(info["timestamp"], "%Y-%m-%d %H:%M:%S")
                    if date_rappel > maintenant:
                        rappels_actifs.append((date_rappel, info["texte"]))
                except ValueError:
                    continue

        if rappels_actifs:
            # Trier par date
            rappels_actifs.sort(key=lambda x: x[0])

            if len(rappels_actifs) == 1:
                date_rappel, texte = rappels_actifs[0]
                if date_rappel.date() == maintenant.date():
                    reponse = f"Vous avez 1 rappel actif: '{texte}' aujourd'hui à {date_rappel.strftime('%H:%M')}"
                elif date_rappel.date() == (maintenant + datetime.timedelta(days=1)).date():
                    reponse = f"Vous avez 1 rappel actif: '{texte}' demain à {date_rappel.strftime('%H:%M')}"
                else:
                    reponse = f"Vous avez 1 rappel actif: '{texte}' le {date_rappel.strftime('%d/%m/%Y à %H:%M')}"
            else:
                reponse = f"Vous avez {len(rappels_actifs)} rappels actifs:\n"
                for i, (date_rappel, texte) in enumerate(rappels_actifs[:5], 1):  # Limiter à 5
                    if date_rappel.date() == maintenant.date():
                        reponse += f"{i}. '{texte}' aujourd'hui à {date_rappel.strftime('%H:%M')}\n"
                    elif date_rappel.date() == (maintenant + datetime.timedelta(days=1)).date():
                        reponse += f"{i}. '{texte}' demain à {date_rappel.strftime('%H:%M')}\n"
                    else:
                        reponse += f"{i}. '{texte}' le {date_rappel.strftime('%d/%m/%Y à %H:%M')}\n"

                if len(rappels_actifs) > 5:
                    reponse += f"... et {len(rappels_actifs) - 5} autres"
        else:
            reponse = "Vous n'avez aucun rappel actif."

        parler(moteur, reponse)

    # Créer un rappel
    elif "rappel" in commande:
        gerer_rappel_ameliore(moteur, commande)

    # SECTION 4: AGENDA
    elif contient_mot(commande, ["agenda", "calendrier", "planning"]):
        # Supprimer agenda
        if ("supprime" in commande or "efface" in commande) and "agenda" in commande:
            if sauvegarder_donnees({}, AGENDA_FILE):
                reponse = "Tous les événements de l'agenda ont été supprimés."
            else:
                reponse = "Erreur lors de la suppression de l'agenda."
            parler(moteur, reponse)

        # Ajouter à l'agenda
        elif contient_mot(commande, ["ajoute", "note", "enregistre", "met", "mets"]):
            date, heure, description = analyser_commande_agenda(commande)
            if not description:
                parler(moteur, "Que souhaitez-vous ajouter à votre agenda?")
                description = ecouter_commande()
                if not description or description.startswith("__"):
                    return True
            parler(moteur, ajouter_evenement_agenda_ameliore(date, heure, description))

        # Consulter l'agenda
        else:
            date, _, _ = analyser_commande_agenda(commande)
            date_event = parser_date_intelligente(date) or datetime.date.today()
            evenements = charger_donnees(AGENDA_FILE).get(date_event.strftime("%Y-%m-%d"), [])
            if evenements:
                reponse = f"Voici votre agenda pour {date} :"
                for i, evt in enumerate(sorted(evenements, key=lambda e: e.get("heure", "")), 1):
                    reponse += f"\n{i}. {evt.get('heure', '')} {evt['description']}"
            else:
                reponse = f"Vous n'avez pas d'événements prévus pour {date}."
            parler(moteur, reponse)

    # SECTION 5: JOURNAL PERSONNEL
    elif contient_mot(commande, ["journal"]):
        if any(mot in commande for mot in ["ajoute", "note", "écris"]):
            # Extraire le texte à ajouter
            texte = commande
            for mot in ["ajoute", "note", "écris", "dans mon journal personnel", "à mon journal personnel", "dans mon journal", "à mon journal", "au journal"]:
                texte = texte.replace(mot, "")
            texte = texte.strip()

            if not texte:
                parler(moteur, "Que souhaitez-vous ajouter à votre journal?")
                journal_texte = ecouter_commande()
                if journal_texte and not journal_texte.startswith("__"):
                    texte = journal_texte
                else:
                    return True

            journal = charger_donnees(JOURNAL_FILE)
            entree_id = str(int(time.time() * 1000))
            journal[entree_id] = {
                "texte": texte,
                "date": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            if sauvegarder_donnees(journal, JOURNAL_FILE):
                reponse = "J'ai ajouté cette entrée à votre journal personnel."
            else:
                reponse = "Erreur lors de l'ajout de l'entrée au journal."
            parler(moteur, reponse)

        elif any(mot in commande for mot in ["lis", "lire", "affiche", "montre"]):
            # Extraire le nombre d'entrées à lire
            nombre = 3  # Par défaut
            match = re.search(r'(\d+)', commande)
            if match:
                nombre = int(match.group(1))

            journal = charger_donnees(JOURNAL_FILE)
            if not journal:
                reponse = "Votre journal personnel ne contient aucune entrée."
            else:
                entrees_triees = sorted(journal.items(),
                                       key=lambda x: datetime.datetime.strptime(x[1]["date"], "%Y-%m-%d %H:%M:%S"),
                                       reverse=True)
                entrees_recentes = entrees_triees[:nombre]

                reponse = f"Voici vos {len(entrees_recentes)} dernières entrées de journal :\n\n"
                for entree_id, info in entrees_recentes:
                    date_obj = datetime.datetime.strptime(info["date"], "%Y-%m-%d %H:%M:%S")
                    date_formattee = date_obj.strftime("%d/%m/%Y à %H:%M")
                    reponse += f"Le {date_formattee} : {info['texte']}\n\n"
            parler(moteur, reponse)
        else:
            parler(moteur, "Dites 'ajoute' ou 'lis' avec votre journal.")

    # SECTION 6: VOLUME
    elif contient_mot(commande, ["volume", "son", "mute", "unmute", "sourdine"]):
        # "unmute" AVANT "mute", car "unmute" contient "mute"
        if "unmute" in commande or re.search(r"\b(?:rétablis|remets?|réactive) le son\b", commande):
            reponse = regler_volume(action="unmute")
        elif "mute" in commande or "sourdine" in commande or "coupe le son" in commande:
            reponse = regler_volume(action="mute")
        elif any(phrase in commande for phrase in ["augmente", "monte", "plus fort"]):
            reponse = regler_volume(action="augmenter")
        elif any(phrase in commande for phrase in ["baisse", "diminue", "moins fort"]):
            reponse = regler_volume(action="diminuer")
        elif "règle" in commande or "met" in commande or "mets" in commande:
            # Extraction du niveau de volume
            match = re.search(r'(\d+)(\s*%)?', commande)
            if match:
                niveau = int(match.group(1))
                reponse = regler_volume(niveau=niveau)
            else:
                reponse = "Je n'ai pas compris le niveau de volume souhaité."
        else:
            # Par défaut, afficher le volume actuel
            reponse = regler_volume()
        parler(moteur, reponse)

    # SECTION 7: APPLICATIONS
    elif contient_mot(commande, ["ouvre", "lance", "démarre", "donne-moi"]):
        app_name = re.split(r"\b(?:ouvre|lance|démarre|donne-moi)\b(?:-moi)?", commande, maxsplit=1)[1].strip()
        parler(moteur, ouvrir_application(app_name))

    elif contient_mot(commande, ["ferme", "éteins", "arrête", "quitte", "termine", "stop"]):
        app_name = re.split(r"\b(?:ferme|éteins|arrête|quitte|termine|stop)\b", commande, maxsplit=1)[1].strip()
        if app_name:
            parler(moteur, fermer_application(app_name))
        else:
            parler(moteur, "Quelle application souhaitez-vous fermer?")

    # SECTION 8: MÉTÉO, HEURE, DATE
    elif contient_mot(commande, ["météo", "température", "climat"]) or ("temps" in commande and "combien de temps" not in commande):
        parler(moteur, obtenir_meteo(extraire_ville(commande)))

    elif contient_mot(commande, ["heure"]):
        parler(moteur, obtenir_heure())

    elif contient_mot(commande, ["date", "quel jour"]):
        parler(moteur, obtenir_date())

    # SECTION 9: CALCULS ET CONVERSIONS
    else:
        reponse = repondre_question(commande)
        if reponse is None:
            parler(moteur, "Je n'ai pas compris. Reformulez ou dites 'annuler'.")
            nouvelle_commande = ecouter_commande()
            if nouvelle_commande in ["annuler", "annule"]:
                parler(moteur, "D'accord, j'annule.")
            elif nouvelle_commande and not nouvelle_commande.startswith("__"):
                reponse = repondre_question(nouvelle_commande)
                parler(moteur, reponse or "Désolé, je ne comprends vraiment pas.")
        else:
            parler(moteur, reponse)

    return True
