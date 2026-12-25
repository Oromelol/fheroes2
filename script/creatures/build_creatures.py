#!/usr/bin/env python3

###########################################################################
#   fheroes2: https://github.com/ihhub/fheroes2                           #
#   Copyright (C) 2026                                                    #
#                                                                         #
#   This program is free software; you can redistribute it and/or modify  #
#   it under the terms of the GNU General Public License as published by  #
#   the Free Software Foundation; either version 2 of the License, or     #
#   (at your option) any later version.                                   #
#                                                                         #
#   This program is distributed in the hope that it will be useful,       #
#   but WITHOUT ANY WARRANTY; without even the implied warranty of        #
#   MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the         #
#   GNU General Public License for more details.                          #
#                                                                         #
#   You should have received a copy of the GNU General Public License     #
#   along with this program; if not, write to the                         #
#   Free Software Foundation, Inc.,                                       #
#   59 Temple Place - Suite 330, Boston, MA  02111-1307, USA.             #
###########################################################################


"""Build files/data/creatures.h2d, which contains assets of all creatures not present in the original game."""

import os

import creature_assets
import creature_sounds
import rendered
import thornshell

# Add a module of every new creature here, or its sounds to creature_sounds. Its build() function returns a dictionary: file name -> file content.
CREATURES = [thornshell, creature_sounds]


def main():
    files = {}

    for creature in CREATURES:
        new_files = creature.build()
        assert not files.keys() & new_files.keys(), "File names must be unique"
        files.update(new_files)

    folder = os.path.dirname(os.path.abspath(__file__))

    # Creatures made with Blender by the scripts from the 'models' folder.
    models = os.path.join(folder, "rendered")
    for name in sorted(os.listdir(models)):
        if name.endswith(".json"):
            new_files = rendered.build(os.path.join(models, name[: -len(".json")]))
            assert not files.keys() & new_files.keys(), "File names must be unique"
            files.update(new_files)

    # Towns made in the same way.
    towns = os.path.join(folder, "rendered_towns")
    for name in sorted(os.listdir(towns)):
        if name.endswith(".json"):
            files.update(rendered.build_town(os.path.join(towns, name[: -len(".json")])))

    root = os.path.join(folder, "..", "..")
    path = os.path.normpath(os.path.join(root, "files", "data", "creatures.h2d"))

    creature_assets.write_h2d(path, files, " Made for the fheroes2 project ")
    print(f"{path}: {len(files)} files, {os.path.getsize(path)} bytes")


if __name__ == "__main__":
    main()
