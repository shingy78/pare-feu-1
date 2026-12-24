# Mes réponses : atelier 3

Écrivez à la place des points de suspension. Une ou deux phrases suffisent, sauf pour le rapport.

**Prénom ou binôme :** yam

## Question 1 (étape 2)

Qui parle à l'automate ? Faites une ligne par poste et par fonction. Ajoutez des lignes si nécessaire.

| Adresse | Nom du poste | Fonction (3 ou 6) | Registres | Valeurs envoyées | En a-t-il besoin ? Pourquoi ? |
|---|---|---|---|---|---|
| 192.168.1.20 | ecran opérateur | 3 | 1-2 | aucune | oui pour lire la vitesse et le nb de pieces |
| 192.168.1.20 | ecran opérateur | 6 | 1 | 0 | oui pour arreter le convoyeur afin de verifier qqchose |
| 192.168.1.30 | supervision | 3 | 1-4 | aucune | oui pour suivre la production |
| 192.168.1.20 | ecran operateur | 6 | 2 | 7 | oui pour augmenter la vitesse de production |
| 192.168.1.66 | inconnu | 3 | 1-4 | aucune | oui pour tater le terrain | 

## Question 2 (étape 2)

Un poste ne figure pas dans la liste des équipements autorisés. Quelle est son adresse, que fait-il et combien de temps sépare deux de ses messages ? Pourquoi un attaquant ferait-il cela avant d'attaquer ?

192.168.1.66 lit état (marche/arret) et pieces bonnes - toutes les 40 secondes - pour ne pas se faire repérer et pour construire son attaque en faisant un état des lieux

## Question 3 (étapes 3 et 6)

| Attaque | Adresse utilisée | Ordre envoyé | Sans pare-feu : effet sur le convoyeur | Avec pare-feu : résultat |
|---|---|---|---|---|
| 1 | 192.168.1.66 | arret convoyeur | convoyeur arrete | … |
| 2 | 192.168.1.30 | ralentir vitesse | convoyeur va moins vite | … |
| 3 | 192.168.1.20 | augmenter vitesse | convoyeur s'emballe | … |

## Question 4 (étape 3)

Quelle est la plus grande vitesse sans danger ? Comment l'avez-vous trouvée ?

vitesse=6 trouvée par l'observation du nb de pieces tombées à chaque modification de vitesse

## Question 5 (étape 4)

Le pare-feu bloque tout. Qu'est-ce qui ne fonctionne plus sur la page ? Pourquoi est-ce dangereux dans une vraie usine, même si aucune attaque ne passe ?

aucune information ne remonte sur l'état du convoyeur, la vitesse et le nb de pieces bonnes et tombées

## Question 6 (étape 6)

Recopiez la règle qui bloque l'attaque 3. Pourquoi ne suffit-il pas de filtrer sur l'adresse ?

…

## Question 7 (étape 6)

Imaginez une attaque que votre pare-feu laisserait encore passer. Comment pourrait-on s'en protéger ?

…

## Question 8 (étape 7, bonus)

Un attaquant connaît votre alerte. Comment pourrait-il rester discret ? Quel serait l'inconvénient d'une alerte plus sensible ?

…

## Rapport d'incident

Écrivez pour le responsable de l'usine, qui ne connaît pas l'informatique. Dix à quinze lignes suffisent.

**Ce qui s'est passé** (heures, postes, ordres reçus) :

…

**Les conséquences** (production, sécurité des personnes) :

…

**Ce que nous avons mis en place** (vos règles, expliquées avec des mots simples) :

…

**Comment nous savons que cela fonctionne :**

…

**Ce qu'il reste à faire :**

…
