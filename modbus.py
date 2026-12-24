"""Messages Modbus TCP échangés par les équipements de la mini-usine.

Les étudiants n'ont pas besoin de lire ni de modifier ce fichier.

Les messages sont de vrais messages Modbus TCP, mais la seule destination
possible est l'automate simulé par usine.py, dans cet ordinateur.
"""
import socket
import struct

AUTOMATE = "192.168.1.10"
ECRAN = "192.168.1.20"
SUPERVISION = "192.168.1.30"
POSTE_INCONNU = "192.168.1.66"
PORT_MODBUS = 5020  # Le port habituel, 502, demande des droits particuliers.

LIRE, ECRIRE = 3, 6  # Numéros de fonction définis par Modbus.
MARCHE, VITESSE, PIECES_BONNES, PIECES_TOMBEES = 1, 2, 3, 4

REFUS = {
    1: "cette fonction n'existe pas dans cet automate",
    2: "ce registre n'existe pas, ou il ne peut pas être modifié",
    3: "cette valeur n'est pas permise pour ce registre",
}


class OrdreRefuse(Exception):
    """L'automate a répondu par un refus Modbus."""


class ConnexionCoupee(ConnectionError):
    """La connexion a été fermée sans réponse, par exemple par le pare-feu."""


# --- Réseau simulé ----------------------------------------------------------
# Chaque équipement a sa propre adresse, à l'intérieur de cet ordinateur :
# 192.168.1.66 dans l'usine correspond à 127.0.0.66 ici.

def adresse_locale(adresse_usine):
    return "127.0.0." + adresse_usine.rsplit(".", 1)[1]


def adresse_usine(adresse_locale):
    return "192.168.1." + adresse_locale.rsplit(".", 1)[1]


# --- Messages Modbus TCP ----------------------------------------------------

def recevoir(connexion, taille):
    octets = b""
    while len(octets) < taille:
        morceau = connexion.recv(taille - len(octets))
        if not morceau:
            raise ConnexionCoupee("connexion fermée")
        octets += morceau
    return octets


def recevoir_message(connexion):
    """Renvoie (numéro d'échange, unité, contenu)."""
    numero, protocole, taille, unite = struct.unpack(">HHHB", recevoir(connexion, 7))
    if protocole != 0 or not 2 <= taille <= 254:
        raise ConnectionError("ce n'est pas un message Modbus")
    return numero, unite, recevoir(connexion, taille - 1)


def envoyer_message(connexion, numero, unite, contenu):
    entete = struct.pack(">HHHB", numero, 0, len(contenu) + 1, unite)
    connexion.sendall(entete + contenu)


def demander(source, fonction, registre, valeur):
    """Envoie une demande à l'automate depuis l'adresse source."""
    with socket.create_connection(
        (adresse_locale(AUTOMATE), PORT_MODBUS),
        timeout=3,
        source_address=(adresse_locale(source), 0),
    ) as connexion:
        envoyer_message(connexion, 1, 1, struct.pack(">BHH", fonction, registre, valeur))
        _, _, reponse = recevoir_message(connexion)
    if reponse[0] != fonction:
        raise OrdreRefuse(REFUS.get(reponse[1], "raison inconnue"))
    return reponse


def lire(source, premier=MARCHE, dernier=PIECES_TOMBEES):
    """Renvoie la valeur de chaque registre : {numéro: valeur}."""
    nombre = dernier - premier + 1
    reponse = demander(source, LIRE, premier, nombre)
    valeurs = struct.unpack(f">{nombre}H", reponse[2:])
    return dict(zip(range(premier, dernier + 1), valeurs))


def ecrire(source, registre, valeur):
    demander(source, ECRIRE, registre, valeur)
