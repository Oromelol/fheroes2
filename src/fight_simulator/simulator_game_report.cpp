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

#include "simulator_game_report.h"

#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <cstddef>
#include <functional>
#include <iomanip>
#include <iterator>
#include <ostream>
#include <string>
#include <utility>

#include "rand.h"
#include "simulator_armies.h"
#include "simulator_game.h"
#include "simulator_markdown.h"

namespace
{
    using namespace Simulator;

    // The number of imaginary repetitions of all games that are used to find out how much the results depend on luck.
    constexpr int resampleCount{ 2000 };

    // A faction is only considered to be out of the range if this share of the imaginary repetitions says so.
    constexpr double requiredCertainty{ 0.95 };

    // This is the plus-minus sign in UTF-8.
    const std::string plusMinus{ "\xC2\xB1" };

    // Everyone's part of the victories in a group of games in which the same factions swap their starting positions, or in many of such groups.
    struct Score
    {
        std::vector<double> wins;
        // The number of victories which an average faction would have.
        std::vector<double> expectedWins;

        explicit Score( const size_t factionCount )
            : wins( factionCount, 0 )
            , expectedWins( factionCount, 0 )
        {
            // Do nothing.
        }

        void add( const Score & other )
        {
            for ( size_t i = 0; i < wins.size(); ++i ) {
                wins[i] += other.wins[i];
                expectedWins[i] += other.expectedWins[i];
            }
        }

        // The average faction has the value 1.
        double getValue( const size_t faction ) const
        {
            return expectedWins[faction] > 0 ? wins[faction] / expectedWins[faction] : 0;
        }
    };

    struct Estimate
    {
        std::vector<double> values;
        // The true value is within this distance from the measured one with the probability of 95%.
        std::vector<double> margins;
        // The shares of the imaginary repetitions in which a faction is better than the best original one, or worse than the worst one.
        std::vector<double> aboveRange;
        std::vector<double> belowRange;
    };

    int getPercent( const double value )
    {
        return static_cast<int>( std::lround( value * 100 ) );
    }

    std::string getNumber( const double value, const int digits )
    {
        const double factor = std::pow( 10, digits );
        const int64_t rounded = std::llround( value * factor );

        std::string text = std::to_string( rounded / static_cast<int64_t>( factor ) );
        if ( digits > 0 ) {
            text += '.' + std::to_string( rounded % static_cast<int64_t>( factor ) );
        }

        return text;
    }

    size_t getFactionId( const Options & options, const int race )
    {
        const auto iter = std::find( options.factions.begin(), options.factions.end(), race );
        assert( iter != options.factions.end() );

        return static_cast<size_t>( iter - options.factions.begin() );
    }

    int getSurvivorCount( const GameResult & result )
    {
        return static_cast<int>( std::count_if( result.players.begin(), result.players.end(), []( const PlayerResult & player ) { return player.isSurvivor; } ) );
    }

    // All survivors share the victory equally.
    double getVictoryShare( const GameResult & result, const size_t position )
    {
        return result.players[position].isSurvivor ? 1.0 / getSurvivorCount( result ) : 0;
    }

    // Returns the scores of all groups of games on the given map.
    std::vector<Score> getGroupScores( const Options & options, const std::vector<GameRecord> & records, const size_t mapId )
    {
        std::vector<Score> scores;
        size_t lastGroupId = 0;

        for ( const GameRecord & record : records ) {
            if ( record.mapId != mapId ) {
                continue;
            }

            if ( scores.empty() || record.groupId != lastGroupId ) {
                scores.emplace_back( options.factions.size() );
                lastGroupId = record.groupId;
            }

            for ( size_t i = 0; i < record.task.factions.size(); ++i ) {
                const size_t faction = getFactionId( options, record.task.factions[i] );
                scores.back().wins[faction] += getVictoryShare( record.result, i );
                scores.back().expectedWins[faction] += 1.0 / static_cast<double>( record.task.factions.size() );
            }
        }

        return scores;
    }

    std::pair<double, double> getOriginalRange( const Options & options, const std::vector<double> & values )
    {
        std::pair<double, double> range{ HUGE_VAL, -HUGE_VAL };

        for ( size_t i = 0; i < values.size(); ++i ) {
            if ( isOriginalFaction( options.factions[i] ) ) {
                range.first = std::min( range.first, values[i] );
                range.second = std::max( range.second, values[i] );
            }
        }

        return range;
    }

