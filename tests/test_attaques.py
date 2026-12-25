"""Tests pour le module attaques (ajout du portage Python)."""

import random

import pytest
from cryptage import attaques, code_mot, pseudo_aleatoire, rsa


class TestCasserCodeMot:
    def test_recupere_le_clair_sans_clef(self):
        rng = random.Random(42)
        chiffre = code_mot.coder("Le chat dort sur le tapis", rng=rng)
        assert attaques.casser_code_mot(chiffre) == "LE CHAT DORT SUR LE TAPIS"

    def test_texte_vide(self):
        assert attaques.casser_code_mot("") == "ERREUR"


class TestCasserPseudoAleatoire:
    def test_trouve_la_graine_et_le_clair(self):
        msg = "Bonjour le monde"
        chiffre = pseudo_aleatoire.coder(msg, 4242)
        resultat = attaques.casser_pseudo_aleatoire(chiffre, "Bonj", max_seed=10_000)
        assert resultat is not None
        seed, clair = resultat
        assert seed == 4242
        assert clair == msg

    def test_aucune_graine_hors_plage(self):
        chiffre = pseudo_aleatoire.coder("ABC", 999_999)
        assert attaques.casser_pseudo_aleatoire(chiffre, "ABC", max_seed=1_000) is None

    def test_texte_ou_clair_connu_vide(self):
        assert attaques.casser_pseudo_aleatoire("", "A") is None
        assert attaques.casser_pseudo_aleatoire("ABC", "") is None

    def test_clair_connu_plus_long_que_texte_chiffre(self):
        chiffre = pseudo_aleatoire.coder("A", 42)
        assert attaques.casser_pseudo_aleatoire(
            chiffre, "AEXTRA", max_seed=100
        ) is None

    def test_fonctionne_aussi_avec_une_clef_texte(self):
        # La graine dérivée de SHA-256 reste dans [1, 16777214] : la force
        # brute retrouve la graine, puis le décodage fonctionne.
        # ("cee" a une petite graine dérivée, 2045, pour garder le test rapide)
        msg = "Message secret"
        chiffre = pseudo_aleatoire.coder(msg, "cee")
        seed = pseudo_aleatoire.make_clef("cee")
        assert seed == 2045
        resultat = attaques.casser_pseudo_aleatoire(chiffre, "Mess", max_seed=3_000)
        assert resultat is not None
        assert resultat == (seed, msg)


class TestCasserRsa:
    def test_recupere_la_clef_privee_et_le_clair(self):
        cles = rsa.generer_cles(borne_inf_pq=1000, borne_sup_pq=9999, taille_min_d=0,
                                rng=random.Random(7))
        chiffre = rsa.crypter("ABC", cles.e, cles.n)
        d, clair = attaques.casser_rsa(chiffre, cles.e, cles.n)
        assert d == cles.d
        assert clair == "ABC"

    def test_exemple_de_la_doc(self):
        # Exemple de docs/6-rsa.md : N = 9776201 = 1009 x 9689
        d, clair = attaques.casser_rsa("5175199+7458805+1760677+", 90388981, 9776201)
        assert d == 6036445
        assert clair == "ABC"

    def test_erreur_si_n_non_semi_premier(self):
        with pytest.raises(ValueError, match="deux premiers distincts"):
            attaques.casser_rsa("65+", 3, 97)  # 97 est premier
