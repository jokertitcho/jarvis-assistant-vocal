# Jarvis, assistant vocal en français

Jarvis est un assistant vocal pour Windows, écrit en Python. On dit « Jarvis », il répond « Oui monsieur ? », puis il exécute la commande demandée à voix haute.

## Ce qu'il sait faire

| Domaine | Exemple de phrase |
|---|---|
| Rappels | « rappelle-moi demain à 9h de prendre rendez-vous » |
| Agenda | « ajoute dentiste après-demain à 14h30 dans mon agenda » |
| Journal personnel | « ajoute belle journée dans mon journal » |
| Applications | « ouvre la calculatrice », « ferme chrome » |
| Volume | « mets le volume à 30 », « coupe le son » |
| Météo | « quel temps fait-il à Lyon » |
| Calculs | « combien font 12 fois 3 », « 15% de 200 » |
| Conversions | « convertis 10 kg en livres » |
| Recherche Google | « cherche recette de crêpes » |
| Dictée | « écris », puis le texte à taper dans la fenêtre active |
| Ordinateur | « éteins le PC », « annule l'extinction » |

Au démarrage, Jarvis annonce aussi les événements du jour, ceux du lendemain et les rappels proches.

## Installation

Il faut Windows, Python 3 (testé avec la version 3.13), un micro et une connexion internet.

```powershell
git clone https://github.com/jokertitcho/jarvis-assistant-vocal.git
cd jarvis-assistant-vocal
py -m pip install -r requirements.txt
Copy-Item config.exemple.json config.json
py -m jarvis
```

Dans `config.json`, on indique :

- `cle_openweather` : une clé [OpenWeather](https://openweathermap.org/api), utile seulement pour la météo. La variable d'environnement `OPENWEATHER_API_KEY` fonctionne aussi.
- `ville_par_defaut` : la ville utilisée quand la phrase n'en contient pas.
- `applications` : les programmes à ajouter à la liste, avec leur chemin.

## Organisation du code

```text
jarvis/
  __main__.py     boucle principale : attendre le nom, écouter, exécuter
  commandes.py    relie la phrase entendue à la bonne action
  voix.py         synthèse vocale, micro et dictée
  dates.py        compréhension des dates et des heures en français
  rappels.py      création et annonce des rappels
  agenda.py       événements et résumé du jour
  calculs.py      calculs et pourcentages
  conversions.py  unités, températures et monnaies
  systeme.py      volume, applications, extinction
  internet.py     météo et recherche
  stockage.py     lecture et écriture des fichiers JSON
  config.py       réglages
tests/            tests automatiques
```

## Quelques choix techniques

- **Un seul thread parle.** La voix de Windows supporte mal que plusieurs threads parlent en même temps. Les phrases passent donc par une file d'attente et sont dites une par une.
- **Pas de `eval()` pour les calculs.** L'expression est analysée avec le module `ast`, et seuls les nombres et les opérations prévues sont acceptés.
- **Un verrou protège les rappels.** La boucle principale et le thread qui surveille l'heure modifient le même fichier.
- **Les secrets restent hors du code.** La clé météo et les données personnelles sont dans des fichiers ignorés par Git.

## Tests

Les tests n'utilisent ni le micro ni les haut-parleurs :

```powershell
py -m unittest
```

## Limites connues

- La reconnaissance vocale utilise le service en ligne de Google : le son capté par le micro lui est envoyé pour être transcrit.
- Les taux de change sont fixes et approximatifs.
- Le réglage du volume et l'extinction ne fonctionnent que sous Windows.