    // Every map has the same weight. The precision is estimated with the bootstrap method: groups of games are randomly chosen from the played ones again and again.
    // Games of the same group are not independent from each other because they are played on the same map, so the groups are never divided.
    Estimate getEstimate( const Options & options, const std::vector<std::vector<Score>> & scoresPerMap )
    {
        const size_t factionCount = options.factions.size();

        const auto getValues = [&]( const std::function<size_t( const size_t, const size_t )> & chooseGroup ) {
            std::vector<double> values( factionCount, 0 );

            for ( const std::vector<Score> & scores : scoresPerMap ) {
                Score total( factionCount );
                for ( size_t i = 0; i < scores.size(); ++i ) {
                    total.add( scores[chooseGroup( i, scores.size() )] );
                }

                for ( size_t i = 0; i < factionCount; ++i ) {
                    values[i] += total.getValue( i ) / static_cast<double>( scoresPerMap.size() );
                }
            }

            return values;
        };

        Estimate result;
        result.values = getValues( []( const size_t i, const size_t /* count */ ) { return i; } );
        result.aboveRange.assign( factionCount, 0 );
        result.belowRange.assign( factionCount, 0 );

        std::vector<double> squareSums( factionCount, 0 );

        Rand::PCG32 gen( options.seed );
        for ( int resample = 0; resample < resampleCount; ++resample ) {
            const std::vector<double> values
                = getValues( [&gen]( const size_t /* i */, const size_t count ) { return Rand::GetWithGen( 0, static_cast<uint32_t>( count - 1 ), gen ); } );
            const auto [min, max] = getOriginalRange( options, values );

            for ( size_t i = 0; i < factionCount; ++i ) {
                const double difference = values[i] - result.values[i];
                squareSums[i] += difference * difference;

                result.aboveRange[i] += ( values[i] > max ? 1.0 : 0.0 ) / resampleCount;
                result.belowRange[i] += ( values[i] < min ? 1.0 : 0.0 ) / resampleCount;
            }
        }

        for ( const double squareSum : squareSums ) {
            result.margins.push_back( 1.96 * std::sqrt( squareSum / resampleCount ) );
        }

        return result;
    }

    struct GameColumn
    {
        std::string name;
        // The number of players, or 0 if the column is about different maps.
        int players{ 0 };
        Estimate estimate;
    };

    std::vector<GameColumn> getColumns( const Options & options, const std::vector<GameRecord> & records )
    {
        std::vector<std::vector<Score>> scoresPerMap;
        for ( size_t mapId = 0; mapId < options.maps.size(); ++mapId ) {
            scoresPerMap.push_back( getGroupScores( options, records, mapId ) );
        }

        std::vector<GameColumn> columns;
        columns.push_back( { "Overall", 0, getEstimate( options, scoresPerMap ) } );

        for ( size_t mapId = 0; mapId < options.maps.size(); ++mapId ) {
            columns.push_back( { getMapName( options.maps[mapId] ), options.maps[mapId].players, getEstimate( options, { scoresPerMap[mapId] } ) } );
        }

        return columns;
    }

    bool isEveryOriginalFactionTested( const Options & options )
    {
        return std::count_if( options.factions.begin(), options.factions.end(), isOriginalFaction ) == 6;
    }

    void writeFindings( std::ostream & os, const Options & options, const Estimate & overall )
    {
        if ( !isEveryOriginalFactionTested( options ) || std::all_of( options.factions.begin(), options.factions.end(), isOriginalFaction ) ) {
            return;
        }

        const auto [min, max] = getOriginalRange( options, overall.values );

        for ( size_t i = 0; i < options.factions.size(); ++i ) {
            if ( isOriginalFaction( options.factions[i] ) ) {
                continue;
            }

            const double value = overall.values[i];
            const bool isAbove = value > max;
            const double certainty = isAbove ? overall.aboveRange[i] : overall.belowRange[i];

            os << "- " << getFactionName( options.factions[i] ) << ' ' << getPercent( value ) << ": ";
            if ( !isAbove && !( value < min ) ) {
                os << "within the range of the original factions (" << getPercent( min ) << " to " << getPercent( max ) << ")";
            }
            else {
                os << ( isAbove ? "wins more often than the best original faction (" : "wins less often than the worst original faction (" )
                   << getPercent( isAbove ? max : min ) << "), " << ( certainty >= requiredCertainty ? "" : "but this can still be luck, " ) << "certainty "
                   << getPercent( certainty ) << '%';
            }
            os << ".\n";
        }
    }

