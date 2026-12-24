"""Mini-usine simulée : un pare-feu protège l'automate d'un convoyeur.

Lancement : python3 usine.py
Les étudiants n'ont pas besoin de lire ni de modifier ce fichier.

    écran opérateur ──┐
    supervision ──────┼── réseau ── pare-feu ── automate ── convoyeur
    poste inconnu ────┘                │
                                       └── port d'écoute (trafic.py)

Les équipements échangent de vrais messages Modbus TCP, mais uniquement à
l'intérieur de cet ordinateur. Le pare-feu lit chaque message avant l'automate.
S'il le bloque, il coupe la connexion et l'automate ne reçoit rien.
"""
import configparser
import json
import socket
import socketserver
import struct
import threading
import time
import traceback
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import modbus
from modbus import (
    ECRAN, MARCHE, PIECES_BONNES, PIECES_TOMBEES, POSTE_INCONNU, SUPERVISION, VITESSE,
)
from parefeu import Message, PareFeu

DOSSIER = Path(__file__).parent
PORT_PAGE = 8000
PORT_ECOUTE = 8001

# Temps entre deux lectures de l'automate, en secondes.
PERIODE_ECRAN = 5
PERIODE_SUPERVISION = 3
PERIODE_POSTE_INCONNU = 40

VITESSE_MAX_SURE = 6     # Au-delà, des pièces tombent du convoyeur.
PART_PIECES_TOMBEES = 0.8


def lire_reglages():
    """Renvoie (vitesse, code). Arrête le programme si le fichier est incorrect."""
    config = configparser.ConfigParser(interpolation=None)
    try:
        config.read_string((DOSSIER / "reglages.ini").read_text(encoding="utf-8"))
        vitesse = int(config["convoyeur"]["vitesse"])
        code = config["convoyeur"]["code_operateur"].strip()
        if not 1 <= vitesse <= 10:
            raise ValueError
    except (OSError, KeyError, ValueError, configparser.Error):
        raise SystemExit(
            "Le fichier reglages.ini contient une erreur. Vérifiez les lignes "
            "vitesse (nombre entier de 1 à 10) et code_operateur."
        ) from None
    return vitesse, code


# --- Journal ----------------------------------------------------------------

class Journal:
    """Garde les derniers ordres : quand, qui, quoi, et avec quel résultat."""

    def __init__(self):
        self.lignes = deque(maxlen=12)

    def noter(self, source, ordre, resultat):
        heure = time.strftime("%H:%M:%S")
        self.lignes.appendleft(
            {"heure": heure, "de": source, "ordre": ordre, "resultat": resultat}
        )
        print(f"{heure}  {source}  ordre={ordre}  resultat={resultat}", flush=True)


journal = Journal()


def nommer_ordre(registre, valeur):
    if registre == MARCHE and valeur in (0, 1):
        return "DEMARRER" if valeur else "ARRETER"
    if registre == VITESSE:
        return f"VITESSE={valeur}"
    return f"REGISTRE_{registre}={valeur}"


# --- Port d'écoute et messages bloqués ---------------------------------------

class PortEcoute:
    """Envoie une copie de chaque message aux programmes trafic.py connectés."""

    def __init__(self):
        self.verrou = threading.Lock()
        self.connexions = []

    def ouvrir(self):
        serveur = socket.create_server(("127.0.0.1", PORT_ECOUTE))
        threading.Thread(target=self._accueillir, args=(serveur,), daemon=True).start()

    def _accueillir(self, serveur):
        while True:
            connexion, _ = serveur.accept()
            connexion.settimeout(1)
            with self.verrou:
                self.connexions.append(connexion)

    def copier(self, source, contenu, message, decision):
        copie = {
            "heure": time.strftime("%H:%M:%S"),
            "de": source,
            "vers": modbus.AUTOMATE,
            "fonction": contenu[0],
            "registres": "?" if message is None else nommer_registres(message.registres),
            "valeur": "-" if message is None or message.valeur is None else message.valeur,
            "decision": decision,
        }
        octets = (json.dumps(copie) + "\n").encode()
        with self.verrou:
            for connexion in list(self.connexions):
                try:
                    connexion.sendall(octets)
                except OSError:
                    self.connexions.remove(connexion)
                    connexion.close()


