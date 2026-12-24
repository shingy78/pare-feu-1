# Atelier 3 : installer un pare-feu devant l'automate

**Durée :** 2 h à 2 h 30. **Niveau :** intermédiaire, après l'atelier 2.

À l'atelier 2, un poste inconnu a pris la main sur le convoyeur. Ici, vous allez l'en empêcher. Vous n'aurez pas de recette toute faite : vous observez le réseau, vous décidez qui a le droit de faire quoi, puis vous écrivez vos propres règles.

Trois mots à connaître :

- **Pare-feu :** un équipement placé sur le réseau, qui lit chaque message et décide de le laisser passer ou de le bloquer.
- **Interdit par défaut :** tout ce qui n'est pas expressément autorisé est bloqué.
- **Moindre privilège :** chacun reçoit les droits dont il a besoin pour travailler, et rien de plus.

> ⚠️ Vous attaquez ici une usine simulée, faite pour cela. Envoyer un ordre à un équipement réel sans autorisation est puni par la loi (articles 323-1 et suivants du Code pénal) et peut blesser quelqu'un.

**Votre mission :** bloquer trois attaques sans arrêter la production. À la fin, vous rendez vos règles et un court rapport d'incident.

## Étape 1 : préparer votre espace de travail

1. Cliquez sur **Use this template**, puis **Create a new repository**. Donnez-lui un nom, par exemple `mon-atelier-3`, et choisissez **Private**.
2. Dans votre copie, cliquez sur **Code**, puis **Codespaces**, puis **Create codespace on main**.
3. Dans le terminal, démarrez l'usine, puis cliquez sur **Open in Browser** :

   ```
   python3 usine.py
   ```

✅ Le convoyeur avance et la page affiche « Pare-feu : désactivé ».

> Une croix rouge apparaît sur la page de votre copie, dans GitHub ? C'est normal. GitHub vérifie déjà votre pare-feu, qui n'existe pas encore. Votre but est de la faire passer au vert.

## Étape 2 : analyser le trafic

Avant d'interdire, il faut savoir ce qui est normal.

1. Ouvrez un deuxième terminal avec le bouton **+**, puis écoutez le réseau :

   ```
   python3 trafic.py
   ```

   | Colonne | Ce qu'elle indique |
   |---|---|
   | DE, VERS | L'adresse du poste qui envoie et celle du poste qui reçoit. |
   | FONCTION | 3 pour lire, 6 pour écrire. |
   | REGISTRES | Les cases de l'automate concernées. |
   | VALEUR | Le nombre à écrire. Une lecture n'en a pas. |
   | PARE-FEU | La décision du pare-feu : PASSE ou BLOQUE. |

2. Laissez tourner l'écoute **deux minutes**. Pendant ce temps, faites le travail de l'opérateur sur la page, avec le code `tapis-42` : arrêtez le convoyeur, redémarrez-le, puis changez la vitesse.
3. Arrêtez l'écoute avec **Ctrl + C**, puis remontez dans le terminal pour lire les messages.
4. Dans `REPONSES.md`, remplissez le tableau de la **question 1** : une ligne par poste et par fonction.
5. Comparez avec le tableau **Équipements autorisés sur le réseau**, en bas de la page, et répondez à la **question 2**.

Rappel des registres de l'automate :

| Registre | Contenu |
|---|---|
| 1 | Marche (1) ou arrêt (0) |
| 2 | Vitesse, de 1 à 10 |
| 3 | Pièces bonnes |
| 4 | Pièces tombées |

✅ Vous savez qui parle à l'automate, et ce que chacun lui demande.

## Étape 3 : subir les trois attaques

Le pare-feu est encore désactivé. Lancez chaque attaque et regardez la page après chacune. Elle peut mettre quelques secondes à réagir.

```
python3 attaques.py 1
```

```
python3 attaques.py 2
```

```
python3 attaques.py 3
```

1. Remplissez les colonnes « Sans pare-feu » de la **question 3**.
2. L'attaque 3 vient d'un poste autorisé. Pour la bloquer, il faudra savoir quelles vitesses sont dangereuses. Remettez le convoyeur en marche depuis la page, puis essayez plusieurs vitesses en surveillant **Pièces tombées**. Attendez une dizaine de secondes à chaque essai.
3. Répondez à la **question 4**.

✅ Les trois attaques ont réussi, et vous connaissez la plus grande vitesse sans danger.

## Étape 4 : tout interdire

