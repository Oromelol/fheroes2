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

#include "custom_creature.h"

#include <algorithm>
#include <cassert>
#include <initializer_list>

#include "icn.h"
#include "m82.h"
#include "monster.h"
#include "monster_info.h"

namespace
{
    std::string getNumberedImageName( const fheroes2::CustomCreature & creature, const char * type, const uint32_t frameId )
    {
        std::string name( creature.assetName );
        name += type;

        if ( frameId < 10 ) {
            name += '0';
        }

        name += std::to_string( frameId );
        name += ".image";

        return name;
    }
}

namespace fheroes2
{
    const std::vector<CustomCreature> & getCustomCreatures()
    {
        // IMPORTANT! Add every new creature here.
        static const std::vector<CustomCreature> creatures{
            // monster ID | asset name | number of battlefield frames | portrait ICN ID | number of missile images | missile ICN ID
            { Monster::PALADIN, "dawnwarden", 47, ICN::MONH0009, 0, ICN::UNKNOWN },
            { Monster::CRUSADER, "dawn_herald", 47, ICN::MONH0010, 0, ICN::UNKNOWN },
            { Monster::THORNSHELL, "thornshell", 30, ICN::PORTRAIT_THORNSHELL, 0, ICN::UNKNOWN },
            { Monster::TYRANT, "tyrant", 40, ICN::MONH_TYRANT, 0, ICN::UNKNOWN },
            { Monster::CROWNED_TYRANT, "crowned_tyrant", 40, ICN::MONH_CROWNED_TYRANT, 0, ICN::UNKNOWN },
            { Monster::FIREBRAND, "firebrand", 55, ICN::MONH_FIREBRAND, 7, ICN::MISSILE_FIREBRAND },
            { Monster::WHITE_FIREBRAND, "white_firebrand", 55, ICN::MONH_WHITE_FIREBRAND, 7, ICN::MISSILE_WHITE_FIREBRAND },
            { Monster::LANCER, "lancer", 43, ICN::MONH_LANCER, 0, ICN::UNKNOWN },
            { Monster::BANNERET, "banneret", 43, ICN::MONH_BANNERET, 0, ICN::UNKNOWN },
        };

        return creatures;
    }

    const CustomCreature * getCustomCreature( const int32_t monsterId )
    {
        const std::vector<CustomCreature> & creatures = getCustomCreatures();

        const auto iter = std::find_if( creatures.begin(), creatures.end(), [monsterId]( const CustomCreature & creature ) { return creature.monsterId == monsterId; } );

        return iter != creatures.end() ? &*iter : nullptr;
    }

    std::string getCustomCreatureBattleImageName( const CustomCreature & creature, const uint32_t frameId )
    {
        return getNumberedImageName( creature, "_battle_", frameId );
    }

    std::string getCustomCreatureMissileImageName( const CustomCreature & creature, const uint32_t frameId )
    {
        return getNumberedImageName( creature, "_missile_", frameId );
    }

    std::string getCustomCreatureMapImageName( const CustomCreature & creature, const uint32_t frameId )
    {
        return getNumberedImageName( creature, "_map_", frameId );
    }

    std::string getCustomCreatureIconImageName( const CustomCreature & creature )
    {
        return std::string( creature.assetName ) + "_icon.image";
    }

    std::string getCustomCreaturePortraitImageName( const CustomCreature & creature )
    {
        return std::string( creature.assetName ) + "_portrait.image";
    }

    std::vector<std::string> getCustomCreatureFileNames()
    {
        std::vector<std::string> names;

        for ( const CustomCreature & creature : getCustomCreatures() ) {
            for ( uint32_t frameId = 0; frameId < creature.battleFrameCount; ++frameId ) {
                names.emplace_back( getCustomCreatureBattleImageName( creature, frameId ) );
            }

            for ( uint32_t frameId = 0; frameId < adventureMapFramesPerMonster; ++frameId ) {
                names.emplace_back( getCustomCreatureMapImageName( creature, frameId ) );
            }

            for ( uint32_t frameId = 0; frameId < creature.missileFrameCount; ++frameId ) {
                names.emplace_back( getCustomCreatureMissileImageName( creature, frameId ) );
            }

            names.emplace_back( getCustomCreatureIconImageName( creature ) );
            names.emplace_back( getCustomCreaturePortraitImageName( creature ) );

            const MonsterData & monsterData = getMonsterData( creature.monsterId );

            // Every shooting creature must have missile images, their ICN ID and a sound of shooting.
            assert( ( monsterData.battleStats.shots > 0 ) == ( creature.missileFrameCount > 0 ) );
            assert( ( monsterData.battleStats.shots > 0 ) == ( creature.missileIcnId != ICN::UNKNOWN ) );
            assert( monsterData.battleStats.shots == 0 || monsterData.sounds.rangeAttack != M82::UNKNOWN );

            names.emplace_back( monsterData.binFileName );

            const MonsterSound & sounds = monsterData.sounds;
            for ( const int soundId :
                  { sounds.meleeAttack, sounds.death, sounds.movement, sounds.wince, sounds.rangeAttack, sounds.takeoff, sounds.landing, sounds.explosion } ) {
                // A custom creature is allowed to use sounds from the original game.
                if ( soundId != M82::UNKNOWN && M82::isCustomCreatureSound( soundId ) ) {
                    names.emplace_back( M82::GetString( soundId ) );
                }
            }
        }

        return names;
    }
}
