<div align="center">

# بابوش · BABOUCH

**Eight Moroccan games, brought back in 3D.**

[Français](README.fr.md) · **English**

![A few seconds of each game](docs/babouch.webp)

</div>

Before PlayStation, gaming and AI, we had the street and the *derb*. BABOUCH turns some of those games into a video game made with [Godot](https://godotengine.org): you run through the medina of Fès, spin tops on a rooftop, play football between two garages, play cards on Jamaa el Fna, slap stickers on a street corner, play draughts in a riad and shoot marbles in the dust. The dirhams you win are spent at the corner shop, and then you go home.

It is not a commercial project and not a finished game. It is an attempt to keep a small part of our memory, open to anyone who wants to take it further. Everything on screen is in Darija.

## The games

| | |
|---|---|
| ![Medina run](docs/medina.jpg) | **1. Medina run · جري فالمدينة**<br>Simo runs errands through the alleys of Fès. Jump, slide, dodge the porters, donkeys and guides, and throw your *babouche* at bad habits. Deliver before time runs out; if the score falls to zero, you lose. |
| ![Trombia](docs/trombia.jpg) | **2. Trombia · الطرومبية**<br>Spinning tops on a rooftop, against Hamza. Wind the string, pull at the right moment, then push your top into his. The last one spinning wins the game, two games win the match, and the winner tries to smash the loser's top. |
| ![Massa](docs/massa.jpg) | **3. Massa · ماسا**<br>Street football in Casablanca, one against one or two against two. The goals are two garage doors. Charge your shot, bend it, and remember: on the road you only get one touch. First to 5 goals wins 20 dirhams. |
| ![Ronda](docs/ronda.jpg) | **4. Ronda · روندا**<br>The card game, played at dusk on Jamaa el Fna against the Haj. A card takes its equal and the ones that follow: a 5 takes 5, 6 and 7. A pair is a *ronda*, three of a kind is a *tringla*, an empty table is a *missa*. |
| ![Ta9 Rba9](docs/ta9rba9.jpg) | **5. Ta9 Rba9 · طاق رباڭ**<br>Chewing-gum stickers. Everyone puts the same number in the pile, then you slap it with your hand. What turns over is yours. Flat hand or hollow hand, strength and direction: it is all in the technique. |
| ![Dama](docs/dama.jpg) | **6. Dama · الضامة**<br>Draughts in the courtyard of a riad, against Ba Driss. A man steps forward, but takes forwards and backwards. Taking is compulsory, and always as many as you can. On the last row it becomes a king. |
| ![Marbles](docs/biy.jpg) | **7. Marbles · اللبي**<br>On the earth of the *derb*, against Hamza, with the marble between your first finger and your thumb. Four real Moroccan games: *karimor* (the circle), *krista* (two rows, and say "halal" to keep two), *ahfour* (a handful at the hole, even wins) and *tibou'* (hit his marble). |
| ![Hez 2](docs/hez2.jpg) | **8. Hez 2 · هز 2**<br>Another card game against the Haj. Match the number or the suit and empty your hand. A 2 makes him draw two, a 7 changes the suit. You may draw even when you could play, to bluff. The cards left in your hand count against you. |
| ![The corner shop](docs/hanout.jpg) | **And then: the corner shop · الحانوت**<br>Spend the dirhams you won on biscuits, juice, bread and sugar, then carry the bags home. That is the end of the game. |

## Play

You need **Godot 4.8** (free, nothing to install) and about 4 GB of free disk space. There is no ready-made download of the game yet.

1. Download [Godot 4.8](https://godotengine.org/download), the standard version, and unzip it.
2. Get the project. It weighs about 1 GB, so take only the latest version:
   ```
   git clone --depth 1 https://github.com/nizarbij/maroc-games.git
   ```
   Or use **Code → Download ZIP** on GitHub, and unzip it.
3. Open Godot, click **Import**, and choose the `project.godot` file in the folder.
4. Wait for the first import. It takes several minutes, and only happens once.
5. Press **F5**.

The game was made and tested on Windows, on a PC with integrated graphics (AMD Radeon 680M). A big graphics card is not needed.

## Controls

Best played with a keyboard. Gamepad and touch are supported but less tested. Keys are given for a QWERTY keyboard; the letters are read by position, so on AZERTY, WASD is ZQSD.

| Game | Keys |
|---|---|
| Everywhere | `Esc` menu: how to play, difficulty, change game, sound |
| Medina run | `←` `→` change lane · `Space` or `↑` jump · `↓` slide · `E` throw the babouche |
| Trombia | Hold `Space` to wind the string, release in the yellow zone · `Space` when the needle is in the middle · arrows push your top |
| Massa | Arrows run and aim · hold `Space` to shoot, with an arrow to bend it · `E` pass or change player · `Shift` dribble or tackle |
| Ronda | `←` `→` choose a card · `Space` play it · or `1` to `3` |
| Ta9 Rba9 | Arrows aim · hold `Space` and release when the bar is green, with an arrow for effect · `E` flat or hollow hand |
| Dama | Arrows or mouse choose the piece, then the square · `Space` confirm · `E` another piece |
| Marbles | `←` `→` or mouse aim · `↑` `↓` walk along the line · hold `Space` and release · `E` look at another marble, or say "halal" or "haram" |
| Hez 2 | `←` `→` choose a card · `Space` play it · `E` draw or pass · `1` to `4` choose the suit after a 7 |
| Corner shop | Arrows choose · `Space` buy · `E` put back |
| Songs (Ta9 Rba9 and shop) | `B` previous · `N` next |

You can go straight to any game from the menu.

## Why is there so little music?

Some of the music is not in this repository because we cannot redistribute it. The game runs fine without it. If you have your own files, put them here and they will play:

| File | Where it is heard |
|---|---|
| `audio/andalusi_fes.ogg` | Medina run, trombia, dama and the last scene |
| `audio/sir_sir.wav` | Massa |
| `audio/spacetoon/01.mp3` to `20.mp3` | Ta9 Rba9 and the corner shop |

## Contribute

Everyone has different memories, depending on the city, the neighbourhood and the generation. You are welcome to:

- **add a game** from your childhood (cops and robbers, hopscotch…);
- **correct the rules**, if you played differently where you grew up;
- **correct the Darija**: the lines waiting for a second look are in [DARIJA_TO_REVIEW.md](DARIJA_TO_REVIEW.md);
- **improve the gameplay**, the pictures or the sound.

You don't need to code: an issue that explains how you used to play is already a big help. [CONTRIBUTING.md](CONTRIBUTING.md) shows how the project is organised and how to add a game.

## Licence and credits

The code is under the [MIT licence](LICENSE). Models, textures, sounds and fonts keep the licence of their authors, listed in [CREDITS.md](CREDITS.md): read it before you reuse any of them.

The product names seen in the corner shop belong to their owners, who have nothing to do with this game. They are there for the memory, on wrappers drawn for the game.

Made with Godot, Blender and Claude.
