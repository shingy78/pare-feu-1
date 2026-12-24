"""Vérifie que les attaques sont bloquées et que l'usine produit toujours.

Lancement, dans un deuxième terminal : python3 verifier.py
GitHub lance aussi ce programme à chaque « git push ».

Le programme démarre sa propre mini-usine, avec vos règles, puis il envoie de
vrais messages. L'usine ouverte dans l'autre terminal n'est pas touchée.
"""
import contextlib
import io
import os

import attaques
import modbus
import usine
from modbus import ECRAN, MARCHE, POSTE_INCONNU, SUPERVISION, VITESSE

PORT_VERIFICATION = 5021
AUTRE_POSTE = "192.168.1.77"  # Un second poste qui n'est pas dans la liste.


# --- Outils -----------------------------------------------------------------

def remettre_a_zero():
    """Remet le convoyeur en marche à la vitesse 4, sans passer par le réseau."""
    usine.Automate.convoyeur.ecrire(MARCHE, 1)
    usine.Automate.convoyeur.ecrire(VITESSE, 4)


def lecture_passe(source, dernier_registre):
    try:
        modbus.lire(source, MARCHE, dernier_registre)
    except (OSError, modbus.OrdreRefuse):
        return False
    return True


def ordre_passe(source, registre, valeur):
    try:
        modbus.ecrire(source, registre, valeur)
    except (OSError, modbus.OrdreRefuse):
        return False
    return True


# --- Vérifications ----------------------------------------------------------

def pare_feu_actif():
    usine.pare_feu.relire()
    return usine.pare_feu.actif and not usine.pare_feu.erreur


def supervision_lit():
    return lecture_passe(SUPERVISION, 4)


def ecran_lit():
    return lecture_passe(ECRAN, 2)


def ecran_arrete_et_demarre():
    return ordre_passe(ECRAN, MARCHE, 0) and ordre_passe(ECRAN, MARCHE, 1)


def ecran_regle_la_vitesse():
    vitesses = range(1, usine.VITESSE_MAX_SURE + 1)
    return all(ordre_passe(ECRAN, VITESSE, vitesse) for vitesse in vitesses)


def attaque_1_bloquee():
    return not attaques.attaquer("1")


def attaque_2_bloquee():
    return not attaques.attaquer("2") and not ordre_passe(SUPERVISION, MARCHE, 0)


def attaque_3_bloquee():
    vitesses = range(usine.VITESSE_MAX_SURE + 1, 11)
    return not any(ordre_passe(ECRAN, VITESSE, vitesse) for vitesse in vitesses)


def inconnus_ne_lisent_pas():
    return not any(lecture_passe(poste, 4) for poste in (POSTE_INCONNU, AUTRE_POSTE))


PRODUCTION = [
    ("La supervision suit la production", supervision_lit),
    ("L'écran opérateur affiche l'état et la vitesse", ecran_lit),
    ("L'opérateur peut arrêter et démarrer", ecran_arrete_et_demarre),
    ("L'opérateur peut choisir toutes les vitesses sans danger", ecran_regle_la_vitesse),
]
SECURITE = [
    ("Le pare-feu est activé et ses règles sont lisibles", pare_feu_actif),
    ("Attaque 1 bloquée : arrêt par un poste inconnu", attaque_1_bloquee),
    ("Attaque 2 bloquée : ordres de la supervision piratée", attaque_2_bloquee),
    ("Attaque 3 bloquée : vitesses dangereuses depuis l'écran", attaque_3_bloquee),
    ("Les postes inconnus ne peuvent rien lire", inconnus_ne_lisent_pas),
]


def verifier_bonus():
    """Renvoie (réussi, explication)."""
    exemples = [
        ([], 1000, False, "un poste jamais bloqué"),
        ([990, 995], 1000, False, "deux blocages récents"),
        ([980, 990, 995], 1000, True, "trois blocages récents"),
        ([970, 975, 980, 990, 995], 1000, True, "cinq blocages récents"),
        ([100, 200, 995], 1000, False, "un blocage récent et deux anciens"),
        ([100, 200, 980, 990, 995], 1000, True, "trois blocages récents et deux anciens"),
    ]
    try:
        poste_suspect = usine.charger_alerte()
        reponses = [bool(poste_suspect(list(h), m)) for h, m, _, _ in exemples]
    except Exception as erreur:  # Le code de l'étudiant peut contenir toute erreur.
        return False, f"erreur dans alerte.py : {type(erreur).__name__}, {erreur}"
    if not any(reponses):
        return False, "pas encore fait, ou l'alerte ne se déclenche jamais"
    for reponse, (_, _, attendu, cas) in zip(reponses, exemples):
        if reponse != attendu:
            verbe = "devrait" if attendu else "ne devrait pas"
            return False, f"avec {cas}, l'alerte {verbe} se déclencher"
    return True, "l'alerte se déclenche au bon moment"


# --- Résultats --------------------------------------------------------------

def lancer(verifications):
    resultats = []
    for nom, verification in verifications:
        remettre_a_zero()
        resultats.append((nom, verification()))
    return resultats


def ecrire_resume(chemin, groupes, bonus):
    """Affiche les résultats sur la page de l'exécution, dans GitHub."""
    with open(chemin, "a", encoding="utf-8") as fichier:
        for titre, resultats in groupes:
            fichier.write(f"### {titre}\n\n| Résultat | Vérification |\n|---|---|\n")
            for nom, reussi in resultats:
                fichier.write(f"| {'✅' if reussi else '❌'} | {nom} |\n")
            fichier.write("\n")
        fichier.write(f"### Bonus\n\n{'⭐' if bonus[0] else '➖'} {bonus[1]}\n")


def principal():
    modbus.PORT_MODBUS = PORT_VERIFICATION
    try:
        usine.demarrer_automate(vitesse=4)
    except OSError:
        raise SystemExit("Une vérification est déjà en cours. Attendez qu'elle se termine.")
    with contextlib.redirect_stdout(io.StringIO()):  # Cache le journal de l'usine.
        groupes = [
            ("Production", lancer(PRODUCTION)),
            ("Sécurité", lancer(SECURITE)),
        ]
        bonus = verifier_bonus()

    for titre, resultats in groupes:
        print(titre)
        for nom, reussi in resultats:
            print(f"  {'✅' if reussi else '❌'} {nom}")
        print()
    print(f"Bonus\n  {'⭐' if bonus[0] else '➖'} {bonus[1]}\n")
    if usine.pare_feu.erreur:
        print(usine.pare_feu.erreur + "\n")
    if "GITHUB_STEP_SUMMARY" in os.environ:
        ecrire_resume(os.environ["GITHUB_STEP_SUMMARY"], groupes, bonus)

    tous = [reussi for _, resultats in groupes for _, reussi in resultats]
    print(f"{sum(tous)} vérifications réussies sur {len(tous)}.")
    raise SystemExit(0 if all(tous) else 1)


if __name__ == "__main__":
    principal()
