"""Tests de bout en bout pour la CLI (commandes `cryptage ...`)."""

import random
from pathlib import Path

import pytest

from cryptage import cli, code_mot, pseudo_aleatoire, rsa

EXEMPLE_BMP = Path(__file__).resolve().parent.parent / "examples" / "colline_verdoyante.bmp"


class TestCli:
    def test_factoriser(self, capsys):
        assert cli.main(["factoriser", "600851475143"]) == 0
        out = capsys.readouterr().out
        assert "71 x 839 x 1471 x 6857" in out

    def test_code_mot(self, capsys):
        assert cli.main(["code-mot", "Bonjour le monde"]) == 0
        out = capsys.readouterr().out
        assert "Codé" in out
        assert "BONJOUR LE MONDE" in out

    def test_decode_mot(self, capsys):
        chiffre = code_mot.coder("Bonjour", rng=random.Random(1))
        assert cli.main(["decode-mot", chiffre]) == 0
        assert "BONJOUR" in capsys.readouterr().out

    def test_inverser(self, capsys):
        assert cli.main(["inverser", "ABC"]) == 0
        out = capsys.readouterr().out
        assert "Décodé" in out

    def test_crypter_decrypter(self, capsys):
        assert cli.main(["crypter", "Message secret", "--clef", "motdepasse"]) == 0
        assert "Crypté" in capsys.readouterr().out
        assert cli.main(["decrypter", "Message secret", "--clef", "motdepasse"]) == 0
        assert "Décrypté" in capsys.readouterr().out

    def test_eratosthene(self, capsys):
        assert cli.main(["eratosthene", "100"]) == 0
        assert "25 nombres premiers" in capsys.readouterr().out

    def test_eratosthene_vers_fichier(self, tmp_path, capsys):
        sortie = tmp_path / "premiers.txt"
        assert cli.main(["eratosthene", "50", "--fichier", str(sortie)]) == 0
        capsys.readouterr()
        assert "15 nombres premiers" in sortie.read_text(encoding="utf-8")

    def test_rsa_aller_retour(self, capsys):
        cles = rsa.generer_cles(borne_inf_pq=1000, borne_sup_pq=9999, taille_min_d=0,
                                rng=random.Random(3))
        assert cli.main(["rsa-gen", "--min", "1000", "--max", "9999"]) == 0
        capsys.readouterr()
        chiffre = rsa.crypter("ABC", cles.e, cles.n)
        assert cli.main(["rsa-crypter", "ABC", "--e", str(cles.e), "--n", str(cles.n)]) == 0
        assert chiffre in capsys.readouterr().out
        assert cli.main(["rsa-decrypter", chiffre, "--d", str(cles.d), "--n", str(cles.n)]) == 0
        assert "'ABC'" in capsys.readouterr().out

    def test_stegano_avec_l_image_d_exemple(self, tmp_path, capsys):
        assert EXEMPLE_BMP.exists(), "examples/colline_verdoyante.bmp doit exister"
        sortie = tmp_path / "sortie.bmp"
        assert cli.main(["stegano-cacher", str(EXEMPLE_BMP), "message caché",
                         "-o", str(sortie)]) == 0
        capsys.readouterr()
        assert cli.main(["stegano-extraire", str(sortie)]) == 0
        assert "message caché" in capsys.readouterr().out

    def test_grands_nombres(self, capsys):
        assert cli.main(["grands-nombres"]) == 0
        assert "1000 chiffres" in capsys.readouterr().out

    def test_casser_code_mot(self, capsys):
        chiffre = code_mot.coder("Bonjour le monde", rng=random.Random(5))
        assert cli.main(["casser-code-mot", chiffre]) == 0
        assert "BONJOUR LE MONDE" in capsys.readouterr().out

    def test_casser_pseudo(self, capsys):
        chiffre = pseudo_aleatoire.coder("Bonjour le monde", 4242)
        assert cli.main(["casser-pseudo", chiffre, "--clair-connu", "Bonj",
                         "--max-seed", "10000"]) == 0
        out = capsys.readouterr().out
        assert "4242" in out
        assert "Bonjour le monde" in out

    def test_casser_pseudo_non_trouve(self, capsys):
        chiffre = pseudo_aleatoire.coder("ABC", 999_999)
        assert cli.main(["casser-pseudo", chiffre, "--clair-connu", "ABC",
                         "--max-seed", "100"]) == 1
        capsys.readouterr()

    def test_casser_rsa(self, capsys):
        assert cli.main(["casser-rsa", "5175199+7458805+1760677+",
                         "--e", "90388981", "--n", "9776201"]) == 0
        out = capsys.readouterr().out
        assert "D = 6036445" in out
        assert "'ABC'" in out

    @pytest.mark.parametrize("commande", [
        ["factoriser", "not-a-number"],
        ["eratosthene", "not-a-number"],
    ])
    def test_entier_invalide(self, commande):
        with pytest.raises(SystemExit):
            cli.main(commande)