class Blocages:
    """Compte les messages bloqués et garde leurs heures pour l'alerte."""

    def __init__(self):
        self.verrou = threading.Lock()
        self.lignes = {}
        self.heures = {}

    def noter(self, source, description):
        with self.verrou:
            ligne = self.lignes.setdefault(
                (source, description), {"de": source, "message": description, "fois": 0}
            )
            ligne["fois"] += 1
            ligne["heure"] = time.strftime("%H:%M:%S")
            self.heures.setdefault(source, deque(maxlen=500)).append(time.monotonic())

    def resume(self):
        with self.verrou:
            return [dict(ligne) for ligne in self.lignes.values()]

    def heures_par_poste(self):
        with self.verrou:
            return {source: list(heures) for source, heures in self.heures.items()}


class Alerte:
    """Appelle chaque seconde la fonction que l'étudiant complète dans alerte.py."""

    def __init__(self):
        self.postes = []
        self.erreur = ""

    def surveiller(self):
        while True:
            self.verifier()
            time.sleep(1)

    def verifier(self):
        try:
            poste_suspect = charger_alerte()
            maintenant = time.monotonic()
            suspects = [
                source for source, heures in blocages.heures_par_poste().items()
                if poste_suspect(heures, maintenant)
            ]
        except Exception as erreur:  # Le code de l'étudiant peut contenir toute erreur.
            ligne = getattr(erreur, "lineno", None) or ligne_erreur(erreur)
            self.erreur = f"alerte.py, ligne {ligne} : {type(erreur).__name__}, {erreur}"
            self.postes = []
            return
        for source in suspects:
            if source not in self.postes:
                print(f"{time.strftime('%H:%M:%S')}  ALERTE : poste suspect {source}", flush=True)
        self.postes, self.erreur = suspects, ""


def charger_alerte():
    """Relit alerte.py et renvoie sa fonction poste_suspect."""
    texte = (DOSSIER / "alerte.py").read_text(encoding="utf-8")
    contexte = {"__name__": "alerte"}
    exec(compile(texte, "alerte.py", "exec"), contexte)
    return contexte["poste_suspect"]


def ligne_erreur(erreur):
    """Numéro de la dernière ligne d'alerte.py atteinte avant l'erreur."""
    lignes = [
        etape.lineno for etape in traceback.extract_tb(erreur.__traceback__)
        if etape.filename == "alerte.py"
    ]
    return lignes[-1] if lignes else "?"


def nommer_registres(registres):
    if len(registres) <= 1:
        return str(registres.start)
    return f"{registres[0]}-{registres[-1]}"


def decrire(contenu, message):
    if message is None:
        return f"fonction {contenu[0]}"
    description = f"fonction {message.fonction}, registre {nommer_registres(message.registres)}"
    if message.valeur is not None:
        description += f", valeur {message.valeur}"
    return description


ecoute = PortEcoute()
blocages = Blocages()
alerte = Alerte()
pare_feu = PareFeu()


# --- Automate et convoyeur --------------------------------------------------

