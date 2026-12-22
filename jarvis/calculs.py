"""Calculs et pourcentages, sans eval()."""
import ast
import operator
import re

from .conversions import convertir_unites

OPERATEURS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.Pow: operator.pow,
    ast.USub: operator.neg, ast.UAdd: operator.pos
}


def repondre_question(question):
    """
    Fonction de calcul mathématique améliorée avec conversions et pourcentages
    """
    # 1. D'ABORD, ESSAYER LES CONVERSIONS D'UNITÉS
    resultat_conversion = convertir_unites(question)
    if resultat_conversion:
        return resultat_conversion

    # 2. ENSUITE, VÉRIFIER SI C'EST UN CALCUL DE POURCENTAGE
    def calculer_pourcentage(question):
        """
        Gère spécifiquement les calculs de pourcentages
        """
        question_lower = question.lower()

        # Pattern pour "enlève/retire X% à/de Y" (ex: "enlève 10% à 35")
        pattern_enleve = r'(?:enlève|enleve|retire|ôte|ote|soustrait)\s+(\d+(?:[.,]\d+)?)\s*%\s*(?:à|a|de)\s+(\d+(?:[.,]\d+)?)'
        match_enleve = re.search(pattern_enleve, question_lower)

        # Pattern pour "ajoute X% à/de Y" (ex: "ajoute 20% à 50")
        pattern_ajoute = r'(?:ajoute|rajoute|additionne)\s*(\d+(?:[.,]\d+)?)\s*%\s*(?:à|de)\s*(\d+(?:[.,]\d+)?)'
        match_ajoute = re.search(pattern_ajoute, question_lower)

        # Pattern pour "combien font X% de Y" ou "quel est X% de Y"
        pattern_combien = r'(?:combien font?|quel(?:le)? est?)\s*(\d+(?:[.,]\d+)?)\s*%\s*de\s*(\d+(?:[.,]\d+)?)'
        match_combien = re.search(pattern_combien, question_lower)

        # Pattern pour "X% de Y" (ex: "15% de 23") - seulement si aucun autre pattern n'a matché
        pattern_pourcent_de = r'(\d+(?:[.,]\d+)?)\s*%\s*de\s*(\d+(?:[.,]\d+)?)'
        match_pourcent_de = None
        if not match_enleve and not match_ajoute and not match_combien:
            match_pourcent_de = re.search(pattern_pourcent_de, question_lower)

        try:
            if match_enleve:
                # Enlever un pourcentage
                pourcentage = float(match_enleve.group(1).replace(',', '.'))
                nombre = float(match_enleve.group(2).replace(',', '.'))
                montant_a_enlever = (pourcentage / 100) * nombre
                resultat = nombre - montant_a_enlever

                # Formater les résultats
                if montant_a_enlever == int(montant_a_enlever):
                    montant_a_enlever = int(montant_a_enlever)
                else:
                    montant_a_enlever = round(montant_a_enlever, 2)

                if resultat == int(resultat):
                    resultat = int(resultat)
                else:
                    resultat = round(resultat, 2)

                return f"Si j'enlève {pourcentage}% à {nombre}, cela fait {resultat}. J'ai enlevé {montant_a_enlever}"

            elif match_ajoute:
                # Ajouter un pourcentage
                pourcentage = float(match_ajoute.group(1).replace(',', '.'))
                nombre = float(match_ajoute.group(2).replace(',', '.'))
                montant_a_ajouter = (pourcentage / 100) * nombre
                resultat = nombre + montant_a_ajouter

                # Formater les résultats
                if montant_a_ajouter == int(montant_a_ajouter):
                    montant_a_ajouter = int(montant_a_ajouter)
                else:
                    montant_a_ajouter = round(montant_a_ajouter, 2)

                if resultat == int(resultat):
                    resultat = int(resultat)
                else:
                    resultat = round(resultat, 2)

                return f"Si j'ajoute {pourcentage}% à {nombre}, cela fait {resultat}. J'ai ajouté {montant_a_ajouter}"

            elif match_combien:
                # Variante de "combien font X% de Y"
                pourcentage = float(match_combien.group(1).replace(',', '.'))
                nombre = float(match_combien.group(2).replace(',', '.'))
                resultat = (pourcentage / 100) * nombre

                if resultat == int(resultat):
                    resultat = int(resultat)
                else:
                    resultat = round(resultat, 2)

                return f"{pourcentage}% de {nombre} font {resultat}"

            elif match_pourcent_de:
                # Calcul simple : X% de Y
                pourcentage = float(match_pourcent_de.group(1).replace(',', '.'))
                nombre = float(match_pourcent_de.group(2).replace(',', '.'))
                resultat = (pourcentage / 100) * nombre

                # Formater le résultat
                if resultat == int(resultat):
                    resultat = int(resultat)
                else:
                    resultat = round(resultat, 2)

                return f"{pourcentage}% de {nombre} font {resultat}"

            else:
                return None

        except Exception as e:
            print(f"Erreur lors du calcul de pourcentage: {e}")
            return None

    # Vérifier si c'est un calcul de pourcentage
    if '%' in question:
        resultat_pourcentage = calculer_pourcentage(question)
        if resultat_pourcentage:
            return resultat_pourcentage

    # 3. ENFIN, FAIRE LES CALCULS MATHÉMATIQUES NORMAUX
    return calculer(question)


