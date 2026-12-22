"""Tout ce qui touche au son : parler, écouter le micro, dicter."""
import os
import queue
import re
import threading
import time

import numpy as np
import pyautogui
import pyperclip
import pyttsx3
import speech_recognition as sr

file_parole = queue.Queue()  # Phrases à prononcer, dites une par une
voix_francaise_id = None
seuil_micro = 300  # Volume à dépasser pour être entendu (réglé au démarrage)


def _boucle_parole():
    """
    Seul endroit du programme qui utilise pyttsx3.
    Windows (SAPI) supporte mal que plusieurs threads parlent : les autres
    déposent leur phrase dans file_parole, et ce thread les dit une par une.
    """
    voix_windows = None
    if os.name == 'nt':
        try:
            # Voix de Windows en direct : plus fiable que pyttsx3 dans un thread
            import comtypes
            import comtypes.client
            comtypes.CoInitialize()
            voix_windows = comtypes.client.CreateObject("SAPI.SpVoice")
            voix = voix_windows.GetVoices()
            for i in range(voix.Count):
                if "french" in voix.Item(i).GetDescription().lower():
                    voix_windows.Voice = voix.Item(i)
                    break
        except Exception as e:
            print(f"Voix Windows directe indisponible, j'utilise pyttsx3: {e}")

    while True:
        texte, termine = file_parole.get()
        try:
            if voix_windows is not None:
                voix_windows.Speak(texte)  # Attend la fin de la phrase
                continue
            # Nouveau moteur à chaque phrase : évite que pyttsx3 devienne muet après la 1re
            moteur = pyttsx3.init()
            if voix_francaise_id:
                moteur.setProperty('voice', voix_francaise_id)
            moteur.setProperty('rate', 180)  # Plus petit = plus lent
            moteur.say(texte)
            moteur.runAndWait()
            moteur.stop()
            del moteur
        except Exception as e:
            print(f"Erreur lors de la synthèse vocale: {e}")
        finally:
            termine.set()


def initialiser_voix():
    """Choisit une voix française puis démarre le thread qui parle."""
    global voix_francaise_id
    print("Préparation de la voix...")
    moteur = pyttsx3.init()
    for v in moteur.getProperty("voices"):
        print(f"Voix disponible : {v.name}")
        # "Hortense" a un identifiant en "FR-FR" et un nom en "French"
        infos = f"{v.id} {v.name}".lower()
        if voix_francaise_id is None and any(m in infos for m in ("french", "fr-fr", "fr_fr", "français")):
            voix_francaise_id = v.id
            print(">>> Voix française sélectionnée <<<")
    del moteur

    thread = threading.Thread(target=_boucle_parole, daemon=True)
    thread.start()
    return thread


def parler(moteur, texte):
    """
    Fait prononcer du texte et attend la fin, pour que le micro n'entende pas Jarvis.
    (moteur est gardé pour ne pas changer tous les appels, il ne sert plus)
    """
    if not texte:
        return
    print(f"Assistant: {texte}")
    # Enlever les emojis, sinon la voix essaie de les lire
    texte_oral = re.sub(r"[\u2190-\u2bff\ufe0f\U0001F000-\U0001FAFF]", "", str(texte))
    termine = threading.Event()
    file_parole.put((texte_oral, termine))
    # Si la voix se bloque, on continue quand même au lieu de rester figé
    if not termine.wait(timeout=10 + len(texte_oral) / 8):
        print("⚠️ La voix est bloquée : je continue sans attendre.")


def niveau_sonore(audio):
    """Volume moyen d'un enregistrement (0 = silence total)"""
    son = np.frombuffer(audio.get_raw_data(convert_width=2), dtype=np.int16)
    return int(np.sqrt(np.mean(son.astype(np.float64) ** 2))) if len(son) else 0


def regler_seuil_micro():
    """Mesure le bruit de la pièce UNE fois, au démarrage"""
    global seuil_micro
    print("🎤 Réglage du micro, silence 2 secondes...")
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        bruit = niveau_sonore(recognizer.record(source, duration=2))
    # Entre 60 et 600 : même si on parle pendant le réglage, Jarvis reste capable d'entendre
    seuil_micro = min(max(int(bruit * 1.8), 60), 600)
    print(f"Bruit de la pièce: {bruit} | seuil: {seuil_micro}")
    if bruit == 0:
        print("⚠️ Le micro n'envoie AUCUN son : il est coupé, ou bloqué par Windows.")


def ecouter_nom():
    """
    Écoute uniquement pour détecter le nom de l'assistant.
    """
    recognizer = sr.Recognizer()
    recognizer.energy_threshold = seuil_micro
    # Seuil fixe : en automatique, il peut monter trop haut et Jarvis devient sourd
    recognizer.dynamic_energy_threshold = False

    try:
        with sr.Microphone() as source:
            print("🎤 En attente du nom Jarvis...")
            try:
                audio = recognizer.listen(source, timeout=5, phrase_time_limit=3)
            except sr.WaitTimeoutError:
                # Rien entendu : on affiche ce que le micro reçoit, pour comprendre
                niveau = niveau_sonore(recognizer.record(source, duration=1))
                print(f"⏰ Rien entendu | niveau du micro: {niveau} | il faut dépasser: {seuil_micro}")
                return ""

        print(f"🔊 Analyse de l'audio... (niveau: {niveau_sonore(audio)})")
        texte = recognizer.recognize_google(audio, language='fr-FR').lower()
        print(f"✅ Détecté: {texte}")
        return texte

    except sr.UnknownValueError:
        print("❓ Pas de reconnaissance")
        return ""
    except Exception as e:
        print(f"❌ Erreur: {type(e).__name__} {e}")
        time.sleep(1)
        return ""


