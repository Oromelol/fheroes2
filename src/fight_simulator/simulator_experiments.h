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

#include <cstddef>
#include <utility>
#include <vector>

#include "simulator_armies.h"
#include "simulator_options.h"
#include "simulator_runner.h"

namespace Simulator
{
    // The measurements of how participants (factions, armies or creatures) fight against each other under the same conditions.
    struct Tournament
    {
        struct Pair
        {
            size_t first{ 0 };
            size_t second{ 0 };
            // The share of battles won by the first participant with the original sizes of the armies.
            double winRate{ 0 };
            // Independent measurements of the natural logarithm of the ratio by which the first participant is stronger.
            std::vector<double> worths;
        };

        Stage stage{ Stage::EARLY };
        bool isGoldLimited{ false };
        bool hasHeroes{ false };
        // In every pair, the first participant attacks a castle and the second one defends it.
        bool isSiege{ false };

        std::vector<Pair> pairs;
    };

    struct ChosenArmies
    {
        Stage stage{ Stage::EARLY };
        bool isGoldLimited{ false };
        // In the order of the factions.
        std::vector<std::vector<Stack>> armies;
    };

    struct UnitTournament
    {
        int level{ 0 };
        // Pairs of a faction and its creature.
        std::vector<std::pair<int, int>> units;
        Tournament tournament;
    };

    // Finds the best armies that every faction can have.
    std::vector<ChosenArmies> chooseArmies( const Options & options, TaskRunner & runner );

    std::vector<Tournament> runFactionTournaments( const Options & options, const std::vector<ChosenArmies> & armies, TaskRunner & runner );

    std::vector<UnitTournament> runUnitTournaments( const Options & options, TaskRunner & runner );

    // The armies fight exactly as they were given.
    Tournament runArmyTournament( const Options & options, TaskRunner & runner );
}
