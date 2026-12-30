"""Stéganographie — cacher un texte dans une image BMP 24 bits.

Portage fidèle de 15.txt / 14.rtf : on cache 2 bits par octet de pixel
dans les 2 bits de poids faible (LSB). La modification est invisible
à l'œil nu mais disparaît si l'image est recompressée.

Format des données cachées :
  - 4 octets (32 bits) = longueur du message en octets (UTF-8)
  - N octets = message encodé en UTF-8
Chaque octet est découpé en 4 groupes de 2 bits, stockés dans les
2 LSB de 4 octets de pixel consécutifs (B, G, R, B, …).
"""

from __future__ import annotations

import struct
from collections.abc import Iterator
from itertools import islice

BITS_PAR_OCTET_PIXEL = 2  # 2 LSB utilisés par octet de pixel
GROUPES_PAR_OCTET = 4     # 8 bits / 2 = 4 groupes de 2 bits


def _lire_bmp(chemin: str) -> tuple[bytearray, int, int, int, int]:
    """Lit un BMP 24 bits non compressé.

    Retourne (data, offset_pixels, largeur, hauteur, stride).
    """
    with open(chemin, "rb") as f:
        data = bytearray(f.read())
    if data[:2] != b"BM":
        raise ValueError("Fichier BMP invalide (marqueur 'BM' absent).")
    if len(data) < 54:
        raise ValueError("Fichier BMP invalide (en-tête tronqué).")
    dib_size = struct.unpack_from("<I", data, 14)[0]
    if dib_size < 40 or len(data) < 14 + dib_size:
        raise ValueError("Fichier BMP invalide (en-tête DIB non supporté ou tronqué).")
    offset = struct.unpack_from("<I", data, 10)[0]
    largeur = struct.unpack_from("<i", data, 18)[0]
    hauteur = struct.unpack_from("<i", data, 22)[0]
    bpp = struct.unpack_from("<H", data, 28)[0]
    compression = struct.unpack_from("<I", data, 30)[0]
    if bpp != 24:
        raise ValueError(f"Seuls les BMP 24 bits sont supportés (trouvé {bpp} bits).")
    if compression != 0:
        raise ValueError("Seuls les BMP non compressés sont supportés.")
    if largeur <= 0 or hauteur == 0:
        raise ValueError("Les dimensions du BMP sont invalides.")
    if offset < 14 + dib_size or offset > len(data):
        raise ValueError("Le décalage des pixels du BMP est invalide.")
    ligne = largeur * 3
    padding = (4 - (ligne % 4)) % 4
    stride = ligne + padding
    if stride * abs(hauteur) > len(data) - offset:
        raise ValueError("Fichier BMP invalide (données de pixels tronquées).")
    return data, offset, largeur, hauteur, stride


def _iterer_positions_pixels(
    offset: int, largeur: int, hauteur: int, stride: int
) -> Iterator[int]:
    """Itère sur les positions d'octets de pixels (B, G, R) dans l'ordre BMP."""
    h_abs = abs(hauteur)
    for row in range(h_abs):
        y = row if hauteur > 0 else h_abs - 1 - row
        row_start = offset + y * stride
        for col in range(largeur):
            for c in range(3):
                yield row_start + col * 3 + c


def _octet_vers_groupes2(octet: int) -> list[int]:
    """Découpe un octet en 4 groupes de 2 bits (MSB d'abord)."""
    return [(octet >> 6) & 3, (octet >> 4) & 3, (octet >> 2) & 3, octet & 3]


def _groupes2_vers_octet(groupes: list[int]) -> int:
    """Reconstitue un octet à partir de 4 groupes de 2 bits."""
    return (groupes[0] << 6) | (groupes[1] << 4) | (groupes[2] << 2) | groupes[3]


def cacher(chemin_image: str, message: str, chemin_sortie: str) -> int:
    """Cache `message` dans l'image BMP et écrit le résultat.

    Retourne le nombre d'octets de pixels utilisés.
    """
    data, offset, largeur, hauteur, stride = _lire_bmp(chemin_image)
    msg_bytes = message.encode("utf-8")
    payload = struct.pack("<I", len(msg_bytes)) + msg_bytes

    # Convertir le payload en séquence de groupes de 2 bits
    groupes: list[int] = []
    for byte in payload:
        groupes.extend(_octet_vers_groupes2(byte))

    capacite = largeur * abs(hauteur) * 3
    if len(groupes) > capacite:
        raise ValueError(
            f"Message trop long : {len(groupes)} groupes de 2 bits nécessaires, "
            f"mais seulement {capacite} octets de pixels disponibles."
        )

    positions = _iterer_positions_pixels(offset, largeur, hauteur, stride)
    for pos, groupe in zip(positions, groupes):
        data[pos] = (data[pos] & 0xFC) | (groupe & 0x03)

    with open(chemin_sortie, "wb") as f:
        f.write(data)
    return len(groupes)


def _lire_groupes(data: bytearray, positions: Iterator[int], nombre: int) -> list[int]:
    return [data[pos] & 0x03 for pos in islice(positions, nombre)]


def extraire(chemin_image: str) -> str:
    """Extrait le message caché dans l'image BMP."""
    data, offset, largeur, hauteur, stride = _lire_bmp(chemin_image)
    positions = _iterer_positions_pixels(offset, largeur, hauteur, stride)
    groupes = _lire_groupes(data, positions, 16)
    if len(groupes) < 16:
        return ""

    longueur = 0
    for i in range(0, 16, GROUPES_PAR_OCTET):
        longueur |= _groupes2_vers_octet(groupes[i:i + GROUPES_PAR_OCTET]) << (8 * (i // 4))

    if longueur == 0 or longueur > 100_000_000:
        return ""

    nombre_groupes = longueur * GROUPES_PAR_OCTET
    msg_groupes = _lire_groupes(data, positions, nombre_groupes)
    if len(msg_groupes) < nombre_groupes:
        return ""

    octets = [
        _groupes2_vers_octet(msg_groupes[i:i + GROUPES_PAR_OCTET])
        for i in range(0, len(msg_groupes), GROUPES_PAR_OCTET)
    ]
    return bytes(octets).decode("utf-8", errors="replace")