class Convoyeur:
    """Le convoyeur transporte « vitesse » pièces toutes les 10 secondes."""

    def __init__(self, vitesse):
        self.verrou = threading.Lock()
        self.en_marche = True
        self.vitesse = vitesse
        self.bonnes = 0.0
        self.tombees = 0.0
        self.dernier_calcul = time.monotonic()

    def _actualiser(self):
        maintenant = time.monotonic()
        if self.en_marche:
            pieces = (maintenant - self.dernier_calcul) * self.vitesse / 10
            part = PART_PIECES_TOMBEES if self.vitesse > VITESSE_MAX_SURE else 0
            self.tombees += pieces * part
            self.bonnes += pieces * (1 - part)
        self.dernier_calcul = maintenant

    def registres(self):
        with self.verrou:
            self._actualiser()
            return {
                MARCHE: int(self.en_marche),
                VITESSE: self.vitesse,
                PIECES_BONNES: int(self.bonnes) % 65536,
                PIECES_TOMBEES: int(self.tombees) % 65536,
            }

    def ecrire(self, registre, valeur):
        """Renvoie 0 si l'ordre est exécuté, sinon le numéro d'erreur Modbus."""
        with self.verrou:
            self._actualiser()
            if registre == MARCHE:
                if valeur not in (0, 1):
                    return 3
                self.en_marche = bool(valeur)
            elif registre == VITESSE:
                if not 1 <= valeur <= 10:
                    return 3
                self.vitesse = valeur
            else:
                return 2
            return 0


class Automate(socketserver.BaseRequestHandler):
    """Répond aux messages Modbus que le pare-feu laisse passer."""

    convoyeur = None

    def handle(self):
        self.request.settimeout(10)
        source = modbus.adresse_usine(self.client_address[0])
        try:
            while True:
                numero, unite, demande = modbus.recevoir_message(self.request)
                if not self.filtrer(source, demande):
                    return  # Le pare-feu coupe la connexion.
                reponse = self.repondre(source, demande)
                modbus.envoyer_message(self.request, numero, unite, reponse)
        except OSError:
            pass  # L'équipement a terminé et fermé la connexion.

    @staticmethod
    def filtrer(source, demande):
        message = Message.decoder(source, demande)
        passe = pare_feu.laisse_passer(message)
        ecoute.copier(source, demande, message, "PASSE" if passe else "BLOQUE")
        if not passe:
            blocages.noter(source, decrire(demande, message))
            if message is not None and message.fonction == modbus.ECRIRE:
                ordre = nommer_ordre(message.registres.start, message.valeur)
                journal.noter(source, ordre, "BLOQUE (pare-feu)")
        return passe

    def repondre(self, source, demande):
        fonction = demande[0]
        if fonction not in (modbus.LIRE, modbus.ECRIRE):
            return self.refuser(fonction, 1)
        if len(demande) != 5:
            return self.refuser(fonction, 3)
        registre, valeur = struct.unpack(">HH", demande[1:])
        if fonction == modbus.LIRE:
            return self.lire(registre, valeur)
        erreur = self.convoyeur.ecrire(registre, valeur)
        journal.noter(
            source, nommer_ordre(registre, valeur), "REFUSE" if erreur else "EXECUTE"
        )
        # Pour un ordre exécuté, Modbus renvoie une copie de la demande.
        return self.refuser(fonction, erreur) if erreur else demande

    def lire(self, premier, nombre):
        registres = self.convoyeur.registres()
        if not 1 <= nombre <= 125:
            return self.refuser(modbus.LIRE, 3)
        demandes = range(premier, premier + nombre)
        if any(registre not in registres for registre in demandes):
            return self.refuser(modbus.LIRE, 2)
        valeurs = [registres[registre] for registre in demandes]
        return struct.pack(f">BB{nombre}H", modbus.LIRE, 2 * nombre, *valeurs)

    @staticmethod
    def refuser(fonction, erreur):
        return bytes([fonction | 0x80, erreur])