def ecouter_commande():
    """
    Écoute une commande. Retourne "" si rien n'est compris, "__timeout__" si personne ne parle.
    """
    recognizer = sr.Recognizer()
    recognizer.energy_threshold = seuil_micro
    recognizer.dynamic_energy_threshold = False
    recognizer.pause_threshold = 1.5   # Plus de temps entre les mots
    recognizer.non_speaking_duration = 0.8  # Plus de temps de silence pour terminer

    with sr.Microphone() as source:
        try:
            print("Parlez maintenant...")
            # Ajuster le timeout et la durée d'écoute
            audio = recognizer.listen(source, timeout=5, phrase_time_limit=10)

            print("🧠 Analyse de votre commande...")

            # Reconnaissance avec gestion d'erreur
            try:
                commande = recognizer.recognize_google(
                    audio,
                    language='fr-FR',
                    show_all=False
                )
                print(f"✅ Commande comprise : '{commande}'")
                return commande.lower().strip()

            except sr.UnknownValueError:
                print("❌ Reconnaissance échouée")
                return ""

        except sr.WaitTimeoutError:
            print("⏰ Timeout - pas de parole détectée")
            return "__timeout__"
        except Exception as e:
            print(f"❌ Erreur technique : {e}")
            return f"__error__:{str(e)}"


def ecrire_texte(texte):
    """
    Écrit le texte dicté en utilisant directement pyperclip.

    Args:
        texte (str): Le texte à écrire

    Returns:
        str: Message de confirmation
    """
    try:
        print(f"🖊 Texte reçu pour écriture : '{texte}'")

        if not texte.strip():
            return "Aucun texte détecté à écrire."

        try:
            pyperclip.copy(texte)
            print("✓ Texte copié dans le presse-papier via pyperclip")
        except Exception as e:
            print(f"⚠️ Erreur lors de la copie dans le presse-papier : {str(e)}")
            return f"Je n'ai pas pu copier le texte dans le presse-papier. Erreur : {str(e)}"

        # Attendre un moment pour s'assurer que le presse-papier est prêt
        time.sleep(0.5)

        # Simuler un clic pour activer la fenêtre puis simuler Ctrl+V
        try:
            # Cliquer pour activer la fenêtre
            pyautogui.click()
            time.sleep(0.5)
            # Coller le texte
            pyautogui.hotkey('ctrl', 'v')
            print("✓ CTRL+V simulé via pyautogui")
        except Exception as e:
            print(f"⚠️ Impossible d'utiliser pyautogui : {str(e)}")
            print("Veuillez appuyer sur Ctrl+V pour coller le texte manuellement")
            return "J'ai copié le texte dans le presse-papier. Veuillez appuyer sur Ctrl+V pour le coller."

        return "J'ai écrit le texte que vous m'avez dicté."

    except Exception as e:
        print(f"❌ Erreur générale : {str(e)}")
        return f"Je n'ai pas pu écrire le texte. Erreur : {str(e)}"


def dicter_texte(moteur):
    """
    Écoute l'utilisateur et écrit ce qu'il dicte.
    """
    recognizer = sr.Recognizer()
    recognizer.energy_threshold = 250
    recognizer.dynamic_energy_threshold = True
    recognizer.pause_threshold = 0.8  # Plus de temps entre les mots
    recognizer.phrase_threshold = 0.3
    recognizer.non_speaking_duration = 0.3  # Durée de silence qui indique la fin de la parole
    parler(moteur, "Je vous écoute.")

    with sr.Microphone() as source:

        try:
            print("🎤 Écoute en cours...")
            # Ajustement du recognizer pour la détection des pauses
            recognizer.pause_threshold = 2.0  # Durée de silence (en secondes) considérée comme fin de phrase
            recognizer.operation_timeout = None  # Pas de timeout pour l'opération complète
            audio = recognizer.listen(source, timeout=None, phrase_time_limit=None)
            print("✓ Écoute terminée, traitement en cours...")
            texte = recognizer.recognize_google(audio, language='fr-FR')
            print(f"🗣 Texte dicté reconnu : '{texte}'")

            if texte.strip():
                return ecrire_texte(texte)  # Écrire uniquement si du texte a été reconnu
            else:
                return "Je n'ai pas entendu de texte valide."

        except sr.UnknownValueError:
            return "Je n'ai pas compris ce que vous avez dit."
        except sr.RequestError:
            return "Erreur de connexion à la reconnaissance vocale."
        except Exception as e:
            print(f"❌ Erreur dans dicter_texte : {str(e)}")  # Afficher l'erreur
            return f"Erreur inattendue : {str(e)}"