    void writeVictoryTable( std::ostream & os, const Options & options, const std::vector<GameColumn> & columns )
    {
        std::vector<std::string> header{ "Faction" };
        for ( const GameColumn & column : columns ) {
            header.push_back( column.name );
        }
        writeTableHeader( os, header );

        for ( size_t i = 0; i < options.factions.size(); ++i ) {
            std::vector<std::string> row{ getFactionName( options.factions[i] ) };
            for ( const GameColumn & column : columns ) {
                // The first column compares with the average, and the others are shares of games.
                const double factor = column.players == 0 ? 1 : 1.0 / column.players;
                row.push_back( std::to_string( getPercent( column.estimate.values[i] * factor ) ) + ( column.players == 0 ? " " : "% " ) + plusMinus
                               + std::to_string( std::max( getPercent( column.estimate.margins[i] * factor ), 1 ) ) );
            }
            writeTableRow( os, row );
        }

        std::vector<std::string> row{ "*Average*" };
        for ( const GameColumn & column : columns ) {
            row.push_back( column.players == 0 ? "100" : std::to_string( getPercent( 1.0 / column.players ) ) + '%' );
        }
        writeTableRow( os, row );
    }

    void writeDuelTable( std::ostream & os, const Options & options, const std::vector<GameRecord> & records )
    {
        const size_t count = options.factions.size();
        std::vector<std::vector<double>> wins( count, std::vector<double>( count, 0 ) );
        std::vector<std::vector<int>> games( count, std::vector<int>( count, 0 ) );

        for ( const GameRecord & record : records ) {
            if ( record.task.factions.size() != 2 ) {
                continue;
            }

            for ( const size_t position : { 0, 1 } ) {
                const size_t self = getFactionId( options, record.task.factions[position] );
                const size_t opponent = getFactionId( options, record.task.factions[1 - position] );
                wins[self][opponent] += getVictoryShare( record.result, position );
                ++games[self][opponent];
            }
        }

        const auto hasGames = [&games]( const std::vector<int> & row ) { return std::any_of( row.begin(), row.end(), []( const int value ) { return value > 0; } ); };
        if ( std::none_of( games.begin(), games.end(), hasGames ) ) {
            return;
        }

        os << "\n## Duels\n\n"
           << "How often the faction in the row wins against the faction in the column in games for two players. Every value is based on " << games[0][1]
           << " games, so it is only precise to about " << plusMinus << getPercent( 1.96 * 0.5 / std::sqrt( std::max( games[0][1], 1 ) ) ) << "%.\n\n";

        std::vector<std::string> header{ "" };
        for ( const int race : options.factions ) {
            header.push_back( getFactionName( race ) );
        }
        writeTableHeader( os, header );

        for ( size_t i = 0; i < count; ++i ) {
            std::vector<std::string> row{ getFactionName( options.factions[i] ) };
            for ( size_t j = 0; j < count; ++j ) {
                row.push_back( games[i][j] == 0 ? "" : std::to_string( getPercent( wins[i][j] / games[i][j] ) ) + '%' );
            }
            writeTableRow( os, row );
        }
    }

    // Calls the function for every player of the faction.
    void forEachPlayer( const std::vector<GameRecord> & records, const int race, const std::function<void( const PlayerResult & )> & function )
    {
        for ( const GameRecord & record : records ) {
            for ( size_t i = 0; i < record.task.factions.size(); ++i ) {
                if ( record.task.factions[i] == race ) {
                    function( record.result.players[i] );
                }
            }
        }
    }