1. Ouvrez `reglages.ini` et remplacez `pare_feu = non` par `pare_feu = oui`. Le fichier s'enregistre tout seul et le pare-feu s'active aussitôt.
2. Attendez cinq secondes, puis regardez la page. Essayez aussi d'arrêter le convoyeur avec le code.
3. Répondez à la **question 5**.

✅ Les attaques ne passent plus, mais l'opérateur non plus. Un pare-feu qui bloque tout n'est pas une solution.

## Étape 5 : écrire vos règles

Le fichier `regles.txt` ne contient que des commentaires. À vous d'écrire la suite, une règle par ligne. Il existe deux formes :

```
autoriser ADRESSE fonction 3 registre NUMÉROS
autoriser ADRESSE fonction 6 registre NUMÉRO valeur VALEURS
```

Voici un exemple pour une autre usine, où le poste 192.168.1.99 lit les registres 7 à 9 et règle une température entre 10 et 20 dans le registre 8 :

```
autoriser 192.168.1.99 fonction 3 registre 7-9
autoriser 192.168.1.99 fonction 6 registre 8 valeur 10-20
```

- Un message passe si une règle l'autorise. L'ordre des règles ne compte pas.
- Un intervalle s'écrit sans espace : `10-20`.
- Sans la partie `valeur`, une règle d'écriture accepte toutes les valeurs.
- Si une ligne est incorrecte, la page affiche son numéro et les règles précédentes restent en place.

Méthode conseillée :

1. Partez de votre tableau de la question 1. Écartez les postes qui n'ont rien à faire là.
2. Écrivez **une** règle, attendez cinq secondes et regardez ce qui change sur la page.
3. Continuez jusqu'à ce que l'opérateur et la supervision travaillent normalement.
4. Relisez chaque règle en vous demandant : « Est-ce que j'autorise plus que nécessaire ? »

✅ La page affiche de nouveau l'état, la vitesse et les pièces, et l'opérateur peut donner ses ordres.

## Étape 6 : contre-attaquer et vérifier

1. Relancez les trois attaques de l'étape 3 et remplissez les colonnes « Avec pare-feu » de la **question 3**.
2. Lancez la vérification complète :

   ```
   python3 verifier.py
   ```

3. Une croix ❌ sous **Production** signale qu'il manque un droit. Une croix sous **Sécurité** signale qu'il y a un droit de trop. Corrigez vos règles et recommencez.
4. Répondez aux **questions 6 et 7**.

✅ Le programme affiche « 9 vérifications réussies sur 9 ».

## Étape 7 (bonus) : programmer une alerte

Bloquer ne suffit pas : il faut aussi savoir qu'on est attaqué. Vous allez compléter une courte fonction Python, qui signale un poste bloqué au moins trois fois en une minute.

1. Ouvrez `alerte.py` et lisez les commentaires.
2. Complétez les deux trous. Vous aurez besoin d'une soustraction et de comparaisons, comme `<`, `>` ou `>=`.
3. Lancez trois fois de suite l'attaque 1. Une alerte doit apparaître en haut de la page, puis disparaître au bout d'une minute environ.
4. Relancez `python3 verifier.py` et lisez la ligne **Bonus**.
5. Répondez à la **question 8**.

✅ La ligne **Bonus** affiche une étoile ⭐.

## Étape 8 : rédiger le rapport et rendre votre travail

1. Complétez le **rapport d'incident** à la fin de `REPONSES.md`. Les heures se trouvent dans le journal des ordres de la page, ou dans le premier terminal.
2. Dans le deuxième terminal, regardez ce qui a changé :

   ```
   git status
   ```

3. Enregistrez et envoyez vos fichiers :

   ```
   git add regles.txt reglages.ini alerte.py REPONSES.md
   ```

   ```
   git commit -m "Pare-feu et rapport d'incident"
   ```

   ```
   git push
   ```

4. Dans GitHub, ouvrez l'onglet **Actions** de votre copie. Attendez la fin de la vérification, puis cliquez sur son nom pour lire les résultats.

✅ Une coche verte apparaît à côté de votre message. En cas de croix rouge, corrigez vos règles, puis refaites `git add`, `git commit` et `git push`.

## Étape 9 : éteindre votre espace de travail

Sur [github.com/codespaces](https://github.com/codespaces), cliquez sur **…** à droite de votre espace, puis sur **Stop codespace**.

🎉 C'est terminé. Vous avez conçu une protection à partir de vos observations, puis prouvé qu'elle fonctionne sans gêner la production.
