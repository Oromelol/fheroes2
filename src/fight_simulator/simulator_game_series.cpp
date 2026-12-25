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

#include "simulator_game_series.h"

#include <algorithm>
#include <cassert>
#include <cstdint>
#include <string>
#include <utility>

#include "rand.h"
#include "simulator_armies.h"

namespace
{
    using namespace Simulator;

    // Returns the groups of factions which play against each other in one round. Every faction is in the same number of groups.
    std::vector<std::vector<int>> getGroups( const std::vector<int> & factions, const size_t groupSize, const uint64_t seed )
    {
        assert( groupSize >= 2 && groupSize <= factions.size() );

        std::vector<std::vector<int>> result;

        if ( groupSize == 2 ) {
            for ( size_t i = 0; i < factions.size(); ++i ) {
                for ( size_t j = i + 1; j < factions.size(); ++j ) {
                    result.push_back( { factions[i], factions[j] } );
                }
            }

            return result;
        }

        // There are too many possible groups of this size, so every round has other ones.
        std::vector<int> shuffledFactions = factions;
        Rand::PCG32 gen( seed );
        Rand::shuffle( shuffledFactions.begin(), shuffledFactions.end(), gen );

        // If everyone plays then there is only one group.
        const size_t groupCount = groupSize == factions.size() ? 1 : factions.size();

        for ( size_t i = 0; i < groupCount; ++i ) {
            std::vector<int> & group = result.emplace_back();
            for ( size_t j = 0; j < groupSize; ++j ) {
                group.push_back( shuffledFactions[( i + j ) % shuffledFactions.size()] );
            }
        }

        return result;
    }
}

namespace Simulator
{
    std::vector<GameRecord> playGames( const Options & options, TaskRunner & runner )
    {
        std::vector<GameRecord> records;
        size_t groupId = 0;

        for ( int round = 0; round < options.rounds; ++round ) {
            for ( size_t mapId = 0; mapId < options.maps.size(); ++mapId ) {
                const GameMap & map = options.maps[mapId];
                const std::string roundName = getMapName( map ) + '/' + std::to_string( round );

                for ( std::vector<int> group : getGroups( options.factions, map.players, getTaskSeed( options.seed, roundName ) ) ) {
                    std::string groupName = roundName;
                    for ( const int race : group ) {
                        groupName += '/' + getFactionName( race );
                    }

                    for ( size_t turn = 0; turn < group.size(); ++turn ) {
                        GameRecord & record = records.emplace_back();
                        record.mapId = mapId;
                        record.groupId = groupId;

                        record.task.map = map;
                        record.task.mapSeed = static_cast<uint32_t>( getTaskSeed( options.seed, groupName + "/map" ) );
                        record.task.seed = getTaskSeed( options.seed, groupName + "/game/" + std::to_string( turn ) );
                        record.task.difficulty = options.difficulty;
                        record.task.maxDays = options.maxDays;
                        record.task.factions = group;

                        std::rotate( group.begin(), group.begin() + 1, group.end() );
                    }

                    ++groupId;
                }
            }
        }

        std::vector<GameTask> tasks;
        tasks.reserve( records.size() );
        for ( const GameRecord & record : records ) {
            tasks.push_back( record.task );
        }

        std::vector<GameResult> results = runner.run( "Playing whole games", tasks );
        for ( size_t i = 0; i < records.size(); ++i ) {
            records[i].result = std::move( results[i] );
        }

        return records;
    }
}
