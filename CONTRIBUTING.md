# Contributing to BABOUCH

مرحبا بيك! Issues and pull requests are welcome in Darija, French or English.

## Without writing code

Open an issue and tell us:

- **a game from your childhood**: its name, where you played it, how many players, the rules, how somebody wins, and what you argued about;
- **a rule that was different** where you grew up. Say which city or neighbourhood: both versions can be right;
- **a Darija line that sounds wrong**, with what people really say. The lines to check are in [DARIJA_TO_REVIEW.md](DARIJA_TO_REVIEW.md).

## How the project is organised

| Folder | What is in it |
|---|---|
| `core/` | The rules and the controllers of the games, in typed GDScript |
| `maps/` | One folder for each place: the scene, its settings (`*_config.tres`) and its words |
| `characters/`, `props/`, `audio/` | People, objects and sounds |
| `ui/` | Menu, screens, fonts |
| `data/` | Shared settings: prices, difficulty, songs, sound |
| `tests/` | Automatic tests, with GUT |
| `tools/` | Scripts that build the models, textures and texts |

[DECISIONS.md](DECISIONS.md) explains why things are the way they are.

## Adding a game

Most games are made of two parts, so that the rules can be tested without a window:

1. **The rules**, with no picture and no sound. See `core/slap_match.gd` (Ta9 Rba9) or `core/ronda_match.gd`.
2. **The controller**, which reads the player's keys, asks the rules what happens and shows it. See `core/slap_controller.gd`.

Then:

3. Put the scene in `maps/<your game>/`, with every number that can be tuned in a Resource file (`.tres`), not in the script.
4. Add it to `GAMES` and `SCENES` in `ui/game_menu.gd`. The menu also needs a card, a picture (`ui/art/game_<name>.jpg`), and the words `game_`, `rules_` and `keys_` for the game in `data/menu_words.gd` and `ui/menu_words.tres`.
5. Write tests for the rules in `tests/`.

## Before you send a pull request

- Run the tests: `run_tests.cmd` on Windows, or
  ```
  godot --headless --path . --import
  godot --headless --path . -s addons/gut/gut_cmdln.gd -gconfig=res://.gutconfig.json
  ```
  One test is known to fail for now: `test_both_maps_can_be_run_without_the_special_button`, in `test_collisions.gd`.
- Declare the type of every variable: Godot is set to refuse untyped ones.
- Only add pictures, models, sounds or music that you made or that have a free licence, and add a line to [CREDITS.md](CREDITS.md) with the name, author, address and licence.
- Photos of real people, licence plates and phone numbers stay out of the project.

## The spirit of the game

We laugh with people, never at them. No jokes about faith, accents or poverty, and neither people nor animals get hurt.
