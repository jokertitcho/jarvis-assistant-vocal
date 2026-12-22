"""Compréhension des dates et des heures dites en français."""
import datetime
import re

JOURS = r"(?:lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche)"
MOIS = r"(?:janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre)"
# Toutes les façons de dire une date (de la plus précise à la plus simple)
DATE = (rf"(?:(?:{JOURS}\s+)?\d{{1,2}}\s+{MOIS}(?:\s+\d{{4}})?|\d{{1,2}}/\d{{1,2}}/\d{{4}}"
        rf"|après[-\s]demain|demain|aujourd'hui|{JOURS}(?:\s+prochain)?)")


def contient_mot(commande, mots):
    """Vrai si un des mots est présent en ENTIER ("jour" n'est pas trouvé dans "bonjour")"""
    return any(re.search(rf"(?<!\w){re.escape(mot)}(?!\w)", commande) for mot in mots)


def normaliser_commande(commande):
    """Uniformise les heures et les délais : "à 9 heures 30" devient "à 9h30" """
    c = commande.lower().strip().replace("’", "'")
    c = re.sub(r"\b1er\b", "1", c)
    c = re.sub(r"\bà midi\b", "à 12h", c)
    c = re.sub(r"\bà minuit\b", "à 0h", c)
    c = re.sub(r"\bà\s+(\d{1,2})\s*(?:heures?|h|:)(?:\s*(\d{2})(?!\d))?",
               lambda m: f"à {m.group(1)}h{m.group(2) or ''}", c)
    c = re.sub(r"\bdans une demi[-\s]heure\b", "dans 30 minutes", c)
    c = re.sub(r"\bdans un quart d'heure\b", "dans 15 minutes", c)
    c = re.sub(r"\bdans une? (minute|heure|jour)\b", r"dans 1 \1", c)
    return c


def parser_date_intelligente(date_str):
    """
    Parse une date de manière intelligente en gérant plusieurs formats
    """
    maintenant = datetime.datetime.now()
    date_str_lower = date_str.lower().strip()

    # Cas spéciaux
    if "aujourd'hui" in date_str_lower:
        return maintenant.date()
    # "après-demain" AVANT "demain", car "après-demain" contient "demain"
    elif "après-demain" in date_str_lower or "après demain" in date_str_lower:
        return (maintenant + datetime.timedelta(days=2)).date()
    elif "demain" in date_str_lower:
        return (maintenant + datetime.timedelta(days=1)).date()

    # Dictionnaire des jours de la semaine
    jours_semaine = {
        'lundi': 0, 'mardi': 1, 'mercredi': 2, 'jeudi': 3,
        'vendredi': 4, 'samedi': 5, 'dimanche': 6
    }

    # Dictionnaire des mois
    mois_dict = {
        'janvier': 1, 'février': 2, 'mars': 3, 'avril': 4,
        'mai': 5, 'juin': 6, 'juillet': 7, 'août': 8,
        'septembre': 9, 'octobre': 10, 'novembre': 11, 'décembre': 12
    }

    # Pattern pour "lundi 30 juin 2025"
    pattern_complet = r'(?:lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche)?\s*(\d{1,2})\s+(janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre)\s+(\d{4})'
    match = re.search(pattern_complet, date_str_lower)
    if match:
        jour = int(match.group(1))
        mois = mois_dict[match.group(2)]
        annee = int(match.group(3))
        try:
            return datetime.date(annee, mois, jour)
        except ValueError:
            pass

    # Pattern pour "30 juin 2025" (sans jour de la semaine)
    pattern_sans_jour = r'(\d{1,2})\s+(janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre)\s+(\d{4})'
    match = re.search(pattern_sans_jour, date_str_lower)
    if match:
        jour = int(match.group(1))
        mois = mois_dict[match.group(2)]
        annee = int(match.group(3))
        try:
            return datetime.date(annee, mois, jour)
        except ValueError:
            pass

    # Pattern pour "30 juin" (année actuelle implicite)
    pattern_mois_jour = r'(\d{1,2})\s+(janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre)'
    match = re.search(pattern_mois_jour, date_str_lower)
    if match:
        jour = int(match.group(1))
        mois = mois_dict[match.group(2)]
        annee = maintenant.year
        try:
            date_test = datetime.date(annee, mois, jour)
            # Si la date est passée cette année, prendre l'année prochaine
            if date_test < maintenant.date():
                annee += 1
            return datetime.date(annee, mois, jour)
        except ValueError:
            pass

    # Pattern pour "lundi prochain", "mardi prochain", etc.
    pattern_jour_prochain = r'(lundi|mardi|mercredi|jeudi|vendredi|samedi|dimanche)(?:\s+prochain)?'
    match = re.search(pattern_jour_prochain, date_str_lower)
    if match:
        jour_cible = jours_semaine[match.group(1)]
        jour_actuel = maintenant.weekday()
        jours_difference = (jour_cible - jour_actuel) % 7
        if jours_difference == 0:
            jours_difference = 7  # Si c'est le même jour, prendre la semaine prochaine
        return (maintenant + datetime.timedelta(days=jours_difference)).date()

    # Formats numériques standards
    formats = [
        "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%d %m %Y",
        "%d/%m/%y", "%d-%m-%y", "%d.%m.%y", "%d %m %y"
    ]

    for fmt in formats:
        try:
            return datetime.datetime.strptime(date_str, fmt).date()
        except ValueError:
            continue

    return None
