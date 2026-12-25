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

#include <cstdint>
#include <string>
#include <vector>

#include "simulator_armies.h"
#include "simulator_battle.h"

namespace Simulator
{
    struct CustomArmy
    {
        std::string name;
        Side side;
    };

    struct Options
    {
        std::vector<int> factions;
        std::vector<CustomArmy> armies;

        std::vector<Stage> stages;
        // Whether the amount of gold is limited.
        std::vector<bool> goldModes{ false, true };
        // Whether armies are led by heroes.
        std::vector<bool> heroModes{ false, true };

        // 0 means that the level depends on the stage of the game.
        int heroLevel{ 0 };
        bool isPlainHeroes{ false };
        bool isFixedSpells{ false };
        std::vector<int> spells;

        bool isSiegeTested{ false };
        bool areUnitsTested{ true };

        // The number of battles for each measurement of each pair of armies.
        int battles{ 100 };
        uint32_t seed{ 1 };
        int jobs{ 1 };

        std::vector<StatChange> statChanges;

        std::string reportPath{ "fight-report.md" };
        std::string csvPath;

        bool isHelpRequested{ false };
        bool isListRequested{ false };

        // The options as they were given, to be shown in the report.
        std::string commandLine;
    };

    // Throws an exception with an explanation for the user if there is something wrong with the options.
    Options parseOptions( const std::vector<std::string> & arguments );

    void printHelp();
}