    void writeGrowthTables( std::ostream & os, const Options & options, const std::vector<GameRecord> & records )
    {
        os << "\n## Money and growth\n\n"
           << "The averages of all kingdoms which were still in the game at the end of the week. The army is the total strength of all troops of the kingdom according to the "
           << "estimation of the game itself, and the average faction has 100.\n";

        for ( const size_t week : { 2, 4, 8 } ) {
            struct Row
            {
                KingdomState sum;
                int count{ 0 };
            };

            std::vector<Row> rows( options.factions.size() );
            double armySum = 0;
            int factionCount = 0;

            for ( size_t i = 0; i < rows.size(); ++i ) {
                Row & row = rows[i];

                forEachPlayer( records, options.factions[i], [&row, week]( const PlayerResult & player ) {
                    if ( player.weeks.size() < week ) {
                        return;
                    }

                    const KingdomState & state = player.weeks[week - 1];
                    row.sum.income += state.income;
                    row.sum.gold += state.gold;
                    row.sum.armyStrength += state.armyStrength;
                    row.sum.castles += state.castles;
                    row.sum.mines += state.mines;
                    row.sum.bestHeroLevel += state.bestHeroLevel;
                    ++row.count;
                } );

                if ( row.count > 0 ) {
                    armySum += row.sum.armyStrength / row.count;
                    ++factionCount;
                }
            }

            if ( factionCount == 0 ) {
                continue;
            }

            os << "\n### Week " << week << "\n\n";
            writeTableHeader( os, { "Faction", "Army", "Gold per day", "Unspent gold", "Castles and towns", "Mines", "Level of the best hero", "Kingdoms" } );

            for ( size_t i = 0; i < rows.size(); ++i ) {
                const Row & row = rows[i];
                if ( row.count == 0 ) {
                    continue;
                }

                const double count = row.count;
                writeTableRow( os, { getFactionName( options.factions[i] ), std::to_string( getPercent( row.sum.armyStrength / count / ( armySum / factionCount ) ) ),
                                     getNumber( row.sum.income / count, 0 ), getNumber( row.sum.gold / count, 0 ), getNumber( row.sum.castles / count, 1 ),
                                     getNumber( row.sum.mines / count, 1 ), getNumber( row.sum.bestHeroLevel / count, 1 ), std::to_string( row.count ) } );
            }
        }
    }

    void writeDwellingTable( std::ostream & os, const Options & options, const std::vector<GameRecord> & records )
    {
        os << "\n## Dwellings\n\n"
           << "The day when the dwelling is ready in the first castle in a typical game (the median). A dash means that it is not built in more than a half of the games.\n\n";

        std::vector<std::string> header{ "Faction" };
        for ( int level = 1; level <= dwellingCount; ++level ) {
            header.push_back( "Level " + std::to_string( level ) );
        }
        writeTableHeader( os, header );

        for ( const int race : options.factions ) {
            std::vector<std::string> row{ getFactionName( race ) };

            for ( size_t level = 0; level < dwellingCount; ++level ) {
                std::vector<int> days;
                forEachPlayer( records, race, [&days, level, &options]( const PlayerResult & player ) {
                    const int day = player.dwellingDays[level];
                    days.push_back( day > 0 ? day : options.maxDays + 1 );
                } );

                std::sort( days.begin(), days.end() );
                const int median = days.empty() ? options.maxDays + 1 : days[days.size() / 2];
                row.push_back( median > options.maxDays ? "-" : std::to_string( median ) );
            }

            writeTableRow( os, row );
        }
    }

    void writeGameChecks( std::ostream & os, const Options & options, const std::vector<GameRecord> & records )
    {
        os << "\n## About the games\n\n";
        writeTableHeader( os, { "Map", "Games", "Typical length in days", "Without a winner", "Victories per starting position" } );

        for ( size_t mapId = 0; mapId < options.maps.size(); ++mapId ) {
            std::vector<int> days;
            int gamesWithoutWinner = 0;
            std::vector<double> wins( options.maps[mapId].players, 0 );

            for ( const GameRecord & record : records ) {
                if ( record.mapId != mapId ) {
                    continue;
                }

                days.push_back( record.result.days );
                if ( getSurvivorCount( record.result ) != 1 ) {
                    ++gamesWithoutWinner;
                }

                for ( size_t i = 0; i < wins.size(); ++i ) {
                    wins[i] += getVictoryShare( record.result, i );
                }
            }

            assert( !days.empty() );
            std::sort( days.begin(), days.end() );

            const double count = static_cast<double>( days.size() );

            std::string positions;
            for ( const double value : wins ) {
                positions += ( positions.empty() ? "" : ", " ) + std::to_string( getPercent( value / count ) ) + '%';
            }

            writeTableRow( os, { getMapName( options.maps[mapId] ), std::to_string( days.size() ), std::to_string( days[days.size() / 2] ),
                                 std::to_string( getPercent( gamesWithoutWinner / count ) ) + '%', positions } );
        }

        os << "\nEvery faction starts equally often at every position of every map, so an advantage of a position does not change the results. "
           << "If a game ends without a winner then all survivors share the victory.\n";
    }
}

