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
#include <iosfwd>
#include <string>
#include <vector>

namespace Simulator
{
    // The number of creatures is a fraction because armies are scaled up and down. It is randomly rounded up or down for every battle.
    struct Stack
    {
        int monsterId{ 0 };
        double count{ 0 };
    };

    struct Side
    {
        // The faction of the hero who leads the army. Race::NONE means that there is no hero.
        int heroRace{ 0 };
        std::vector<Stack> stacks;
    };

    // The conditions which are the same for all battles of a task.
    struct Conditions
    {
        int heroLevel{ 0 };
        // Heroes only have the primary skills that they gained with their levels, and know all the spells of their mage guild.
        bool isPlainHeroes{ false };
        // Heroes know a random selection of spells of a mage guild of this level.
        int mageGuildLevel{ 0 };
        // Heroes know exactly the given spells.
        bool isFixedSpells{ false };
        std::vector<int> spells;
        // The first side always attacks, and the other side defends a castle.
        bool isSiege{ false };
        // Both armies are multiplied by this value.
        double multiplier{ 1 };
    };

    struct Task
    {
        enum class Type : int
        {
            // Let the armies fight as they are and count the wins.
            WIN_RATE,
            // Change the sizes of the armies after each battle until both win equally often, to find out how much stronger one of them is.
            WORTH
        };

        Type type{ Type::WIN_RATE };
        int battles{ 0 };
        uint64_t seed{ 0 };
        Conditions conditions;
        std::array<Side, 2> sides;
    };

    struct TaskResult
    {
        int battles{ 0 };
        // The number of battles won by the first side.
        int wins{ 0 };
        // The number of battles that were stopped because nobody was able to win. The defender is considered to be the winner of such battles.
        int stalemates{ 0 };
        // Only for tasks of the WORTH type: the natural logarithm of the ratio by which the first side is stronger than the second one.
        double worth{ 0 };
    };

    // The stats of a monster that can be changed for a test.
    enum class Stat : int
    {
        ATTACK,
        DEFENSE,
        DAMAGE_MIN,
        DAMAGE_MAX,
        HEALTH,
        SPEED,
        SHOTS,
        GROWTH,
        GOLD
    };

    struct StatChange
    {
        int monsterId{ 0 };
        Stat stat{ Stat::ATTACK };
        uint32_t value{ 0 };
    };

    uint32_t getStat( const int monsterId, const Stat stat );

    // Returns false if the value is not possible.
    bool applyStatChange( const StatChange & change );

    // Prepares the game engine for battles: no graphics, sounds or original game files are needed. It must be called once, before any other work with the engine.
    void initEngineForBattles();

    // Runs all battles of the task. The result depends only on the task.
    TaskResult runTask( const Task & task );

    void writeStatChange( std::ostream & os, const StatChange & change );
    void writeTask( std::ostream & os, const Task & task );
    void writeTaskResult( std::ostream & os, const TaskResult & result );

    bool readStatChange( std::istream & is, StatChange & change );
    bool readTask( std::istream & is, Task & task );
    bool readTaskResult( std::istream & is, TaskResult & result );
}
