"""Attaques contre les chiffrements du TPE — pourquoi aucun n'est sûr.

Module ajouté dans le portage Python (pas d'équivalent VB6) : il montre
concrètement comment retrouver un message clair à partir des seules
informations publiques, sans connaître la clef.

Trois attaques :
  - code par mot        : la « clef » est écrite en clair dans le message
  - pseudo-aléatoire    : l'espace des graines est limité à 2^24, force brute
                          avec quelques caractères de clair connus
  - RSA à petit module  : N se factorise en quelques essais, ce qui
                          redonne la clef privée D
"""

from __future__ import annotations

import random

from . import code_mot, factorisation, pseudo_aleatoire, rsa

# Espace des graines du générateur pseudo-aléatoire (6.rtf) :
# MakeClef = Int(Rnd * 16777214) + 1, donc graine ∈ [1, 16777214]
GRAINE_MAX = 16_777_214


def casser_code_mot(texte: str) -> str:
    """Retrouve le clair du code par mot sans aucune clef.

    La structure du mot codé fuite tout : le premier caractère est le
    décalage (A=1 … Z=26) et le dernier indique la position de la lettre
    leurre. Un attaquant n'a besoin d'aucun secret, il lui suffit de
    lire le message. (Sans cette fuite, l'analyse de fréquence des
    lettres reste l'attaque classique contre un César.)
    """
    return code_mot.decoder(texte)


def casser_pseudo_aleatoire(
    texte_chiffre: str,
    clair_connu: str,
    max_seed: int = GRAINE_MAX,
) -> tuple[int, str] | None:
    """Casse le chiffrement pseudo-aléatoire par force brute sur la graine.

    `clair_connu` est un début de message attendu (texte clair connu,
    « crib »). On teste chaque graine dans [1, max_seed] : seules celles
    dont le début de séquence redonne `clair_connu` sont retenues.
    Retourne (graine, texte clair) ou None si rien n'est trouvé.
    """
    if not texte_chiffre or not clair_connu:
        return None
    if len(clair_connu) > len(texte_chiffre):
        return None
    cible = [ord(c) for c in clair_connu]
    c0 = ord(texte_chiffre[0])
    for seed in range(1, max_seed + 1):
        rng = random.Random(seed)
        add = rng.randint(0, 254)
        if (c0 - add) % 256 != cible[0]:
            continue
        ok = True
        for i in range(1, min(len(cible), len(texte_chiffre))):
            a = rng.randint(0, 254)
            if (ord(texte_chiffre[i]) - a) % 256 != cible[i]:
                ok = False
                break
        if not ok:
            continue
        return seed, pseudo_aleatoire.decoder(texte_chiffre, seed)
    return None


def casser_rsa(texte_chiffre: str, e: int, n: int) -> tuple[int, str]:
    """Casse un RSA à petit module à partir de la seule clef publique (E, N).

    N se factorise par essais successifs jusqu'à sqrt(N) — instantané
    pour N < 10^10. Avec P et Q, on calcule phi = (P-1)(Q-1) puis
    D = E^-1 mod phi : la clef privée est retrouvée.
    Retourne (d, texte clair).
    """
    facteurs = factorisation.factoriser(n)
    premiers = [p for p, exp in facteurs.items() if exp == 1]
    if len(facteurs) != 2 or len(premiers) != 2:
        raise ValueError(
            f"N={n} doit être le produit de deux premiers distincts "
            f"(trouvé : {factorisation.factoriser_str(n)})"
        )
    p, q = premiers
    phi = (p - 1) * (q - 1)
    d = rsa._euler(e, phi)
    return d, rsa.decrypter(texte_chiffre, d, n)