def _evaluer(noeud):
    """Calcule uniquement des nombres et + - * / ** (contrairement à eval, qui exécute tout)"""
    if isinstance(noeud, ast.Expression):
        return _evaluer(noeud.body)
    if isinstance(noeud, ast.Constant) and isinstance(noeud.value, (int, float)):
        return noeud.value
    if isinstance(noeud, ast.UnaryOp) and type(noeud.op) in OPERATEURS:
        return OPERATEURS[type(noeud.op)](_evaluer(noeud.operand))
    if isinstance(noeud, ast.BinOp) and type(noeud.op) in OPERATEURS:
        gauche, droite = _evaluer(noeud.left), _evaluer(noeud.right)
        if isinstance(noeud.op, ast.Pow) and (abs(gauche) > 10000 or abs(droite) > 50):
            raise ValueError("nombre trop grand")
        return OPERATEURS[type(noeud.op)](gauche, droite)
    raise ValueError("expression non autorisée")


def calculer(question):
    """Retourne le résultat d'un calcul, ou None si la phrase n'en contient pas"""
    q = question.lower()
    for mots, symbole in [
        (r"\bmultipliée? par\b|\bfois\b|×|(?<=[\d\s])x(?=[\d\s])", "*"),
        (r"\bdivisée? par\b|÷", "/"), (r"\bplus\b", "+"), (r"\bmoins\b", "-"),
        (r"\bpuissance\b", "**"), (r"\bau carré\b", "**2"),
    ]:
        q = re.sub(mots, symbole, q)
    q = re.sub(r"(?<=\d),(?=\d)", ".", q)       # 2,5 -> 2.5
    q = re.sub(r"(?<=\d)\s(?=\d{3}\b)", "", q)  # 1 500 -> 1500

    # Garder seulement la partie calcul de la phrase
    match = re.search(r"[\d(-][\d+\-*/().\s]*[\d)]", q)
    if not match or not re.search(r"\d\)*\s*[+\-*/]", match.group()):
        return None
    try:
        resultat = _evaluer(ast.parse(match.group().strip(), mode="eval"))
        resultat = round(resultat, 2)
        if resultat == int(resultat):
            resultat = int(resultat)
        return f"Le résultat est {resultat}"
    except ZeroDivisionError:
        return "On ne peut pas diviser par zéro."
    except Exception as e:
        print(f"Erreur de calcul: {e}")
        return "Je n'ai pas réussi à faire ce calcul."
