/***************************************************************************
 *   fheroes2: https://github.com/ihhub/fheroes2                           *
 *   Copyright (C) 2019 - 2026                                             *
 *                                                                         *
 *   Free Heroes2 Engine: http://sourceforge.net/projects/fheroes2         *
 *   Copyright (C) 2009 by Andrey Afletdinov <fheroes2@gmail.com>          *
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

#include <array>
#include <cstdint>

namespace Race
{
    // The values are bits of a mask and they are stored in map and save files. Do not change the existing values.
    // Map and save files store races as 4-byte values so there is a room for more races without changing the file formats.
    enum
    {
        NONE = 0x00,
        KNGT = 0x01,
        BARB = 0x02,
        SORC = 0x04,
        WRLK = 0x08,
        WZRD = 0x10,
        NECR = 0x20,
        MULT = 0x40,
        RAND = 0x80,

        // The Infernal faction. It has no content of its own yet: the engine uses the assets, creatures, buildings and skills
        // of the Knight faction instead. Search for this value to find all the places which need the faction's own content.
        INFR = 0x0100,

        // The elemental faction, the Fourfold. It does not have its own images and music yet: the engine uses the assets of the Wizard
        // faction instead.
        ELEM = 0x0200,

        // The Duskmarch, the high fantasy faction. It does not have its own images and music yet: the engine uses the assets of the Barbarian
        // faction instead.
        DUSK = 0x0400,

        ALL = KNGT | BARB | SORC | WRLK | WZRD | NECR | INFR | ELEM | DUSK
    };

    // All races that a kingdom can have, in the order in which they are shown to players.
    inline constexpr std::array<int, 9> playableRaces{ KNGT, BARB, SORC, WRLK, WZRD, NECR, INFR, ELEM, DUSK };

    const char * String( int race );
    const char * DoubleLinedString( int race );
    int Rand();

    // Returns the race by its index used by map objects. Indexes from 0 to 7 are also used by the original map format.
    int IndexToRace( const int index );

    uint32_t getRaceIcnIndex( const int race, const bool isActivePlayer );

    int getNextRace( const int race );
    int getPreviousRace( const int race );

    bool isMagicalRace( const int race );
    bool isEvilRace( const int race );
}
