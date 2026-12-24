"""Affiche les messages Modbus qui arrivent devant l'automate.

Lancement, dans un deuxième terminal : python3 trafic.py
Cet outil ne sait écouter que la mini-usine simulée par usine.py.
"""
import json
import socket

PORT_ECOUTE = 8001


def ecouter():
    try:
        connexion = socket.create_connection(("127.0.0.1", PORT_ECOUTE))
    except OSError:
        raise SystemExit(
            "La mini-usine ne répond pas. "
            "Lancez d'abord python3 usine.py dans un autre terminal."
        )
    print("Écoute du réseau devant l'automate. Pour arrêter : Ctrl + C\n")
    print("HEURE     DE            VERS          FONCTION  REGISTRES  VALEUR  PARE-FEU")
    try:
        with connexion, connexion.makefile("r", encoding="utf-8") as copies:
            for ligne in copies:
                c = json.loads(ligne)
                print(
                    f"{c['heure']}  {c['de']:<12}  {c['vers']:<12}  {c['fonction']:<8}  "
                    f"{c['registres']:<9}  {c['valeur']:<6}  {c['decision']}",
                    flush=True,
                )
    except OSError:
        pass
    print("\nLa mini-usine s'est arrêtée : il n'y a plus rien à écouter.")


if __name__ == "__main__":
    try:
        ecouter()
    except KeyboardInterrupt:
        print("\nÉcoute terminée.")
