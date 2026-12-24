"""BONUS : alerte de sécurité à compléter.

Un message bloqué peut être une simple erreur. Plusieurs messages bloqués en
peu de temps, depuis le même poste, ressemblent à une attaque.

Il y a deux trous à compléter. Le fichier est relu dès qu'il est enregistré.
"""

SEUIL = 3    # Nombre de messages bloqués qui déclenche l'alerte.
DUREE = 60   # Période surveillée, en secondes.


def poste_suspect(heures, maintenant):
    """Renvoie True si le poste a été bloqué au moins SEUIL fois depuis DUREE secondes.

    heures :     les heures des blocages d'un poste, en secondes. Exemple : [100, 130, 155]
    maintenant : l'heure actuelle, en secondes. Exemple : 160
    """
    nombre = 0
    for heure in heures:
        # Trou 1 : remplacez False par une condition.
        # Ce blocage date-t-il de moins de DUREE secondes ?
        if False:
            nombre = nombre + 1

    # Trou 2 : remplacez False par une condition.
    # Y a-t-il assez de blocages récents pour donner l'alerte ?
    return False
