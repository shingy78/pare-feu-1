"""Pare-feu de la mini-usine : lit regles.txt et trie les messages Modbus.

Les étudiants n'ont pas besoin de lire ni de modifier ce fichier.

Le principe est « tout est interdit par défaut » : un message passe seulement
si une règle l'autorise.
"""
import configparser
import re
import struct
from dataclasses import dataclass
from pathlib import Path

from modbus import ECRIRE, LIRE

DOSSIER = Path(__file__).parent
FICHIER_REGLES = DOSSIER / "regles.txt"
FICHIER_REGLAGES = DOSSIER / "reglages.ini"


class RegleIncorrecte(ValueError):
    """Une ligne de regles.txt ne peut pas être comprise."""


@dataclass(frozen=True)
class Message:
    """Un message Modbus, tel que le pare-feu le voit."""
    source: str
    fonction: int
    registres: range
    valeur: int | None = None

    @classmethod
    def decoder(cls, source, contenu):
        """Renvoie None si le message n'est ni une lecture ni une écriture."""
        if len(contenu) != 5 or contenu[0] not in (LIRE, ECRIRE):
            return None
        fonction, registre, nombre = struct.unpack(">BHH", contenu)
        if fonction == LIRE:
            return cls(source, fonction, range(registre, registre + nombre))
        return cls(source, fonction, range(registre, registre + 1), nombre)


@dataclass(frozen=True)
class Regle:
    source: str
    fonction: int
    registres: range
    valeurs: range | None = None  # None : toutes les valeurs sont permises.

    def concerne(self, message, registre):
        return (
            message.source == self.source
            and message.fonction == self.fonction
            and registre in self.registres
            and (self.valeurs is None or message.valeur in self.valeurs)
        )


# --- Lecture du fichier de règles -------------------------------------------

def lire_intervalle(texte, nom):
    trouve = re.fullmatch(r"(\d{1,5})(?:-(\d{1,5}))?", texte, re.ASCII)
    if not trouve:
        raise RegleIncorrecte(
            f"« {texte} » n'est pas correct pour {nom}. "
            "Écrivez un nombre (8) ou un intervalle sans espace (10-20)."
        )
    debut = int(trouve[1])
    fin = int(trouve[2] or debut)
    if debut > fin:
        raise RegleIncorrecte(f"l'intervalle « {texte} » est à l'envers.")
    return range(debut, fin + 1)


def lire_regle(ligne):
    mots = ligne.split()
    if mots[0].lower() != "autoriser":
        raise RegleIncorrecte("une règle commence par le mot « autoriser ».")
    if "-" in mots:
        raise RegleIncorrecte("écrivez les intervalles sans espace, par exemple 10-20.")
    if len(mots) not in (6, 8):
        raise RegleIncorrecte(
            "il manque un mot, ou il y en a un de trop. "
            "Comparez avec les modèles en haut du fichier."
        )
    adresse = mots[1]
    trouve = re.fullmatch(r"192\.168\.1\.(\d{1,3})", adresse, re.ASCII)
    if not trouve or not 1 <= int(trouve[1]) <= 254:
        raise RegleIncorrecte(
            f"« {adresse} » n'est pas une adresse de l'usine (192.168.1.…)."
        )
    noms = [mot.lower().rstrip("s") for mot in mots[2::2]]
    if noms != ["fonction", "registre", "valeur"][:len(noms)]:
        raise RegleIncorrecte(
            "l'ordre attendu est : fonction, puis registre, puis valeur."
        )
    if mots[3] not in (str(LIRE), str(ECRIRE)):
        raise RegleIncorrecte("la fonction est 3 (lire) ou 6 (écrire).")
    fonction = int(mots[3])
    registres = lire_intervalle(mots[5], "le registre")
    valeurs = None
    if len(mots) == 8:
        if fonction == LIRE:
            raise RegleIncorrecte("une lecture (fonction 3) n'a pas de valeur.")
        valeurs = lire_intervalle(mots[7], "la valeur")
    return Regle(f"192.168.1.{int(trouve[1])}", fonction, registres, valeurs)


def lire_regles(texte):
    regles = []
    for numero, ligne in enumerate(texte.splitlines(), start=1):
        ligne = ligne.partition("#")[0].strip()
        if not ligne:
            continue
        try:
            regles.append(lire_regle(ligne))
        except RegleIncorrecte as erreur:
            raise RegleIncorrecte(f"regles.txt, ligne {numero} : {erreur}") from None
    return regles


def lire_activation(texte):
    config = configparser.ConfigParser(interpolation=None)
    try:
        config.read_string(texte)
        reponse = config["reseau"]["pare_feu"].strip().lower()
    except (KeyError, configparser.Error):
        reponse = ""
    if reponse not in ("oui", "non"):
        raise RegleIncorrecte(
            "reglages.ini : la ligne pare_feu doit contenir « oui » ou « non »."
        )
    return reponse == "oui"


# --- Pare-feu ---------------------------------------------------------------

class PareFeu:
    """Relit les fichiers à chaque message.

    Si un fichier contient une erreur, les derniers réglages corrects restent
    en place et l'erreur est affichée.
    """

    def __init__(self):
        self.actif = True   # Tant que rien de correct n'a été lu, tout est bloqué.
        self.regles = []
        self.erreur = ""

    def relire(self):
        try:
            actif = lire_activation(FICHIER_REGLAGES.read_text(encoding="utf-8"))
            regles = lire_regles(FICHIER_REGLES.read_text(encoding="utf-8"))
        except RegleIncorrecte as erreur:
            self.erreur = str(erreur)
        except (OSError, UnicodeDecodeError):
            self.erreur = "regles.txt ou reglages.ini est introuvable ou illisible."
        else:
            self.actif, self.regles, self.erreur = actif, regles, ""

    def laisse_passer(self, message):
        """Le message passe si chacun de ses registres est autorisé."""
        self.relire()
        if not self.actif:
            return True
        if message is None or not message.registres:
            return False
        return all(
            any(regle.concerne(message, registre) for regle in self.regles)
            for registre in message.registres
        )
