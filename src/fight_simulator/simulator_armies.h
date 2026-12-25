/***************************************************************************
 *   fheroes2: https://github.com/ihhub/fheroes2                           *
 *   Copyright (C) 2025 - 2026                                             *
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
#include <string>
#include <vector>

#include "simulator_battle.h"

namespace Simulator
{
    enum class Stage : int
    {
        EARLY,
        MIDDLE,
        LATE
    };

    constexpr std::array<Stage, 3> allStages{ Stage::EARLY, Stage::MIDDLE, Stage::LATE };

    const char * getStageName( const Stage stage );

    // The level that heroes usually have at the given stage of the game.
    int getHeroLevel( const Stage stage );

    // The level of the mage guild which heroes learned their spells from.
    int getMageGuildLevel( const Stage stage );

    // The amount of gold for an army when there is not enough of it to hire everyone.
    int getGoldLimit( const Stage stage );

    // The first six factions are the ones of the original game.
    bool isOriginalFaction( const int race );

    std::string getFactionName( const int race );
    std::string getMonsterName( const int monsterId );

    // A faction can also be found by the name of its hero class. Names are not sensitive to the case, spaces and punctuation marks. These functions return 0 if nothing
    // has this name.
    int findFaction( const std::string & name );
    int findMonster( const std::string & name );
    int findSpell( const std::string & name );

    // Returns the basic or the best version of the creature that is hired by the given faction. The level is from 1 to 6.
    int getCreature( const int race, const int level, const bool isUpgraded );

    // Returns the total cost of an army.
    double getCost( const std::vector<Stack> & stacks );

    std::string getArmyDescription( const std::vector<Stack> & stacks );

    // Returns the army which seems to be the strongest one of the given faction, according to the engine's estimations of the strength of creatures.
    std::vector<Stack> getReferenceArmy( const int race, const Stage stage, const bool isGoldLimited );

    // Returns different armies which a sensible player of the given faction could have. The best one must be found by fighting.
    std::vector<std::vector<Stack>> getPossibleArmies( const int race, const Stage stage, const bool isGoldLimited );
}
