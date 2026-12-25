# Decisions

Choices made where the build prompt was open. Newest milestone last.

## Milestone 1

| Topic | Decision | Reason |
|---|---|---|
| Project folder | `C:\dev\babouch`, outside OneDrive | Godot rewrites its cache constantly, which conflicts with file syncing |
| Test framework | GUT 9.7.1 on Godot 4.8 | GUT has no 4.8 release yet; 9.7.1 (made for 4.7) runs the whole suite |
| Simulation rate | 120 fixed steps per second, with physics interpolation | Same result on every PC, smooth on any screen, little input delay |
| Movement rules | `LaneMover` is plain logic with no scene | Tests can run minutes of play in milliseconds |
| Input settings | Extra resource, `data/input_config.gd` | Buffer, coyote and swipe values are shared by all maps |
| Slide in the air | Slams down, then slides on landing | "Slams down" alone would waste the button press |
| Jump during a slide | Cancels the slide and jumps at once | More generous |
| Lane change during a lane change | Retargets at once from the current position | Quick double taps are never lost |
| Lane change at the edge of the street | Ignored | Simplest option |
| Swipes | Fire during the drag; one move per touch | Faster than waiting for the finger to lift |
| Key positions | Bound to physical keys: on AZERTY, WASD is ZQSD | Same hand position on every keyboard |
| Starting a run | Jump or Special (Space, A or tap) | The start press does not also jump |
| Test obstacles | Visual only, no hits | Hits belong to Milestone 2 |
| Autoloads | Only `EventBus` exists so far | The others are added when first needed |

## Medina look test and the babouche (requested before Milestone 2)

| Topic | Decision | Reason |
|---|---|---|
| Where the art lives | Separate scene, `maps/medina/look_test.tscn`; the main game stays grey-box | The look needs the owner's approval first |
| Chunk building | Pieces are assembled by `tools/art/build_medina.py` and exported as one model per chunk | About 20 draw calls instead of hundreds |
| Blender | 5.3.1, portable, in `%LOCALAPPDATA%/Programs/Blender` | No admin rights needed |
| Textures | Tiling 1024 px textures plus one trim sheet, instead of atlases | Tiling surfaces cannot live in an atlas |
| Gate size | About 1.4 times real size, with a wider main arch | Three 2 m lanes must fit through it |
| Gate light | The sun lights the blue side in the morning | Readability beats the real sun direction |
| Green inner side of the gate | Not modelled | The camera never looks back |
| Babouche control | Special (E, Shift, gamepad X, tap) | It is the signature move, so it gets the easiest button |
| Babouche targets | `Obstacle.cleared_by_babouche`; fixed parts of the street stop it | People and parked things move, walls do not |
| Fairness | A run must always be passable without throwing | The babouche is a bonus |

## Realistic look, two maps, collisions and score (requested before Milestone 2)

