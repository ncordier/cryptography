# 9. Attaques — casser les chiffrements du TPE

> Module ajouté dans le portage Python : pas d'équivalent dans le projet VB6.
> Il montre pourquoi aucun des algorithmes précédents n'est sûr en pratique.

Tous les chiffrements présentés dans ce projet sont cassables à partir des
seules informations publiques. Ce module regroupe trois attaques concrètes.

## Module Python

`cryptage.attaques` — trois fonctions :

- `casser_code_mot(texte)` : retrouve le clair du code par mot
- `casser_pseudo_aleatoire(texte_chiffre, clair_connu, max_seed=16777214)` :
  force brute sur la graine, retourne `(graine, clair)` ou `None`
- `casser_rsa(texte_chiffre, e, n)` : factorise N, retrouve D, retourne `(d, clair)`

## 1. Le code par mot fuite sa propre clef

Dans le code par mot (2.rtf), le premier caractère de chaque mot codé
indique le décalage (A=1 … Z=26) et le dernier indique la position de la
lettre leurre. La « clef » est donc écrite en clair dans le message :
un attaquant n'a besoin d'aucun secret pour décoder.

```bash
cryptage code-mot "Bonjour le monde"
cryptage casser-code-mot "BDJQPLQWTC XSJCB DQOSRHIC"
# → Cassé (sans clef) : BONJOUR LE MONDE
```

Sans cette fuite, l'attaque classique reste l'analyse de fréquence des
lettres, qui casse n'importe quel chiffre de César.

## 2. Le pseudo-aléatoire a un espace de graines trop petit

La clef ne sert qu'à initialiser le générateur : en VB6,
`MakeClef = Int(Rnd * 16777214) + 1`, donc la graine tient sur 24 bits.
Le portage dérive la graine de `sha256(clef)`, mais elle reste dans le
même intervalle [1, 16777214]. Avec quelques caractères de texte clair
connus (par exemple « Bonjour » en début de message), on teste chaque
graine : environ 16,7 millions d'essais, quelques dizaines de secondes
en Python — et la graine trouvée déchiffre tout le message.

```bash
cryptage crypter "Bonjour le monde" --clef "motdepasse"
cryptage casser-pseudo "…" --clair-connu "Bonj"
# → Graine retrouvée par force brute : 7676379
# → Message clair : 'Bonjour le monde'
```

(La graine 7676379 est celle de `sha256("motdepasse")` ; `--max-seed`
permet de limiter la recherche pour un essai rapide.)

## 3. RSA à petit module se factorise

Avec les bornes du portage (P, Q < 100 000), N < 10^10 et sa factorisation
par essais successifs jusqu'à sqrt(N) est instantanée. Connaissant P et Q,
on retrouve phi = (P-1)(Q-1) puis la clef privée D = E^-1 mod phi.
À partir de la seule clef publique (E, N), tout le message est déchiffré.

```bash
cryptage rsa-crypter "ABC" --e 90388981 --n 9776201
# → 5175199+7458805+1760677+
cryptage casser-rsa "5175199+7458805+1760677+" --e 90388981 --n 9776201
# → N factorisé (1009 x 9689) → clef privée retrouvée : D = 6036445
# → Message clair : 'ABC'
```

Un vrai RSA utilise des premiers de 2048 bits : N a alors ~4096 bits et
sa factorisation est hors de portée. Le chiffrement octet par octet
reste toutefois une substitution simple, comme le notait déjà le texte
original.

## Et la stéganographie ?

Elle ne chiffre rien : `stegano-extraire` lit les bits de poids faible
sans aucune clef. Le message disparaît à la moindre recompression de
l'image (JPEG, PNG optimisé), ce qui détruit aussi la preuve.

## Conclusion

Ces attaques ne sont pas des failles d'implémentation : ce sont des
limites intrinsèques des algorithmes eux-mêmes. Pour un usage réel, il
faudrait un chiffrement symétrique éprouvé (AES), un RSA moderne avec de
grands premiers, un échange de clefs (Diffie-Hellman), et des fonctions
de hachage cryptographiques — jamais de générateur pseudo-aléatoire fait
maison.
