/***************************************************************************
 *   fheroes2: https://github.com/ihhub/fheroes2                           *
 *   Copyright (C) 2022 - 2026                                             *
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

#include "ui_monster.h"

#include <cstdint>

#include "custom_town.h"
#include "game_assets.h"
#include "icn.h"
#include "image.h"
#include "monster.h"
#include "race.h"

namespace
{
    uint32_t getOriginalBackgroundIndex( const int race )
    {
        switch ( race ) {
        case Race::KNGT:
            return 4;
        case Race::BARB:
            return 5;
        case Race::SORC:
            return 6;
        case Race::WRLK:
            return 7;
        case Race::WZRD:
            return 8;
        case Race::NECR:
            return 9;
        default:
            break;
        }

        return 10;
    }
}

namespace fheroes2
{
    void renderMonsterFrame( const Monster & monster, Image & output, const Point & offset )
    {
        if ( const CustomTown * town = getCustomTown( monster.GetRace() ); town != nullptr ) {
            // The size of the frame is defined by the original images.
            const Sprite & original = Assets::getImage( ICN::STRIP, 10 );
            Copy( Assets::getImage( town->sceneIcnId, 0 ), 0, 0, output, offset.x, offset.y, original.width(), original.height() );
        }
        else {
            Blit( Assets::getImage( ICN::STRIP, getOriginalBackgroundIndex( monster.GetRace() ) ), output, offset.x, offset.y );
        }

        const fheroes2::Sprite & monsterImage = Assets::getImage( monster.ICNMonh(), 0 );
        fheroes2::Blit( monsterImage, output, offset.x + monsterImage.x(), offset.y + monsterImage.y() );
    }
}
