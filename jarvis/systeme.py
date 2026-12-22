"""Actions sur Windows : volume, applications, extinction, heure et date."""
import datetime
import os
import re
import subprocess
import webbrowser

from .config import APPLICATIONS


def obtenir_heure():
    """
    Retourne l'heure actuelle sous forme de chaîne de caractères.
    """
    heure = datetime.datetime.now().strftime("%H:%M")
    return f"Il est {heure}"


def obtenir_date():
    """
    Retourne la date actuelle sous forme de chaîne de caractères.
    """
    # Noms écrits à la main pour être sûr d'avoir la date en français
    jours = ['lundi', 'mardi', 'mercredi', 'jeudi', 'vendredi', 'samedi', 'dimanche']
    mois = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin',
            'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre']
    d = datetime.datetime.now()
    return f"Nous sommes le {jours[d.weekday()]} {d.day} {mois[d.month - 1]} {d.year}"


def regler_volume(niveau=None, action=None):
    """
    Règle le volume du système.

    Args:
        niveau (int, optional): Niveau de volume entre 0 et 100. Par défaut None.
        action (str, optional): Action à effectuer : 'augmenter', 'diminuer', 'mute', 'unmute'. Par défaut None.

    Returns:
        str: Message de confirmation
    """
    try:
        # Pour Windows, nous utilisons la bibliothèque pycaw
        from ctypes import cast, POINTER
        from comtypes import CLSCTX_ALL
        from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume

        # Obtenir interface pour le contrôle du volume
        devices = AudioUtilities.GetSpeakers()
        if hasattr(devices, "EndpointVolume"):
            volume = devices.EndpointVolume  # Versions récentes de pycaw
        else:
            interface = devices.Activate(
                IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
            volume = cast(interface, POINTER(IAudioEndpointVolume))

        # Obtenir le niveau actuel (échelle de 0.0 à 1.0)
        current_volume = volume.GetMasterVolumeLevelScalar()
        current_level = int(current_volume * 100)

        # Vérifier si la sourdine est activée
        muted = volume.GetMute()

        # Action à effectuer
        if action == "mute" or action == "sourdine":
            volume.SetMute(1, None)
            return "J'ai mis le son en sourdine."

        elif action == "unmute" or action == "rétablir":
            volume.SetMute(0, None)
            return f"J'ai rétabli le son. Le volume est à {current_level}%."

        elif action == "augmenter":
            # Augmenter de 10% (ou selon préférence)
            new_level = min(current_level + 10, 100)
            volume.SetMasterVolumeLevelScalar(new_level / 100, None)
            return f"J'ai augmenté le volume à {new_level}%."

        elif action == "diminuer" or action == "baisser":
            # Diminuer de 10% (ou selon préférence)
            new_level = max(current_level - 10, 0)
            volume.SetMasterVolumeLevelScalar(new_level / 100, None)
            return f"J'ai baissé le volume à {new_level}%."

        elif niveau is not None:
            # Vérifier que le niveau est dans la plage correcte
            if 0 <= niveau <= 100:
                volume.SetMasterVolumeLevelScalar(niveau / 100, None)
                return f"J'ai réglé le volume à {niveau}%."
            else:
                return "Le niveau de volume doit être entre 0 et 100."

        else:
            return f"Le volume actuel est à {current_level}%."

    except ImportError:
        return "La bibliothèque pycaw n'est pas installée. Utilisez 'pip install pycaw' pour l'installer."
    except Exception as e:
        return f"Erreur lors du réglage du volume: {str(e)}"


def ouvrir_application(nom_app):
    """
    Ouvre une application spécifiée par son nom.
    Retourne un message indiquant si l'opération a réussi.
    """
    # Séparer les noms d'applications s'il y en a plusieurs
    separateurs = [" et "," est ", ",", " puis ", " + ", " ainsi que "]
    pattern = "|".join(map(re.escape, separateurs))
    # Diviser la commande pour extraire les noms d'applications
    apps = [a.strip() for a in re.split(pattern, nom_app)]
    apps_ouvertes = []

    for app in apps:
        app = app.lower().strip()
        try:
            if app in APPLICATIONS:
                action = APPLICATIONS[app]
                if action.startswith("http"):
                    webbrowser.open(action)  # Site web
                elif os.name == 'nt':
                    # On vérifie le fichier seulement pour un chemin complet :
                    # Windows trouve tout seul "notepad.exe" ou "calc.exe"
                    if os.path.isabs(action) and not os.path.exists(action):
                        raise FileNotFoundError(f"Le chemin {action} est introuvable")
                    os.startfile(action)
                else:
                    subprocess.Popen([action])

                apps_ouvertes.append(app)
                print(f"✅ {app} ouvert avec succès")

        except Exception as e:
            print(f"❌ Erreur lors de l'ouverture de {app}: {e}")

    if apps_ouvertes:
        if len(apps_ouvertes) == 1:
            return f"J'ai ouvert {apps_ouvertes[0]}"
        else:
            return f"J'ai ouvert {', '.join(apps_ouvertes[:-1])} et {apps_ouvertes[-1]}"
    else:
        return "Je n'ai pas pu ouvrir les applications demandées"


def fermer_application(nom_app):
    """
    Ferme une application spécifiée par son nom.
    Retourne un message indiquant si l'opération a réussi.
    """
    # Dictionnaire associant les noms d'applications à leurs processus Windows
    applications = {
        "chrome": "chrome.exe",
        "firefox": "firefox.exe",
        "notepad": "notepad.exe",
        "la calculatrice": ["CalculatorApp.exe", "Calculator.exe", "calc.exe"],
        "calculatrice": ["CalculatorApp.exe", "Calculator.exe", "calc.exe"],
        "steam": "steam.exe",
        "discorde": "Discord.exe",
        "discord": "Discord.exe",
        "vs code": "Code.exe",
        "vscode": "Code.exe",
        "ftp": "filezilla.exe",
        "navigateur": "chrome.exe",  # Par défaut, supposons que Chrome est le navigateur
        "wamp": ["wampmanager.exe", "httpd.exe", "mysql.exe", "apache.exe"],
        "wampe": ["wampmanager.exe", "httpd.exe", "mysql.exe", "apache.exe"],
        "parsec": "parsecd.exe"
    }

    # Pour les sites web via navigateur, nous ne pouvons pas vraiment les "fermer"
    sites_web = ["google", "youtube", "facebook", "twitter"]

    # Séparer les noms d'applications s'il y en a plusieurs
    separateurs = [" et ", " est ", ",", " puis ", " + ", " ainsi que "]
    pattern = "|".join(map(re.escape, separateurs))
    # Diviser la commande pour extraire les noms d'applications
    apps = [a.strip() for a in re.split(pattern, nom_app)]
    apps_fermees = []

    for app in apps:
        app = app.lower().strip()
        try:
            if app in sites_web:
                # Pour les sites web, on peut seulement suggérer de fermer l'onglet
                apps_fermees.append(app)
                continue

            if app in applications:
                processus = applications[app]
                if isinstance(processus, str):
                    processus = [processus]

                ferme = False
                for nom in processus:
                    if os.name == 'nt':
                        cmd = ["taskkill", "/F", "/T", "/IM", nom]
                    else:
                        cmd = ["pkill", "-f", nom.replace(".exe", "")]
                    # Code retour 0 = au moins un processus a été fermé
                    if subprocess.run(cmd, capture_output=True).returncode == 0:
                        ferme = True
                if ferme:
                    apps_fermees.append(app)
        except Exception as e:
            print(f"Erreur lors de la fermeture de {app}: {e}")

    if apps_fermees:
        if len(apps_fermees) == 1:
            if apps_fermees[0] in sites_web:
                return f"Veuillez fermer manuellement l'onglet {apps_fermees[0]}"
            return f"J'ai fermé {apps_fermees[0]}"
        else:
            return f"J'ai fermé {', '.join(apps_fermees[:-1])} et {apps_fermees[-1]}"
    else:
        return "Je n'ai pas pu fermer les applications demandées"


def eteindre_pc(delai=30):
    """
    Éteint l'ordinateur après un délai spécifié.

    Args:
        delai (int): Délai en secondes avant l'extinction (par défaut: 30 secondes)

    Returns:
        str: Message de confirmation
    """
    try:
        # Commande d'extinction sous Windows
        subprocess.Popen(f"shutdown /s /t {delai}", shell=True)
        return f"D'accord, j'éteins l'ordinateur dans {delai} secondes. Dites 'annuler extinction' pour annuler."
    except Exception as e:
        return f"Je n'ai pas pu éteindre l'ordinateur. Erreur: {str(e)}"
