"""Tests sans micro ni haut-parleur : python -m unittest"""
import datetime
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from jarvis import agenda, commandes, internet, rappels
from jarvis.calculs import calculer, repondre_question
from jarvis.conversions import convertir_unites
from jarvis.dates import contient_mot, normaliser_commande, parser_date_intelligente
from jarvis.stockage import charger_donnees


class TestDates(unittest.TestCase):
    def test_mot_entier(self):
        self.assertTrue(contient_mot("quel jour sommes-nous", ["jour"]))
        self.assertFalse(contient_mot("bonjour", ["jour"]))

    def test_heures_uniformisees(self):
        self.assertEqual(normaliser_commande("à 9 heures 30"), "à 9h30")
        self.assertEqual(normaliser_commande("dans une demi-heure"), "dans 30 minutes")

    def test_apres_demain_n_est_pas_demain(self):
        aujourd_hui = datetime.date.today()
        self.assertEqual(parser_date_intelligente("demain"), aujourd_hui + datetime.timedelta(days=1))
        self.assertEqual(parser_date_intelligente("après-demain"), aujourd_hui + datetime.timedelta(days=2))

    def test_date_complete_et_date_impossible(self):
        self.assertEqual(parser_date_intelligente("lundi 30 juin 2025"), datetime.date(2025, 6, 30))
        self.assertEqual(parser_date_intelligente("30/06/2025"), datetime.date(2025, 6, 30))
        self.assertIsNone(parser_date_intelligente("n'importe quoi"))


class TestCalculs(unittest.TestCase):
    def test_operations(self):
        self.assertEqual(calculer("combien font 12 fois 3"), "Le résultat est 36")
        self.assertEqual(calculer("2,5 plus 1"), "Le résultat est 3.5")

    def test_division_par_zero(self):
        self.assertEqual(calculer("5 divisé par 0"), "On ne peut pas diviser par zéro.")

    def test_phrase_sans_calcul(self):
        self.assertIsNone(calculer("raconte-moi une blague"))

    def test_pourcentage(self):
        self.assertIn("20", repondre_question("20% de 100"))

    def test_conversions(self):
        self.assertIn("22.05", convertir_unites("convertis 10 kg en livres"))
        self.assertIn("212", convertir_unites("100 degrés celsius en fahrenheit"))


class TestAvecDonnees(unittest.TestCase):
    """Chaque test écrit dans un dossier temporaire et capture ce que Jarvis dirait."""

    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        d = Path(dossier.name)
        self.rappels, self.agenda, self.journal = d / "rappels.json", d / "agenda.json", d / "journal.json"
        self.paroles = []
        dire = lambda moteur, texte: self.paroles.append(texte)
        for cible, valeur in [
            ((rappels, "RAPPELS_FILE"), self.rappels), ((agenda, "RAPPELS_FILE"), self.rappels),
            ((commandes, "RAPPELS_FILE"), self.rappels), ((agenda, "AGENDA_FILE"), self.agenda),
            ((commandes, "AGENDA_FILE"), self.agenda), ((commandes, "JOURNAL_FILE"), self.journal),
            ((commandes, "parler"), dire), ((rappels, "parler"), dire),
        ]:
            p = patch.object(*cible, valeur)
            p.start()
            self.addCleanup(p.stop)

    def dire(self, commande):
        return commandes.traiter_commande(None, commande)

    def test_analyse_rappel(self):
        texte, date = rappels.analyser_commande_rappel("rappelle-moi demain à 9 heures de prendre rendez-vous")
        self.assertEqual(texte, "prendre rendez-vous")
        self.assertEqual((date.date(), date.hour), (datetime.date.today() + datetime.timedelta(days=1), 9))

    def test_heure_de_rappel_impossible(self):
        self.assertEqual(rappels.analyser_commande_rappel("rappelle-moi à 27h de dormir"), (None, None))

    def test_creer_puis_supprimer_un_rappel(self):
        self.dire("rappelle-moi dans 30 minutes de sortir le chien")
        info, = charger_donnees(self.rappels).values()
        self.assertEqual((info["texte"], info["statut"]), ("sortir le chien", "actif"))
        self.dire("supprime tous les rappels")
        info, = charger_donnees(self.rappels).values()
        self.assertEqual(info["statut"], "annulé")

    def test_agenda_cree_aussi_des_rappels(self):
        self.dire("ajoute dentiste après-demain à 14h30 dans mon agenda")
        (evenement,), = charger_donnees(self.agenda).values()
        self.assertEqual((evenement["description"], evenement["heure"]), ("dentiste", "14:30"))
        self.assertEqual(len(charger_donnees(self.rappels)), 3)

    def test_vider_l_agenda(self):
        self.dire("supprime mon agenda")
        self.assertEqual(charger_donnees(self.agenda), {})
        self.assertIn("supprimés", self.paroles[-1])

    def test_journal(self):
        self.dire("ajoute belle journée dans mon journal")
        entree, = charger_donnees(self.journal).values()
        self.assertEqual(entree["texte"], "belle journée")

    def test_au_revoir_arrete_jarvis(self):
        self.assertFalse(self.dire("au revoir"))

    def test_commande_vide_ne_l_arrete_pas(self):
        self.assertTrue(self.dire(""))

    def test_arrete_chrome_ferme_chrome_et_pas_jarvis(self):
        with patch.object(commandes, "fermer_application", return_value="ok") as fermer:
            self.assertTrue(self.dire("arrête chrome"))
        fermer.assert_called_once_with("chrome")

    def test_ouvrir_une_application(self):
        with patch.object(commandes, "ouvrir_application", return_value="ok") as ouvrir:
            self.dire("ouvre la calculatrice")
        ouvrir.assert_called_once_with("la calculatrice")


class TestMeteo(unittest.TestCase):
    def test_ville(self):
        self.assertEqual(internet.extraire_ville("quel temps fait-il à lyon demain"), "lyon")

    def test_sans_cle(self):
        with patch.object(internet, "CLE_OPENWEATHER", ""), patch.object(internet.requests, "get") as get:
            self.assertIn("pas configurée", internet.obtenir_meteo("Lyon"))
        get.assert_not_called()

    def test_la_cle_n_est_jamais_dite(self):
        erreur = internet.requests.ConnectionError("https://exemple?appid=SECRET")
        with patch.object(internet, "CLE_OPENWEATHER", "SECRET"), \
                patch.object(internet.requests, "get", side_effect=erreur):
            self.assertNotIn("SECRET", internet.obtenir_meteo("Lyon"))


if __name__ == "__main__":
    unittest.main()