| Topic | Decision | Reason |
|---|---|---|
| Maps | Taxis only in Casablanca. The medina has donkeys, handcarts, narrow streets and turns | Owner's request: two clearly different places |
| Collisions | Computed from distances along and across the street, not with physics bodies | Exact at any speed, also in turns, and fast to test |
| Front hit | The player is thrown back, then speeds up again; the obstacle stays | Nothing can be walked through |
| Side hit | The player returns to the nearest free lane | Same rule from the side |
| Score | Starts at 100; hit -35, habit corrected +15, +1 every 10 m; 0 loses the run | Owner's request. Values in `data/score_default.tres` |
| Special in Casablanca | One button flashes the headlights and honks; 2 s rest | Owner's request. The build prompt had a 6 s rest |
| Fairness | A test plays both maps at three speeds without the Special button and must never be hit | Special stays a help, not an obligation |
| Casablanca | Look and rules only. Passengers, braking, tram and U-turns belong to Milestone 4 | Scope |
| Traffic | A car's place depends only on the player's distance | Always the same meeting point, so rows stay fair |
| Renderer | Forward+ on desktop, 77% resolution with FSR, no SSAO or glow | Those two cost a third of the frame; soft shadows are already baked |
| Triangle budgets | Exceeded: Simo 11.9k (3k planned), cars 7k (2k to 4k), chunks 25k to 39k (15k) | Realism was asked for. Measured at 1080p: 10 to 11 ms per frame when the laptop is cool, 18 to 19 ms once it is hot (target 16.6) |
| Textures | Every 3D texture now has mipmaps and GPU compression (`tools/art/set_texture_imports.py`) | 133 of them had neither: distant shimmer and wasted memory traffic |
| Reference videos | Two street videos were looked at for ideas (pent roof, carved doorway, white towers). Nothing was copied from them | Project rule for reference images |
| Carved doorway in the medina | It is a caravanserai (fondouk), not a religious building | Religious buildings stay in the background |
| Walls | One small shader adds streaks and lost plaster over whole facades | Breaks the repetition of the plaster texture |
| Shop windows in Casablanca | Pictures of eight small shops rendered by `tools/art/render_shops.py` | Looks deep for the price of one rectangle |
| Opening fade | 0.9 s of dark, then a 0.6 s fade | On the first launch some objects flashed black. The cause is probably shader preparation; this was not proven |
| Landing squash | Removed, with every other change of body size | Simo slides, he never shrinks |