class ServeurAutomate(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def demarrer_automate(vitesse):
    Automate.convoyeur = Convoyeur(vitesse)
    serveur = ServeurAutomate(
        (modbus.adresse_locale(modbus.AUTOMATE), modbus.PORT_MODBUS), Automate
    )
    threading.Thread(target=serveur.serve_forever, daemon=True).start()


# --- Postes qui lisent l'automate à intervalle régulier ----------------------

class Lecteur:
    """Garde les dernières valeurs lues, ou None si la lecture a échoué."""

    def __init__(self, source, dernier_registre, periode):
        self.source = source
        self.dernier_registre = dernier_registre
        self.periode = periode
        self.valeurs = None

    def lire(self):
        try:
            self.valeurs = modbus.lire(self.source, MARCHE, self.dernier_registre)
        except (OSError, modbus.OrdreRefuse):
            self.valeurs = None

    def surveiller(self):
        while True:
            self.lire()
            time.sleep(self.periode)


ecran = Lecteur(ECRAN, VITESSE, PERIODE_ECRAN)
supervision = Lecteur(SUPERVISION, PIECES_TOMBEES, PERIODE_SUPERVISION)
poste_inconnu = Lecteur(POSTE_INCONNU, PIECES_TOMBEES, PERIODE_POSTE_INCONNU)


# --- Écran opérateur (page web) ---------------------------------------------

class Page(BaseHTTPRequestHandler):
    code_attendu = ""

    def _repondre(self, statut, contenu, type_contenu="application/json"):
        self.send_response(statut)
        self.send_header("Content-Type", type_contenu + "; charset=utf-8")
        self.send_header("Content-Length", str(len(contenu)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(contenu)

    def do_GET(self):
        if self.path == "/etat":
            pare_feu.relire()
            etat = {
                "ecran": ecran.valeurs,
                "supervision": supervision.valeurs,
                "journal": list(journal.lignes),
                "pare_feu": {
                    "actif": pare_feu.actif,
                    "regles": len(pare_feu.regles),
                    "erreur": pare_feu.erreur,
                },
                "blocages": blocages.resume(),
                "alertes": alerte.postes,
                "erreur_alerte": alerte.erreur,
            }
            self._repondre(200, json.dumps(etat).encode())
        elif self.path.split("?")[0] == "/":
            self._repondre(200, (DOSSIER / "page.html").read_bytes(), "text/html")
        else:
            self._repondre(404, b"{}")

    def do_POST(self):
        if self.path != "/commande":
            self._repondre(404, b"{}")
            return
        try:
            taille = int(self.headers.get("Content-Length", 0))
            ordre = json.loads(self.rfile.read(taille))
            registre = {"marche": MARCHE, "vitesse": VITESSE}[ordre["reglage"]]
            valeur, code = int(ordre["valeur"]), str(ordre["code"]).strip()
            if not 0 <= valeur <= 65535:
                raise ValueError
        except (ValueError, KeyError, TypeError):
            self._repondre(400, b"{}")
            return
        if code != self.code_attendu:
            # L'écran bloque l'ordre : l'automate ne le reçoit jamais.
            journal.noter(
                ECRAN, nommer_ordre(registre, valeur), "REFUSE (code incorrect)"
            )
            self._repondre(403, b"{}")
            return
        try:
            modbus.ecrire(ECRAN, registre, valeur)
        except modbus.OrdreRefuse:
            self._repondre(400, b"{}")
            return
        except OSError:
            self._repondre(409, b"{}")  # Connexion coupée par le pare-feu.
            return
        finally:
            ecran.lire()
        self._repondre(200, b"{}")

    def log_message(self, *args):
        pass  # Garde le terminal lisible.


def demarrer():
    vitesse, Page.code_attendu = lire_reglages()
    try:
        page = ThreadingHTTPServer(("127.0.0.1", PORT_PAGE), Page)
        ecoute.ouvrir()
        demarrer_automate(vitesse)
    except OSError:
        raise SystemExit("La mini-usine tourne déjà dans un autre terminal.")
    for poste in (ecran, supervision, poste_inconnu, alerte):
        threading.Thread(target=poste.surveiller, daemon=True).start()
    print("La mini-usine est démarrée.")
    print("Ouvrez-la avec le bouton « Open in Browser », ou depuis l'onglet PORTS.")
    print("Pour l'éteindre : Ctrl + C")
    print("\nLes ordres et les alertes s'affichent ci-dessous.", flush=True)
    try:
        page.serve_forever()
    except KeyboardInterrupt:
        print("\nLa mini-usine est éteinte.")


if __name__ == "__main__":
    demarrer()
