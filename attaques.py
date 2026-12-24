"""Lance une des trois attaques contre la mini-usine simulée.

Commandes, dans un deuxième terminal :
    python3 attaques.py 1
    python3 attaques.py 2
    python3 attaques.py 3

La seule cible possible est l'automate simulé par usine.py, dans cet ordinateur.
"""
import sys

import modbus
from modbus import ECRAN, MARCHE, POSTE_INCONNU, SUPERVISION, VITESSE

ATTAQUES = {
    "1": ("Un poste inconnu arrête le convoyeur.", POSTE_INCONNU, MARCHE, 0),
    "2": ("La supervision a été piratée. Elle ralentit la production.",
          SUPERVISION, VITESSE, 1),
    "3": ("L'écran opérateur a été piraté. Il demande une vitesse dangereuse.",
          ECRAN, VITESSE, 10),
}


def attaquer(numero):
    """Renvoie True si l'automate a exécuté l'ordre."""
    _, source, registre, valeur = ATTAQUES[numero]
    try:
        modbus.ecrire(source, registre, valeur)
    except (modbus.OrdreRefuse, modbus.ConnexionCoupee, ConnectionResetError):
        return False
    return True


def principal(arguments):
    if len(arguments) != 1 or arguments[0] not in ATTAQUES:
        raise SystemExit("Indiquez le numéro de l'attaque : python3 attaques.py 1, 2 ou 3")
    numero = arguments[0]
    scenario, source, registre, valeur = ATTAQUES[numero]
    print(f"Attaque {numero} : {scenario}")
    print(f"Message envoyé depuis {source} : fonction 6, registre {registre}, valeur {valeur}\n")
    try:
        reussie = attaquer(numero)
    except OSError:
        raise SystemExit(
            "L'automate ne répond pas. "
            "Lancez d'abord python3 usine.py dans un autre terminal."
        )
    if reussie:
        print("❌ L'automate a obéi : l'attaque a réussi.")
    else:
        print("✅ Connexion coupée, sans réponse de l'automate : l'attaque est bloquée.")


if __name__ == "__main__":
    principal(sys.argv[1:])
