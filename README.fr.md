<div align="center">

# بابوش · BABOUCH

**Huit jeux marocains, de retour en 3D.**

**Français** · [English](README.md)

![Quelques secondes de chaque jeu](docs/babouch.webp)

</div>

Avant la PlayStation, le gaming et l'IA, on avait la rue et le *derb*. BABOUCH fait de quelques-uns de ces jeux un jeu vidéo, créé avec [Godot](https://godotengine.org) : on court dans la médina de Fès, on lance des toupies sur un toit, on joue au foot entre deux garages, aux cartes à Jamaa el Fna, on tape des vignettes au coin du derb, on joue aux dames dans un riad et aux billes dans la poussière. Les dirhams gagnés se dépensent chez l'épicier, puis on rentre à la maison.

Ce n'est ni un projet commercial ni un jeu terminé. C'est une façon de garder un petit morceau de notre mémoire, ouverte à tous ceux qui veulent aller plus loin. À l'écran, tout est en darija.

## Les jeux

| | |
|---|---|
| ![Course dans la médina](docs/medina.jpg) | **1. La course dans la médina · جري فالمدينة**<br>Simo fait des livraisons dans les ruelles de Fès. Saute, glisse, évite les porteurs, les ânes et les guides, et lance ta babouche sur les mauvaises habitudes. Livre avant la fin du temps ; si le score tombe à zéro, c'est perdu. |
| ![Trombia](docs/trombia.jpg) | **2. La trombia · الطرومبية**<br>Un duel de toupies sur un toit, contre Hamza. Enroule le fil, tire au bon moment, puis pousse ta toupie contre la sienne. La dernière qui tourne gagne la manche, deux manches gagnent le match, et le gagnant essaie de casser la toupie du perdant. |
| ![Massa](docs/massa.jpg) | **3. La massa · ماسا**<br>Le foot de rue à Casablanca, à un contre un ou deux contre deux. Les buts sont deux portes de garage. Charge ta frappe, donne-lui de l'effet, et n'oublie pas : sur la route, une seule touche. Le premier à 5 buts gagne 20 dirhams. |
| ![Ronda](docs/ronda.jpg) | **4. La ronda · روندا**<br>Le jeu de cartes, au crépuscule sur Jamaa el Fna, contre le Haj. Une carte prend sa pareille et la suite : un 5 prend 5, 6 et 7. Deux pareilles, c'est *ronda* ; trois, *tringla* ; la table vidée, *missa*. |
| ![Ta9 Rba9](docs/ta9rba9.jpg) | **5. Ta9 Rba9 · طاق رباڭ**<br>Les vignettes de chewing-gum. Chacun en met le même nombre dans la pile, puis on tape avec la main. Ce qui se retourne est à toi. Main plate ou main creuse, force et direction : tout est dans la technique. |
| ![Dames](docs/dama.jpg) | **6. Les dames · الضامة**<br>Dans la cour d'un riad, contre Ba Driss. Le pion avance d'une case, mais prend en avant et en arrière. Prendre est obligatoire, et toujours le plus possible. Au dernier rang, il devient dame. |
| ![Billes](docs/biy.jpg) | **7. Les billes · اللبي**<br>Sur la terre du *derb*, contre Hamza, la bille entre l'index et le pouce. Quatre vrais jeux marocains : *karimor* (le cercle), *krista* (deux rangées, et dire « halal » pour en garder deux), *ahfour* (une poignée vers le trou, pair gagne) et *tibou'* (toucher sa bille). |
| ![Hez 2](docs/hez2.jpg) | **8. Hez 2 · هز 2**<br>Un autre jeu de cartes contre le Haj. Suis le chiffre ou la couleur et vide ta main. Un 2 lui fait piocher deux cartes, un 7 change la couleur. On peut piocher même quand on a de quoi jouer, pour bluffer. Les cartes qui te restent comptent contre toi. |
| ![L'épicerie](docs/hanout.jpg) | **Et pour finir : l'épicerie · الحانوت**<br>Dépense les dirhams gagnés en biscuits, jus, pain et sucre, puis rapporte les sacs à la maison. C'est la fin du jeu. |

## Jouer

Il faut **Godot 4.8** (gratuit, rien à installer) et environ 4 Go de place sur le disque. Il n'y a pas encore de version prête à télécharger.

1. Télécharge [Godot 4.8](https://godotengine.org/download), version standard, et décompresse-le.
2. Récupère le projet. Il pèse environ 1 Go, alors ne prends que la dernière version :
   ```
   git clone --depth 1 https://github.com/nizarbij/maroc-games.git
   ```
   Ou bien **Code → Download ZIP** sur GitHub, puis décompresse.
3. Ouvre Godot, clique sur **Importer** et choisis le fichier `project.godot` du dossier.
4. Attends la fin de la première importation. Elle prend plusieurs minutes, une seule fois.
5. Appuie sur **F5**.

Le jeu a été créé et testé sous Windows, sur un PC avec une puce graphique intégrée (AMD Radeon 680M). Pas besoin d’une grosse carte graphique.

## Les touches

Le clavier est conseillé ; la manette et l’écran tactile sont prévus mais moins testés. Les touches sont lues selon leur position : `E`, `B`, `N` et les flèches ne changent pas sur un clavier AZERTY.

| Jeu | Touches |
|---|---|
| Partout | `Échap` menu : manuel, difficulté, changer de jeu, son |
| Médina | `←` `→` changer de file · `Espace` ou `↑` sauter · `↓` glisser · `E` lancer la babouche |
| Trombia | Garder `Espace` pour enrouler, relâcher dans la zone jaune · `Espace` quand l'aiguille est au milieu · flèches pour pousser sa toupie |
| Massa | Flèches pour courir et viser · garder `Espace` pour tirer, avec une flèche pour l'effet · `E` passe ou changer de joueur · `Maj` dribble ou tacle |
| Ronda | `←` `→` choisir une carte · `Espace` la jouer · ou `1` à `3` |
| Ta9 Rba9 | Flèches pour viser · garder `Espace` et relâcher quand la barre est verte, avec une flèche pour l'effet · `E` main plate ou creuse |
| Dames | Flèches ou souris pour choisir le pion, puis la case · `Espace` valider · `E` changer de pion |
| Billes | `←` `→` ou souris pour viser · `↑` `↓` marcher le long de la ligne · garder `Espace` puis relâcher · `E` regarder une autre bille, ou dire « halal » ou « haram » |
| Hez 2 | `←` `→` choisir une carte · `Espace` la jouer · `E` piocher ou passer · `1` à `4` choisir la couleur après un 7 |
| Épicerie | Flèches pour choisir · `Espace` acheter · `E` rendre |
| Chansons (Ta9 Rba9 et épicerie) | `B` précédente · `N` suivante |

Le menu permet d'aller directement à n'importe quel jeu.

## Pourquoi si peu de musique ?

Une partie de la musique n'est pas dans ce dépôt, car nous ne pouvons pas la redistribuer. Le jeu marche très bien sans. Si tu as tes propres fichiers, mets-les ici et ils seront joués :

| Fichier | Où on l'entend |
|---|---|
| `audio/andalusi_fes.ogg` | Médina, trombia, dames et dernière scène |
| `audio/sir_sir.wav` | Massa |
| `audio/spacetoon/01.mp3` à `20.mp3` | Ta9 Rba9 et épicerie |

## Contribuer

Chacun a ses souvenirs, selon la ville, le quartier et la génération. Tu peux :

- **ajouter un jeu** de ton enfance (gendarmes et voleurs, la marelle…) ;
- **corriger les règles**, si on jouait autrement chez toi ;
- **corriger la darija** : les phrases à relire sont dans [DARIJA_TO_REVIEW.md](DARIJA_TO_REVIEW.md) ;
- **améliorer le gameplay**, l'image ou le son.

Pas besoin de savoir coder : une *issue* qui raconte comment vous jouiez aide déjà beaucoup. [CONTRIBUTING.md](CONTRIBUTING.md) (en anglais) explique l'organisation du projet et comment ajouter un jeu.

## Licence et crédits

Le code est sous [licence MIT](LICENSE). Les modèles, textures, sons et polices gardent la licence de leurs auteurs, indiquée dans [CREDITS.md](CREDITS.md) : lis-le avant d'en réutiliser un.

Les noms de produits visibles à l'épicerie appartiennent à leurs propriétaires, qui n'ont aucun lien avec ce jeu. Ils sont là pour le souvenir, sur des emballages dessinés pour le jeu.

Fait avec Godot, Blender et Claude.
