"""Services en ligne : météo et recherche Google."""
import re
import webbrowser
from urllib.parse import quote_plus

import requests

from .config import CLE_OPENWEATHER, VILLE_PAR_DEFAUT


def extraire_ville(commande):
    """Trouve la ville dans "quel temps fait-il à saint-médard demain" """
    match = re.search(r"(?<!\w)(?:à|pour|dans|sur|de)\s+(.+)$", commande)
    if match:
        ville = re.sub(r"\b(?:aujourd'hui|demain|maintenant|ce soir|ce matin)\b", "", match.group(1)).strip()
        if ville:
            return ville
    return VILLE_PAR_DEFAUT


def obtenir_meteo(ville=VILLE_PAR_DEFAUT):
    """
    Obtient les informations météorologiques pour une ville donnée.

    Args:
        ville (str): Nom de la ville dont on veut connaître la météo.

    Returns:
        str: Message décrivant la météo actuelle.
    """
    if not CLE_OPENWEATHER:
        return "La météo n'est pas configurée. Ajoutez votre clé OpenWeather dans config.json."

    base_url = "https://api.openweathermap.org/data/2.5/weather"

    params = {
        'q': ville,
        'appid': CLE_OPENWEATHER,
        'units': 'metric',  # Pour avoir les températures en Celsius
        'lang': 'fr'        # Pour avoir les descriptions en français
    }

    try:
        # Effectuer la requête API
        response = requests.get(base_url, params=params, timeout=10)
        data = response.json()

        # Si la requête a réussi
        if response.status_code == 200:
            # Extraire les informations pertinentes
            temperature = data['main']['temp']
            ressenti = data['main']['feels_like']
            description = data['weather'][0]['description']
            humidite = data['main']['humidity']

            # Construire le message de réponse
            message = (f"À {ville.split(',')[0]}, il fait actuellement {temperature:.1f} degrés Celsius. "
                      f"La température ressentie est de {ressenti:.1f} degrés. "
                      f"Les conditions sont : {description}, avec une humidité de {humidite}%.")

            return message
        else:
            # En cas d'erreur dans la requête
            return f"Je n'ai pas pu obtenir la météo pour {ville}. Erreur : {data['message']}"

    except (requests.RequestException, KeyError, ValueError) as e:
        # Pas de str(e) ici : le message de requests contient l'adresse, donc la clé
        print(f"Erreur météo : {type(e).__name__}")
        return "Je n'ai pas pu joindre le service météo."


def rechercher_sur_internet(requete):
    """
    Effectue une recherche sur Google et ouvre les résultats dans le navigateur.
    Retourne un message de confirmation.
    """
    url = f"https://www.google.com/search?q={quote_plus(requete)}"
    webbrowser.open(url)
    return f"Voici les résultats pour {requete}"
