/***************************************************************************
 *   fheroes2: https://github.com/ihhub/fheroes2                           *
 *   Copyright (C) 2026                                                    *
 *                                                                         *
 *   This program is free software; you can redistribute it and/or modify  *
 *   it under the terms of the GNU General Public License as published by  *
 *   the Free Software Foundation; either version 2 of the License, or     *
 *   (at your option) any later version.                                   *
 *                                                                         *
 *   This program is distributed in the hope that it will be useful,       *
 *   but WITHOUT ANY WARRANTY; without even the implied warranty of        *
 *   MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the         *
 *   GNU General Public License for more details.                          *
 *                                                                         *
 *   You should have received a copy of the GNU General Public License     *
 *   along with this program; if not, write to the                         *
 *   Free Software Foundation, Inc.,                                       *
 *   59 Temple Place - Suite 330, Boston, MA  02111-1307, USA.             *
 ***************************************************************************/

#pragma once

#include <cstdint>
#include <string>
#include <vector>

namespace fheroes2
{
    // A creature which does not exist in the original game. All its images, animation data and sounds are stored in the 'creatures.h2d' file.
    struct CustomCreature final
    {
        int32_t monsterId{ 0 };

        // All images of the creature within the H2D file start with this name.
        const char * assetName{ nullptr };

        // The number of battlefield frames. The frame IDs used by the animation (BIN) file must be lower than this value.
        uint32_t battleFrameCount{ 0 };

        // ICN ID of the portrait shown in castle and army dialogs. ICN ID of battlefield frames is a part of the generic monster data.
        int portraitIcnId{ 0 };

        // The number of missile images, one for each angle given in the animation (BIN) file. It must be 0 for creatures which do not shoot.
        uint32_t missileFrameCount{ 0 };

        // ICN ID of missile images or ICN::UNKNOWN for creatures which do not shoot.
        int missileIcnId{ 0 };
    };

    // The number of images each creature has on the Adventure Map. This value comes from the structure of the original MINIMON.ICN file.
    constexpr uint32_t adventureMapFramesPerMonster{ 9 };

    const std::vector<CustomCreature> & getCustomCreatures();

    // Returns nullptr if the monster is not a custom creature.
    const CustomCreature * getCustomCreature( const int32_t monsterId );

    std::string getCustomCreatureBattleImageName( const CustomCreature & creature, const uint32_t frameId );
    std::string getCustomCreatureMissileImageName( const CustomCreature & creature, const uint32_t frameId );
    std::string getCustomCreatureMapImageName( const CustomCreature & creature, const uint32_t frameId );
    std::string getCustomCreatureIconImageName( const CustomCreature & creature );
    std::string getCustomCreaturePortraitImageName( const CustomCreature & creature );

    // Returns names of all files which must be present in the H2D file for all custom creatures.
    std::vector<std::string> getCustomCreatureFileNames();
}