namespace Simulator
{
    void writeGameReport( std::ostream & os, const Options & options, const std::vector<GameRecord> & records, const TaskRunner & runner )
    {
        os << "# Whole game simulator report\n\n"
           << "Options: `" << options.commandLine << "`, seed " << options.seed << ".\n\n"
           << records.size() << " games in " << std::lround( runner.getSeconds() ) << " seconds with " << runner.getJobs() << " processes. "
           << "The computer played for everyone from the first day until only one player was left.\n\n";

        writeChangedStats( os, options.statChanges );

        const std::vector<GameColumn> columns = getColumns( options, records );

        os << "## Victories\n\n"
           << "The overall value of an average faction is 100, and a faction with 120 wins 20% more often than that. The other columns show the share of won games. "
           << "The values after " << plusMinus << " show the precision: the true value is within this distance with the probability of 95%.\n\n";
        writeVictoryTable( os, options, columns );
        os << '\n';
        writeFindings( os, options, columns.front().estimate );

        writeDuelTable( os, options, records );
        writeGrowthTables( os, options, records );
        writeDwellingTable( os, options, records );
        writeGameChecks( os, options, records );
    }

    void writeGameSummary( std::ostream & os, const Options & options, const std::vector<GameRecord> & records )
    {
        const Estimate overall = getColumns( options, records ).front().estimate;

        os << "Victories in whole games, the average is 100:\n";
        for ( size_t i = 0; i < options.factions.size(); ++i ) {
            os << "  " << std::left << std::setw( 14 ) << getFactionName( options.factions[i] ) << std::right << std::setw( 4 ) << getPercent( overall.values[i] )
               << "  +/- " << getPercent( overall.margins[i] ) << '\n';
        }
        os << '\n';

        writeFindings( os, options, overall );
    }

    void writeGameCsv( std::ostream & os, const Options & options, const std::vector<GameRecord> & records )
    {
        os << "map,map_seed,group,game,position,faction,victory,last_day,game_days";
        for ( int level = 1; level <= dwellingCount; ++level ) {
            os << ",dwelling_" << level;
        }

        constexpr std::array<size_t, 6> weeks{ 1, 2, 4, 6, 8, 12 };
        for ( const size_t week : weeks ) {
            for ( const char * name : { "income", "gold", "army", "castles", "mines", "hero_level" } ) {
                os << ",week_" << week << '_' << name;
            }
        }
        os << '\n';

        for ( size_t gameId = 0; gameId < records.size(); ++gameId ) {
            const GameRecord & record = records[gameId];

            for ( size_t i = 0; i < record.task.factions.size(); ++i ) {
                const PlayerResult & player = record.result.players[i];

                os << '"' << getMapName( options.maps[record.mapId] ) << "\"," << record.task.mapSeed << ',' << record.groupId << ',' << gameId << ',' << i + 1 << ",\""
                   << getFactionName( record.task.factions[i] ) << "\"," << getVictoryShare( record.result, i ) << ',' << player.lastDay << ',' << record.result.days;

                for ( const int day : player.dwellingDays ) {
                    os << ',';
                    if ( day > 0 ) {
                        os << day;
                    }
                }

                for ( const size_t week : weeks ) {
                    if ( player.weeks.size() < week ) {
                        os << ",,,,,,";
                        continue;
                    }

                    const KingdomState & state = player.weeks[week - 1];
                    os << ',' << state.income << ',' << state.gold << ',' << state.armyStrength << ',' << state.castles << ',' << state.mines << ','
                       << state.bestHeroLevel;
                }
                os << '\n';
            }
        }
    }
}
