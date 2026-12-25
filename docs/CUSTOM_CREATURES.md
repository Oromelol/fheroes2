# Adding a new creature

Creatures that do not exist in the original game keep their art, animation and sounds in `files/data/creatures.h2d`. The file is
separate from `resurrection.h2d`, so updates of that file from the upstream project do not conflict with it. Thornshell is the first
such creature and can be used as an example: search for `THORNSHELL` and `THRN` in the source code. Its images come from
`script/creatures/models/thorn_beetle.py` and its sounds from `script/creatures/thornshell.py`.

## Assets

`creatures.h2d` is built by a script, so do not edit it by hand. It requires Python 3 and NumPy (and Pillow, if you load PNG files):

```bash
python3 script/creatures/build_creatures.py
```

There are two ways to add files. Images and animation of a creature can be rendered from a model, see
[Modelled creatures](#modelled-creatures). Anything else, such as sounds or drawn images, comes from a module like
`script/creatures/thornshell.py`:

1. Copy `script/creatures/thornshell.py`, change the names inside it and add the new module to `CREATURES` in `build_creatures.py`.
2. Make `build()` return those of the following files which are not rendered from a model. All positions are relative to the middle of the
   creature's feet, and the creature must look to the right.

| File | Content |
| --- | --- |
| `<name>_battle_00.image`, `..._01.image`, ... | Battlefield frames. Thornshell takes about 60 x 45 pixels, a cell is 44 pixels wide |
| `<name>_map_00.image` ... `<name>_map_08.image` | Adventure Map: 0 is a base (for example a shadow), 1-6 are drawn over it, 7 and 8 are attacks (right, left) |
| `<name>_icon.image` | Small icon for army bars, about 33 x 24 pixels |
| `<name>_portrait.image` | Portrait, must fit into 82 x 93 pixels |
| `XXXX_FRM.BIN` | Order of frames for each action, movement offsets and timings, made by `build_animation()` |
| `XXXXATTK.82M`, `XXXXKILL.82M`, `XXXXMOVE.82M`, `XXXXWNCE.82M` | Sounds of attack, death, movement and getting damage: 22050 Hz, mono, made by `encode_sound()` |

To use hand-drawn PNG files instead of generated art call `sprite_from_png()`. It needs `KB.PAL`, which can be extracted from your own copy
of the game as described in the [Graphical Artist Guide](GRAPHICAL_ASSETS.md). Never commit files of the original game or other games.

Sounds of the creatures of the new factions and of the angelic creatures are in `script/creatures/creature_sounds.py`, see [Sounds](#sounds).

The minimum set of animations is `STATIC`, `MOVE_MAIN`, `MOVE_ONE`, `WINCE_UP`, `WINCE_END`, `DEATH` and `ATTACK1`-`ATTACK3` (up, forward, down)
with their `_END` parts. A creature which attacks two cells uses `DOUBLEHEX1`-`DOUBLEHEX3`,
they are copied from `ATTACK1`-`ATTACK3` when they are not given.
The frames of `MOVE_*` must move the creature by 44 pixels, and the same offsets must be given to `build_animation()`.

## Modelled creatures

All creatures of the new factions, the angelic creatures of the Knight and Thornshell are original models rendered with Blender. No images of any game are used.
Nobody has to open Blender: every creature is a Python module in `script/creatures/models`, and the frames are made by these commands:

```bash
pip install bpy OpenEXR numpy Pillow

# Render one creature together with its upgrade, or all of them if no name is given.
python3 script/creatures/models/render.py cinderling

# The same without the battlefield, which takes most of the time.
python3 script/creatures/models/render.py --map cinderling

# Pack everything into creatures.h2d. This step does not need Blender.
python3 script/creatures/build_creatures.py

# Optional: animated previews. KB.PAL is the palette from your own copy of the game.
python3 script/creatures/models/preview.py KB.PAL output_folder cinderling=cinderling chainguard=chainguard,iron_chainguard
```

The result of rendering is stored in `script/creatures/rendered`: one greyscale PNG with palette indices and one JSON file with positions, order of
frames and timings per creature. Commit them together with the module.

A module has the following content, see `pebbling.py` for a simple one:

| Name | Meaning |
| --- | --- |
| `STAND` | The pose of a standing creature, a dictionary of numbers |
| `model( pose, ... )` | Returns the geometry for a pose. One unit is one pixel, the creature stands at the origin and looks along +X |
| `animate()` | Returns poses of all battlefield frames and their order for every action |
| `map_poses()` | 7 poses for the Adventure Map: 6 for the idle animation and an attack |
| `VARIANTS` | Asset name, the first 4 letters of the animation file and arguments of `model()`, one row for each version of the creature |
| `missile( angle )`, `MISSILE_ANGLES` | Only for shooters |
| `CENTER` | Only for wide creatures, the distance from the middle of the rear cell to the middle of the creature |

Colors come from `palette.py`: every material is a row of palette indices from dark to light, so shades always stay clean and no color cycling
indices are used by accident. `humanoid.py` and `horse.py` contain bodies which several creatures share.

To look at home next to the original creatures, new ones follow measurements of the original images: a black outline, a dark shaded side with bright
highlights, feet 1 or 2 pixels above the anchor point, a short shadow up and to the right, and a height of 48 to 102 pixels. The scripts take care
of the outline, the shadow and the feet, and they find out how much a creature must be darkened. `BATTLE_ZOOM` in a module scales a creature on
the battlefield, and `HOVER` is the height of a flying one above the ground. After rendering, this script tells which creatures do not match:

```bash
python3 script/creatures/check_look.py
```

What makes a creature readable at this size: a simple silhouette, a clear difference between light and dark, one bright accent, big weapons and
hands, a wind-up before an attack and a body which follows the weapon.

After changing the number of battlefield frames update the row of the creature in `monster/custom_creature.cpp`.

### Editing a creature in Blender

An artist who prefers Blender to Python can get every creature as an ordinary file. All frames are on the timeline, actions are marked, every part is
an object with a name, and the camera and the light are the ones of the game. The text `READ ME` inside of the file explains what can be changed.

```bash
# Write folder/pebbling.blend and so on. KB.PAL is optional, it shows materials in their real colors.
python3 script/creatures/models/blend.py export folder --colors KB.PAL pebbling

# Render an edited file into script/creatures/rendered. Then run build_creatures.py as usual.
python3 script/creatures/models/blend.py import folder/pebbling.blend
```

After that the Blender file is the source of this creature: `render.py` would replace the images with the ones of the Python module. Missiles and
timings are always taken from the module, and frames cannot be added in Blender.

## Code

1. `monster/monster.h`: add an ID just above `MONSTER_COUNT`. Never insert or reorder IDs, because maps and saved games store them.
2. `monster/monster_info.cpp`: add a row to the end of all 5 tables (images, animation, sounds, battle stats, general stats), then abilities.
3. `monster/monster.cpp`: add the ID to `GetRandomUnitLevel()`, otherwise the creature appears only where any random monster is allowed.
4. `agg/icn.h`: add 2 image IDs, for the battlefield and for the portrait.
5. `agg/m82.h` and `agg/m82.cpp`: add sound IDs after the existing custom ones, in the same order in both files. Sounds of the
   original creatures can be used too, in this case skip this step.
6. `monster/custom_creature.cpp`: add a row with the asset name, the number of battlefield frames and the portrait ID.
   Use 0 and `ICN::UNKNOWN` for the missile if the creature does not shoot.
7. Optionally, `maps/map_random_generator_helper.cpp`: add the creature to the guards of generated maps.

The game checks at startup that `creatures.h2d` has every file needed by these tables and names the missing one.

## Sounds

`script/creatures/creature_sounds.py` mixes every sound from synthesized noises (blows, metal, stones, fire, water, wind, wings, hooves and so on)
and public domain recordings from `script/creatures/sounds`. A function per creature lists the parts of its sounds: when a part starts, what it is and
how loud. `CREATURES` holds the first 4 letters of the file names and the longest duration of every sound. A creature and its upgrade share sounds.

The script brings all sounds to the loudness of the original ones and removes too deep frequencies, which small speakers cannot play. Typical
durations of the original sounds: attack 0.4 to 1.4 seconds, death 0.7 to 1.5, movement 0.5 to 1, getting damage 0.4 to 0.8, shot 0.8 to 1.4.
Run `build_creatures.py` after every change. The result is always the same, so if `creatures.h2d` has a conflict after merging branches, run the script again.

## Shooters

* Give the creature a number of shots in the battle stats, and a shooting sound (`XXXXSHOT.82M`) in the sounds table.
* Add an ICN ID for the missile, and put it and the number of missile images into the row in `custom_creature.cpp`.
* Return `<name>_missile_00.image`, `..._01.image`, ... from `build()`. Draw one image per angle, flying to the right, with positions
  relative to the front of the missile, and pass each of them through `missile_sprite()`. At most 12 angles are possible.
* Add `SHOOT1`-`SHOOT3` animations with their `_END` parts, and pass `shoot_speed`, `missile_offsets` and `missile_angles` to
  `build_animation()`. The missile appears right after the last frame of `SHOOT1`-`SHOOT3`.
* The ray of Mages is drawn by the code, not by images, and cannot be used by new creatures yet.

## Flying and wide creatures

* Flying creatures need the `FLYING` ability and `flight_speed`. Their `MOVE_MAIN` frames must stay in place, with all offsets equal to 0, because
  the game moves them. `MOVE_START` and `MOVE_STOP` are taking off and landing.
* Wide creatures need the `DOUBLE_HEX_SIZE` ability. Their images must be positioned relative to the middle of the rear cell.

## Towns

A faction can have its own town. The files `script/creatures/models/town_*.py` are the examples.
A town needs these images, all of them are rendered from models by one script and packed into `creatures.h2d`:

* the background of the town view, 640x256 pixels,
* every building at its place in this view: 6 dwellings and their upgrades, 5 levels of the mage guild, the castle, the captain's quarters, 2 turrets,
  the moat, the special building and so on, and also the bay and the boat for towns at the sea,
* an icon of 135x57 pixels for each building in the list of buildings,
* the castle and the town on the Adventure Map, 16 tiles of 32x32 pixels each, and as many tiles with their shadows,
* the castle on the battlefield, and the captain.

```bash
# Render everything, or only the given parts. It takes about 10 minutes on 4 cores.
python3 script/creatures/models/render_town.py cinder_court
python3 script/creatures/models/render_town.py cinder_court castle map_castle
python3 script/creatures/build_creatures.py
```

`BUILDINGS` lists the buildings in the order of drawing, from the back to the front, with the point of the view where the middle of their
bottom edge is. An animated building has 6 images: the first one is without the moving parts, the others contain only them.
Such a building gets `phase=None` for the first image and a value from 0 to 1 for the others.

For the code:

1. `agg/icn.h`: add an image ID for the background, the list of buildings, each building, the castle on the battlefield and the captain.
2. `castle/custom_town.cpp`: add the town with its images and the areas where its buildings can be clicked. Buildings are drawn in this order.
   The game takes everything else about the images of the town from this table.
3. `maps/map_object_info.cpp` and `isSpriteRoad()` in `maps/maps_tiles.cpp`: add the castle and the town of the Adventure Map.
   All of them are in `CUSTOM_TOWNS` and `CUSTOM_TOWN_SHADOWS`, 32 images for each race.

The castle on the battlefield comes from `script/creatures/models/battle_castle.py`. Its walls, towers, gate, moat and keep are common for all towns,
a class with materials and decorations makes the difference between them. Walls have three states: intact, damaged and destroyed.
The captain comes from `script/creatures/models/captains.py`: 10 images for the battlefield and 4 portraits.

```bash
python3 script/creatures/models/render_town.py cinder_court battle battle_captain captain_portrait
```

The portraits of the heroes come from `script/creatures/models/hero_portraits.py`: 9 of 101x93 pixels in the order of the hero IDs, followed by
9 small ones of 30x22 pixels. `render_town.py cinder_court hero_portrait` renders them.

Three more parts belong to a faction:

* `battle_hero` from `battle_heroes.py`: the mounted hero on the battlefield, 18 images whose order is described in `castle/custom_town.h`.
  The game draws the flag, so the pole must stay at the same place.
* `creature_scene` from `creature_scenes.py`: the place behind creatures in windows, 82x93 pixels.
* `race_picture` from `hero_portraits.py`: the picture in the list of players, 54x37 pixels. The game puts it into an original frame.

The heroes on the Adventure Map and the small castle icons in lists are still images of the original game.

## Limitations

* Maps and saved games with a new creature cannot be used in the official fheroes2 version.
* Names of new creatures are shown in English until they are added to the translation files.
