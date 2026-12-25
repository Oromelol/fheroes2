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
            { Monster::SWORDSMAN, "sentinel", 54, ICN::MONH0005, 0, ICN::UNKNOWN },
            { Monster::MASTER_SWORDSMAN, "high_sentinel", 54, ICN::MONH0006, 0, ICN::UNKNOWN },
            { Monster::PALADIN, "dawnwarden", 56, ICN::MONH0009, 0, ICN::UNKNOWN },
            { Monster::CRUSADER, "dawn_herald", 56, ICN::MONH0010, 0, ICN::UNKNOWN },
            { Monster::THORNSHELL, "thornshell", 30, ICN::PORTRAIT_THORNSHELL, 0, ICN::UNKNOWN },
            { Monster::CINDERLING, "cinderling", 42, ICN::MONH_CINDERLING, 0, ICN::UNKNOWN },
            { Monster::CHAINGUARD, "chainguard", 45, ICN::MONH_CHAINGUARD, 0, ICN::UNKNOWN },
            { Monster::IRON_CHAINGUARD, "iron_chainguard", 45, ICN::MONH_IRON_CHAINGUARD, 0, ICN::UNKNOWN },
            { Monster::EMBER_BAT, "ember_bat", 52, ICN::MONH_EMBER_BAT, 0, ICN::UNKNOWN },
            { Monster::KILN, "kiln", 56, ICN::MONH_KILN, 7, ICN::MISSILE_KILN },
            { Monster::GREAT_KILN, "great_kiln", 56, ICN::MONH_GREAT_KILN, 7, ICN::MISSILE_GREAT_KILN },
            { Monster::MAGMA_SCORPION, "magma_scorpion", 46, ICN::MONH_MAGMA_SCORPION, 0, ICN::UNKNOWN },
            { Monster::TYRANT, "tyrant", 43, ICN::MONH_TYRANT, 0, ICN::UNKNOWN },
            { Monster::CROWNED_TYRANT, "crowned_tyrant", 43, ICN::MONH_CROWNED_TYRANT, 0, ICN::UNKNOWN },
            { Monster::PEBBLING, "pebbling", 57, ICN::MONH_PEBBLING, 7, ICN::MISSILE_PEBBLING },
            { Monster::TIDEWALKER, "tidewalker", 46, ICN::MONH_TIDEWALKER, 0, ICN::UNKNOWN },
            { Monster::GREAT_TIDEWALKER, "great_tidewalker", 46, ICN::MONH_GREAT_TIDEWALKER, 0, ICN::UNKNOWN },
            { Monster::GALEWING, "galewing", 57, ICN::MONH_GALEWING, 0, ICN::UNKNOWN },
            { Monster::FIREBRAND, "firebrand", 55, ICN::MONH_FIREBRAND, 7, ICN::MISSILE_FIREBRAND },
            { Monster::WHITE_FIREBRAND, "white_firebrand", 55, ICN::MONH_WHITE_FIREBRAND, 7, ICN::MISSILE_WHITE_FIREBRAND },
            { Monster::THUNDERHEAD, "thunderhead", 47, ICN::MONH_THUNDERHEAD, 0, ICN::UNKNOWN },
            { Monster::DORMANT_PRIMORDIAL, "dormant_primordial", 52, ICN::MONH_DORMANT_PRIMORDIAL, 0, ICN::UNKNOWN },
            { Monster::PRIMORDIAL, "primordial", 52, ICN::MONH_PRIMORDIAL, 0, ICN::UNKNOWN },
            { Monster::LAMPLIGHTER, "lamplighter", 47, ICN::MONH_LAMPLIGHTER, 0, ICN::UNKNOWN },
            { Monster::OUTRIDER, "outrider", 62, ICN::MONH_OUTRIDER, 7, ICN::MISSILE_OUTRIDER },
            { Monster::FAR_OUTRIDER, "far_outrider", 62, ICN::MONH_FAR_OUTRIDER, 7, ICN::MISSILE_FAR_OUTRIDER },
            { Monster::MOORHORN, "moorhorn", 46, ICN::MONH_MOORHORN, 0, ICN::UNKNOWN },
            { Monster::SHADE, "shade", 54, ICN::MONH_SHADE, 0, ICN::UNKNOWN },
            { Monster::DUSKWRAITH, "duskwraith", 54, ICN::MONH_DUSKWRAITH, 0, ICN::UNKNOWN },
            { Monster::LANCER, "lancer", 46, ICN::MONH_LANCER, 0, ICN::UNKNOWN },
            { Monster::BANNERET, "banneret", 46, ICN::MONH_BANNERET, 0, ICN::UNKNOWN },
            { Monster::CAIRN_KING, "cairn_king", 50, ICN::MONH_CAIRN_KING, 0, ICN::UNKNOWN },
            { Monster::HIGH_CAIRN_KING, "high_cairn_king", 50, ICN::MONH_HIGH_CAIRN_KING, 0, ICN::UNKNOWN },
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
