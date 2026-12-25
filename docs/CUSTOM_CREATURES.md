# Adding a new creature

Creatures that do not exist in the original game keep their art, animation and sounds in `files/data/creatures.h2d`. The file is
separate from `resurrection.h2d`, so updates of that file from the upstream project do not conflict with it. Thornshell is the first
such creature and can be used as an example: search for `THORNSHELL` and `THRN` in the source code.

## Assets

`creatures.h2d` is built by a script, so do not edit it by hand. It requires Python 3 and NumPy (and Pillow, if you load PNG files):

```bash
python3 script/creatures/build_creatures.py
```

1. Copy `script/creatures/thornshell.py`, change the names inside it and add the new module to `CREATURES` in `build_creatures.py`.
2. Make `build()` return the following files. All positions are relative to the middle of the creature's feet, and the creature must
   look to the right.

| File | Content |
| --- | --- |
| `<name>_battle_00.image`, `..._01.image`, ... | Battlefield frames. Thornshell takes about 63 x 45 pixels, a cell is 44 pixels wide |
| `<name>_map_00.image` ... `<name>_map_08.image` | Adventure Map: 0 is a base (Thornshell has only a shadow there), one of 1-6 is drawn over it, 7 and 8 are attacks to the right and to the left |
| `<name>_icon.image` | Small icon for army bars, about 33 x 24 pixels |
| `<name>_portrait.image` | Portrait, must fit into 101 x 93 pixels |
| `XXXX_FRM.BIN` | Order of frames for each action, movement offsets and timings, made by `build_animation()` |
| `XXXXATTK.82M`, `XXXXKILL.82M`, `XXXXMOVE.82M`, `XXXXWNCE.82M` | Sounds of attack, death, movement and getting damage: 22050 Hz, mono, made by `encode_sound()` |

To use hand-drawn PNG files instead of generated art call `sprite_from_png()`. It needs `KB.PAL`, which can be extracted from your own copy
of the game as described in the [Graphical Artist Guide](GRAPHICAL_ASSETS.md). Never commit files of the original game or other games.

The minimum set of animations is `STATIC`, `MOVE_MAIN`, `MOVE_ONE`, `WINCE_UP`, `WINCE_END`, `DEATH` and `ATTACK1`-`ATTACK3` (up, forward, down)
with their `_END` parts. The frames of `MOVE_*` must move the creature by 44 pixels, and the same offsets must be given to `build_animation()`.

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

## Limitations

* Maps and saved games with a new creature cannot be used in the official fheroes2 version.
* Names of new creatures are shown in English until they are added to the translation files.
