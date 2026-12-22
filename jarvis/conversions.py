"""Conversions d'unités, de températures et de monnaies."""
import re


def convertir_unites(commande):
    """
    Convertit entre différentes unités (poids, distance, température, monnaie, etc.)
    """
    # Dictionnaires de conversion
    conversions = {
        # POIDS
        "poids": {
            "kg_lb": 2.20462,  # kilogrammes vers livres
            "lb_kg": 0.453592,  # livres vers kilogrammes
            "kg_g": 1000,  # kilogrammes vers grammes
            "g_kg": 0.001,  # grammes vers kilogrammes
            "kg_oz": 35.274,  # kilogrammes vers onces
            "oz_kg": 0.0283495,  # onces vers kilogrammes
            "t_kg": 1000,  # tonnes vers kilogrammes
            "kg_t": 0.001,  # kilogrammes vers tonnes
        },

        # DISTANCE
        "distance": {
            "km_mi": 0.621371,  # kilomètres vers miles
            "mi_km": 1.60934,  # miles vers kilomètres
            "m_ft": 3.28084,  # mètres vers pieds
            "ft_m": 0.3048,  # pieds vers mètres
            "cm_in": 0.393701,  # centimètres vers pouces
            "in_cm": 2.54,  # pouces vers centimètres
            "m_yd": 1.09361,  # mètres vers yards
            "yd_m": 0.9144,  # yards vers mètres
            "km_m": 1000,  # kilomètres vers mètres
            "m_km": 0.001,  # mètres vers kilomètres
        },

        # TEMPÉRATURE
        "temperature": {
            # Les températures nécessitent des formules spéciales
        },

        # VOLUME
        "volume": {
            "l_gal": 0.264172,  # litres vers gallons (US)
            "gal_l": 3.78541,  # gallons vers litres
            "ml_oz": 0.033814,  # millilitres vers onces liquides
            "oz_ml": 29.5735,  # onces liquides vers millilitres
            "l_ml": 1000,  # litres vers millilitres
            "ml_l": 0.001,  # millilitres vers litres
        },

        # PRESSION
        "pression": {
            "pa_psi": 0.000145038,  # pascal vers psi
            "psi_pa": 6894.76,  # psi vers pascal
            "bar_psi": 14.5038,  # bar vers psi
            "psi_bar": 0.0689476,  # psi vers bar
            "pa_bar": 0.00001,  # pascal vers bar
            "bar_pa": 100000,  # bar vers pascal
            "atm_pa": 101325,  # atmosphère vers pascal
            "pa_atm": 0.00000986923,  # pascal vers atmosphère
            "atm_psi": 14.6959,  # atmosphère vers psi
            "psi_atm": 0.068046,  # psi vers atmosphère
            "kpa_psi": 0.145038,  # kilopascal vers psi
            "psi_kpa": 6.89476,  # psi vers kilopascal
            "pa_mmhg": 0.00750062,  # pascal vers millimètres de mercure
            "mmhg_pa": 133.322,  # millimètres de mercure vers pascal
        },

        # FORCE
        "force": {
            "n_lbf": 0.224809,  # newton vers livre-force
            "lbf_n": 4.44822,  # livre-force vers newton
            "n_kgf": 0.101972,  # newton vers kilogramme-force
            "kgf_n": 9.80665,  # kilogramme-force vers newton
            "kn_n": 1000,  # kilonewton vers newton
            "n_kn": 0.001,  # newton vers kilonewton
            "n_dyn": 100000,  # newton vers dyne
            "dyn_n": 0.00001,  # dyne vers newton
            # Conversion masse vers force (avec gravité terrestre)
            "kg_n": 9.80665,  # kilogramme vers newton (poids sur Terre)
            "n_kg": 0.101972,  # newton vers kilogramme (masse équivalente)
        },

        # ÉNERGIE
        "energie": {
            "j_cal": 0.239006,  # joule vers calorie
            "cal_j": 4.184,  # calorie vers joule
            "j_kwh": 0.000000277778,  # joule vers kilowatt-heure
            "kwh_j": 3600000,  # kilowatt-heure vers joule
            "j_ev": 6.242e+18,  # joule vers électron-volt
            "ev_j": 1.602e-19,  # électron-volt vers joule
            "kj_kcal": 0.239006,  # kilojoule vers kilocalorie
            "kcal_kj": 4.184,  # kilocalorie vers kilojoule
        },

        # PUISSANCE
        "puissance": {
            "w_hp": 0.00134102,  # watt vers cheval-vapeur (HP)
            "hp_w": 745.7,  # cheval-vapeur vers watt
            "kw_hp": 1.34102,  # kilowatt vers cheval-vapeur
            "hp_kw": 0.7457,  # cheval-vapeur vers kilowatt
            "w_cv": 0.00135962,  # watt vers cheval-vapeur métrique
            "cv_w": 735.499,  # cheval-vapeur métrique vers watt
        },

        # MONNAIE (taux fixes et approximatifs)
        "monnaie": {
            "eur_usd": 1.08,  # euros vers dollars US
            "usd_eur": 0.93,  # dollars US vers euros
            "eur_gbp": 0.86,  # euros vers livres sterling
            "gbp_eur": 1.16,  # livres sterling vers euros
            "eur_cad": 1.47,  # euros vers dollars canadiens
            "cad_eur": 0.68,  # dollars canadiens vers euros
            "eur_chf": 0.98,  # euros vers francs suisses
            "chf_eur": 1.02,  # francs suisses vers euros
            "eur_jpy": 157.50,  # euros vers yen japonais
            "jpy_eur": 0.0063,  # yen japonais vers euros
        }
    }

    # Dictionnaire des noms d'unités et leurs variantes
    unites_noms = {
        # Poids
        "kilogramme": ["kilogramme", "kilogrammes", "kg", "kilo", "kilos"],
        "livre": ["livre", "livres", "lb", "lbs", "pound", "pounds"],
        "gramme": ["gramme", "grammes", "g", "gr"],
        "once": ["once", "onces", "oz"],
        "tonne": ["tonne", "tonnes", "t"],

        # Distance
        "kilometre": ["kilomètre", "kilomètres", "km"],
        "mile": ["mile", "miles", "mi"],
        "metre": ["mètre", "mètres", "m"],
        "pied": ["pied", "pieds", "ft", "feet", "foot"],
        "centimetre": ["centimètre", "centimètres", "cm"],
        "pouce": ["pouce", "pouces", "in", "inch", "inches"],
        "yard": ["yard", "yards", "yd"],

        # Volume
        "litre": ["litre", "litres", "l"],
        "gallon": ["gallon", "gallons", "gal"],
        "millilitre": ["millilitre", "millilitres", "ml"],
        "once_liquide": ["once liquide", "onces liquides", "fl oz", "floz"],

        # Pression
        "pascal": ["pascal", "pascals", "pa"],
        "psi": ["psi", "livre par pouce carré", "livres par pouce carré"],
        "bar": ["bar", "bars"],
        "atmosphere": ["atmosphère", "atmosphères", "atm"],
        "kilopascal": ["kilopascal", "kilopascals", "kpa"],
        "mmhg": ["mmhg", "millimètre de mercure", "millimètres de mercure"],

        # Force
        "newton": ["newton", "newtons", "n"],
        "livre_force": ["livre-force", "livres-force", "lbf"],
        "kilogramme_force": ["kilogramme-force", "kilogrammes-force", "kgf"],
        "kilonewton": ["kilonewton", "kilonewtons", "kn"],
        "dyne": ["dyne", "dynes", "dyn"],

        # Énergie
        "joule": ["joule", "joules", "j"],
        "calorie": ["calorie", "calories", "cal"],
        "kilowattheure": ["kilowatt-heure", "kilowatt-heures", "kwh"],
        "electronvolt": ["électron-volt", "électron-volts", "ev"],
        "kilojoule": ["kilojoule", "kilojoules", "kj"],
        "kilocalorie": ["kilocalorie", "kilocalories", "kcal"],

        # Puissance
        "watt": ["watt", "watts", "w"],
        "cheval_vapeur": ["cheval-vapeur", "chevaux-vapeur", "hp", "chevaux"],
        "kilowatt": ["kilowatt", "kilowatts", "kw"],
        "cheval_vapeur_metrique": ["cheval-vapeur métrique", "chevaux-vapeur métriques", "cv"],

        # Monnaie
        "euro": ["euro", "euros", "eur", "€"],
        "dollar": ["dollar", "dollars", "usd", "$"],
        "livre_sterling": ["livre sterling", "livres sterling", "gbp", "£"],
        "dollar_canadien": ["dollar canadien", "dollars canadiens", "cad"],
        "franc_suisse": ["franc suisse", "francs suisses", "chf"],
        "yen": ["yen", "yens", "jpy", "¥"],

        # Température
        "celsius": ["celsius", "degré celsius", "degrés celsius", "°c", "c"],
        "fahrenheit": ["fahrenheit", "degré fahrenheit", "degrés fahrenheit", "°f", "f"],
        "kelvin": ["kelvin", "k"]
    }

    def normaliser_unite(unite_texte):
        """Trouve l'unité normalisée à partir du texte"""
        unite_texte = unite_texte.lower().strip()
        for unite_norm, variantes in unites_noms.items():
            if unite_texte in variantes:
                return unite_norm
        return None

    def convertir_temperature(valeur, de_unite, vers_unite):
        """Conversion spéciale pour les températures"""
        if de_unite == "celsius" and vers_unite == "fahrenheit":
            return (valeur * 9/5) + 32
        elif de_unite == "fahrenheit" and vers_unite == "celsius":
            return (valeur - 32) * 5/9
        elif de_unite == "celsius" and vers_unite == "kelvin":
            return valeur + 273.15
        elif de_unite == "kelvin" and vers_unite == "celsius":
            return valeur - 273.15
        elif de_unite == "fahrenheit" and vers_unite == "kelvin":
            return (valeur - 32) * 5/9 + 273.15
        elif de_unite == "kelvin" and vers_unite == "fahrenheit":
            return (valeur - 273.15) * 9/5 + 32
        return None

    # Patterns pour détecter les conversions
    patterns = [
        # "convertis 10 kg en livres"
        r'(?:convertis?|transforme?)\s+(\d+(?:[.,]\d+)?)\s+(\w+|€|\$|£)\s+en\s+(\w+|€|\$|£)',
        # "10 kg en livres"
        r'(\d+(?:[.,]\d+)?)\s+(\w+|€|\$|£)\s+en\s+(\w+|€|\$|£)',
        # "combien font 10 kg en livres"
        r'combien\s+font?\s+(\d+(?:[.,]\d+)?)\s+(\w+|€|\$|£)\s+en\s+(\w+|€|\$|£)',
        # "10 kilogrammes vers livres"
        r'(\d+(?:[.,]\d+)?)\s+(\w+|€|\$|£)\s+vers\s+(\w+|€|\$|£)',
        # "10 euros en dollars"
        r'(\d+(?:[.,]\d+)?)\s+(euros?|€)\s+en\s+(dollars?|\$)',
        # "quelle est la conversion de 10 kg en lb"
        r'(?:quelle?\s+est?\s+)?la\s+conversion\s+de\s+(\d+(?:[.,]\d+)?)\s+(\w+|€|\$|£)\s+en\s+(\w+|€|\$|£)'
    ]

    commande_lower = re.sub(r"degrés?\s+(?=celsius|fahrenheit)", "", commande.lower())

    # Essayer chaque pattern
    for pattern in patterns:
        match = re.search(pattern, commande_lower)
        if match:
            try:
                # Extraire les valeurs
                valeur = float(match.group(1).replace(',', '.'))
                unite_de = normaliser_unite(match.group(2))
                unite_vers = normaliser_unite(match.group(3))

                if not unite_de or not unite_vers:
                    continue

                # Cas spécial pour les températures
                if unite_de in ["celsius", "fahrenheit", "kelvin"] and unite_vers in ["celsius", "fahrenheit", "kelvin"]:
                    resultat = convertir_temperature(valeur, unite_de, unite_vers)
                    if resultat is not None:
                        if resultat == int(resultat):
                            resultat = int(resultat)
                        else:
                            resultat = round(resultat, 2)
                        return f"{valeur} {match.group(2)} équivalent à {resultat} {match.group(3)}"

                # Chercher le facteur de conversion
                cle_conversion = None
                facteur = None

                # Mapper les unités aux types de conversion
                unite_map = {
                    # Poids
                    "kilogramme": "kg", "livre": "lb", "gramme": "g", "once": "oz", "tonne": "t",
                    # Distance
                    "kilometre": "km", "mile": "mi", "metre": "m", "pied": "ft",
                    "centimetre": "cm", "pouce": "in", "yard": "yd",
                    # Volume
                    "litre": "l", "gallon": "gal", "millilitre": "ml", "once_liquide": "oz",
                    # Pression
                    "pascal": "pa", "psi": "psi", "bar": "bar", "atmosphere": "atm",
                    "kilopascal": "kpa", "mmhg": "mmhg",
                    # Force
                    "newton": "n", "livre_force": "lbf", "kilogramme_force": "kgf",
                    "kilonewton": "kn", "dyne": "dyn",
                    # Énergie
                    "joule": "j", "calorie": "cal", "kilowattheure": "kwh",
                    "electronvolt": "ev", "kilojoule": "kj", "kilocalorie": "kcal",
                    # Puissance
                    "watt": "w", "cheval_vapeur": "hp", "kilowatt": "kw",
                    "cheval_vapeur_metrique": "cv",
                    # Monnaie
                    "euro": "eur", "dollar": "usd", "livre_sterling": "gbp",
                    "dollar_canadien": "cad", "franc_suisse": "chf", "yen": "jpy"
                }

                if unite_de in unite_map and unite_vers in unite_map:
                    unite_de_code = unite_map[unite_de]
                    unite_vers_code = unite_map[unite_vers]
                    cle_conversion = f"{unite_de_code}_{unite_vers_code}"

                    # Chercher dans toutes les catégories
                    for categorie, conversions_cat in conversions.items():
                        if cle_conversion in conversions_cat:
                            facteur = conversions_cat[cle_conversion]
                            break

                if facteur:
                    resultat = valeur * facteur

                    # Formater le résultat
                    if resultat == int(resultat):
                        resultat = int(resultat)
                    else:
                        resultat = round(resultat, 2)

                    # Message personnalisé selon le type
                    if unite_de in ["euro", "dollar", "livre_sterling", "dollar_canadien", "franc_suisse", "yen"]:
                        return f"{valeur} {match.group(2)} valent environ {resultat} {match.group(3)}"
                    elif (unite_de == "kilogramme" and unite_vers == "newton") or (unite_de == "newton" and unite_vers == "kilogramme"):
                        # Cas spécial pour la conversion masse/force
                        if unite_de == "kilogramme":
                            return f"Une masse de {valeur} {match.group(2)} a un poids de {resultat} {match.group(3)} sur Terre (avec g = 9.81 m/s²)"
                        else:
                            return f"Une force de {valeur} {match.group(2)} correspond à une masse de {resultat} {match.group(3)} sur Terre"
                    else:
                        return f"{valeur} {match.group(2)} équivalent à {resultat} {match.group(3)}"

            except Exception as e:
                print(f"Erreur lors de la conversion: {e}")
                continue

    return None
