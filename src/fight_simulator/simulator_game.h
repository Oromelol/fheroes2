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
    // Every faction has 6 dwellings.
    constexpr int dwellingCount{ 6 };

    struct GameMap
    {
        // The path to a map. If it is empty then a random map is generated.
        std::string path;
        // The width and the height of a random map.
        int size{ 0 };
        // The number of players. It is always equal to the number of players of the map.
        int players{ 0 };
    };

    // A whole game between computer players.
    struct GameTask
    {
        GameMap map;
        // The same seed always gives the same random map.
        uint32_t mapSeed{ 0 };
        // Everything else that is random in the game.
        uint64_t seed{ 0 };
        int difficulty{ 0 };
        // The game is over without a winner after this day.
        int maxDays{ 0 };
        // The factions in the order of the starting positions of the map.
        std::vector<int> factions;
    };

    // The state of a kingdom at the end of a week.
    struct KingdomState
    {
        double income{ 0 };
        double gold{ 0 };
        double armyStrength{ 0 };
        double castles{ 0 };
        double mines{ 0 };
        double bestHeroLevel{ 0 };
    };

    struct PlayerResult
    {
        // Several players survive if the time is over.
        bool isSurvivor{ false };
        // The last day in the game.
        int lastDay{ 0 };
        // The days when the dwellings were built in the first castle, or 0 for those which were never built.
        std::array<int, dwellingCount> dwellingDays{};
        // There are no states for the time after the defeat.
        std::vector<KingdomState> weeks;
    };

    struct GameResult
    {
        int days{ 0 };
        // In the order of the starting positions.
        std::vector<PlayerResult> players;
    };

    // Returns the number of players of a map, or 0 if it is not possible to play on it.
    int getPlayerCount( const std::string & mapPath );

    // Prepares the game engine for whole games: no graphics, sounds or original game files are needed. It must be called once, before any other work with the engine.
    void initEngineForGames();

    // Plays a game. The result depends only on the task. Throws an exception if it is not possible to use the map.
    GameResult playGame( const GameTask & task );

    void writeGameTask( std::ostream & os, const GameTask & task );
    void writeGameResult( std::ostream & os, const GameResult & result );

    bool readGameTask( std::istream & is, GameTask & task );
    bool readGameResult( std::istream & is, GameResult & result );
}