| Sound | Music, and a soft "cash in" when a dirham is picked up ("Coins" bus), and the street recordings chosen by the owner ("Ambience" bus: `casa_street.ogg` in round 1, `jemaa_el_fna.ogg` kept for round 4). Every other sound goes to the "Effects" bus, muted in `default_bus_layout.tres` | Owner's request. Unmute that bus to hear voices and effects again |
| After a bump | The player goes to a free lane. The second time at a rug or rubble, Simo ducks or hops by himself | He used to run into the same thing again and again |
| Things near the camera | Rugs, bales and crates dissolve between the camera and the player | They hid Simo |
| Clock of the errands | 38 s at the start, 20 s per shop, 12 s even when it is missed | One missed shop ended the run after half a minute |
| Clothes of Simo | Tunic and coat hang from the chest; matt black jabador with embroidery, black babouches | Owner's picture (look only) |
| Round 3, touches | As many touches as wanted on the own pavement, one on the road for each player until somebody else touches the ball. A wall or the kerb does not give a new touch | Owner's rule |
| Round 3, kerb | A ball that rolls against the edge of the pavement bounces back; a lifted one gets over it. Passes from the road to the pavement are lifted by the game | Owner's request |
| Round 3, keeper | The player dives with the shoot button. Help: the keeper gets the buttons when a shot is prepared (red triangle), time runs at half speed while the shot flies, the dive goes to the side of the ball unless an arrow says otherwise. The friend still dives alone when the player keeps another one selected with E | Owner asked for a half assisted keeper |
| Round 3, combos | Trick, flick up, shot in the air, one-two, rebound, stolen ball. Each different move within 3.2 s makes the next shot faster and more exact; from the third on the ball burns and is harder to stop. No extra money for combos | Owner asked for interesting combos; the prize stays 20 dirhams |
| Round 3, music | The song supplied by the owner, looped on its tempo. When `audio/supporters/wydad.mp3` and `raja.mp3` both exist, they replace it, one in each ear | Owner's request. The site refuses automated downloads. Real club songs also contradict the first rule (no real football clubs): to be decided before a release |
| Round 4, rules | Two players. Ronda 1, tringla 5, missa 1, then 1, 5 and 10 for the second, third and fourth equal card, which take back the points of the hit before. Runs go 7, 10, 11, 12 and stop there. Cards after the twentieth count one each. The score is checked at the end of a deal | French Wikipedia page given by the owner; the simplest option where regions differ |
| Round 4, left out | Hiding a ronda, the penalty for it, and the special points of the last hand of the dealer | Simplest option |
| Round 4, length | 21 points for 20 dirhams (about 4 minutes) or 41 points for 40 dirhams (about 8 minutes) | 41 is the real game, long for an arcade game |
| Round 4, view | During a game the camera looks down on the table: every card is read at once, and of the other player only the hands and the backs of the cards are seen. The score is a column on the left, his above, yours below. Cards are no longer than a hand, on a plain black cloth | Asked by the owner after the second test |
| Round 4, tower | A tower far behind the roofs, only a shape in the sunset | Religious buildings stay in the background |
| Round 5, rules | Three players with 10 stickers each. Simo says how many everybody lays (1 to 5, never more than the poorest owns); they form one pile, face down. Players strike in turn; whatever turns over belongs to the striker, one or many. An empty pile means a new stake. The game ends when somebody has none left, or when Simo presses the button to stop, which is always there. The most stickers win | Owner's rules |
| Round 5, stopping | A slap that already comes down still counts; the rest of the pile goes back to those who laid it | Simplest fair option |
| Round 5, money | 2 dirhams for each sticker won above the first 10, only for the best player | A fixed prize could be earned by stopping after one sticker |
| Round 5, the slap | Two gestures: flat hand beside a raised edge, hollow hand on a flat pile. Place and force count too; the green part of the bar works, its middle turns the most stickers. Hands always land on the pile or just beside it | Owner: force alone is not enough; hands not far off |
| Round 5, stickers | Twelve invented creatures. No Digimon, no brand of chewing gum. Plain, silver and gold are only looks | No real brands |
| Round 5, bodies | The others bend at the hips until the arm is long enough. Simo, seen through his own eyes, stays upright and his shoulder comes forward outside the picture | Bending hid the stickers |
| Songs in the repository | Two songs without cleared rights stay on the owner's computer; the game runs without them | The repository is public |
| Lights of the square | Stalls glow by a shader; one lamp with shadows, over the table | The first version drew the whole square six times for one shadow |
| Round 5, the slap | A green zone on the force gauge, and an effect given by moving the hand while the key is held | Owner: a good slap must be difficult and ask for technique |
| Round 5, sound | The slap is heard; the other effects stay muted | Owner's answer "OUI" |
| Game menu | One menu for all scenes (Esc or the button): go on, manual, difficulty, change of game, restart, quit. The old pause screens are gone | Owner's request; one place to maintain |
| Difficulty | Three levels that multiply values of the configurations (`data/difficulty.tres`) | No second set of rules to balance |
| The grocer's | Goods, prices and places are in `maps/hanout/shop_config.tres`; the money is that of all the rounds | Owner's request, after their pictures |
| Names of the goods | Real names on wrappers drawn for the game, no copied logo or picture | Owner's wish of 2026-12-24, against the first rule (no real brands). They belong to their makers: clear or replace them before a release |
| Light of the shop | Computed once by Blender (Cycles) into `light.png`, shown by a shader | Godot cannot bake its lightmaps from a script. The game draws no lamp in the shop |
| Borrowed animations | Clips of the Universal Animation Library, moved to our skeletons by `tools/animation/borrow_clips.gd` | Trial accepted by the owner |
| Last scene | Simo walks home alone, pushes the blue door, goes in, the door closes, the end card | Owner: nobody waits for him |
| Clothes of the crowd | Djellabas and jackets, scarves and bare heads side by side in every scene | Owner: Moroccans dress in both ways |
| Songs of round 5 and the shop | 20 songs cut out of the owner's file; buttons, B and N change them; the shop goes on where round 5 stopped | Owner's request. Not in the public repository |
| Volumes | A page in the menu for the music and for the noise of the people; start values in `data/sound.tres` (80 % and 30 %) | Owner: the crowd was louder than the music |
| First scene | `core/boot.tscn` waits three pictures, then opens the medina | People created before the first picture came out torn on this graphics card |
| Order of the games | 6 draughts, 7 marbles, 8 hez 2, then the grocer's | The owner gave 6 and 7; hez 2 had no number |
| Shared card table | Ronda and hez 2 use the same place, hands, camera and screen (`core/card_table.gd`, `maps/jemaa/square.tscn`) | One place to maintain |
| Hez 2, drawing | Allowed at any time, also with a card that fits. After that only the new card may be played, or one passes. The Haj does it too, about once in twelve turns (`bluffs` in `data/hez_config.gd`), never against a 2 and never when somebody has two cards or fewer | The owner's rule: one may bluff |
| Hez 2, suit called with a 7 | It holds until somebody has followed it. The page can be read as "until another 7": then a deal took up to 600 cards. `call_lasts` in `hez_config.tres` brings that back | Games must end |
| Draughts, rules | International, 10 x 10: a man takes backwards too, the longest chain is compulsory, a king flies. 15 men each for 20 dirhams, 20 men for 40. A draw pays 5 | Page given by the owner; the short game is for an arcade |
| Marbles, four games | Karimor (circle), krista (two rows), ahfour (hole, even or odd), tibou' (chase). Names and rules from "Models of popular games in Morocco", [folkculturebh.org no. 67](https://folkculturebh.org/ar/index.php?issue=67&page=article&id=1248), and [lakome2.com](https://lakome2.com/tribune_libre/11509/). Children play them differently in each derb | The owner asked for the real games |
| Marbles, who begins | In karimor and krista both throw at the line (l-lari); the nearer one begins | Both articles |
| Marbles, karimor | Who pushes a marble out keeps it and shoots again from there. A marble that stays in the circle puts its owner out, and so does being hit ("mour"); the other takes what still lies there. This replaces "who stays inside shoots again" of the text pasted by the owner. Lakome2 punishes hitting the other's marble instead | The article has it so, and it makes force matter |
| Marbles, krista | Every marble that is hit is won. Two at once only with "halal" before the other says "haram"; else one | The article |
| Marbles, our own numbers | Nine marbles each, three at stake, three rounds, the line at 1.30 m, two spans of 36 cm | The articles give no numbers, except the two spans and one metre to the hole |
| Marbles, ahfour | No marble in the hole counts as missed, although 0 is even. Two at stake. The hole is wider than the 2 cm of the article | Otherwise throwing far away wins, and two marbles would not fit |
| Marbles, tibou' | After a touch both lay down new marbles and the loser shoots first. Three touches win | Fair, and short |
| Marbles, hands | `tools/art/add_fingers.py` gives Simo and Hamza five real fingers on the right hand. The marble lies on the curled first finger and the thumb flicks it | The people of the library had hands of one piece |
| Marbles, difficulty | The hand sways all the time, more with force and with waiting: one must let go at the right moment. The light no longer tells whether the aim is right | The owner found it too easy |
| Marbles, size | 27 mm, 36 mm for the one they shoot with, larger than most real ones | They must be seen from the eyes of Simo |
| Marbles, view | The picture cuts between the eyes of Simo and a view of Hamza; the others make room during the cut | Nobody has to crawl across the ground |
| First screen | One picture for each game of the menu, instead of five buttons. The story and the keys of the medina are shown in the first 6 s of the run, when the street is free | Owner: all games on the home screen |

## Open questions for the owner

0. The Andalusian music is not cleared for a public release. See `CREDITS.md`.

1. Special now throws the babouche. Proposed: Baraka starts by itself when full, the babouche replaces the Casablanca horn, and "Steady!" moves to the slide button. See `SCENARIO.md`, section 6. Needed by Milestone 3.
2. Eight chunks do not fill a Story run. Proposed: each landmark appears once, with filler chunks between. Needed before map art.
3. A 65 m tram blocks every lane. Proposed: it always clears before the player arrives. Needed by Milestone 4.
4. Events from behind or the side break the "view distance" rule. Proposed: they get a minimum warning time instead. Needed by Milestone 3.
5. Fès route: Bou Inania should come second, not fourth. See `references/medina/ROUTE.md`.

## The public repository

| Topic | Decision | Reason |
|---|---|---|
| Licence of the code | MIT (`LICENSE`) | The simplest licence for an open project that welcomes contributions. Models, sounds and pictures keep the licences of `CREDITS.md` |
| Pictures of the README | Folder `docs/`, with a `.gdignore` | Godot does not import them into the game |
