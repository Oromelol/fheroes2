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

#include "simulator_report.h"

#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <cstddef>
#include <functional>
#include <iomanip>
#include <ostream>
#include <sstream>
#include <string>
#include <utility>

#include "monster_info.h"
#include "race.h"
#include "simulator_armies.h"
#include "simulator_battle.h"

namespace
{
    using namespace Simulator;

    // Participants whose worth is outside of the range of the reference ones by less than this share are not worth mentioning.
    constexpr double tolerance{ 0.05 };

    // The natural logarithms of the worths of all participants.
    struct Ratings
    {
        std::vector<double> values;
        // The standard error of these values.
        double noise{ 0 };
    };

    struct Range
    {
        double min{ 0 };
        double max{ 0 };
    };

    double getSquare( const double value )
    {
        return value * value;
    }

    size_t getMeasurementCount( const Tournament & tournament )
    {
        return tournament.pairs.empty() ? 0 : tournament.pairs.front().worths.size();
    }

    // Finds ratings so that the difference of the ratings of any two participants is as close as possible to the measured one. The average rating of the
    // reference participants is 0. The other participants are only compared with the reference ones.
    std::vector<double> getRatings( const Tournament & tournament, const std::vector<bool> & isReference,
                                    const std::function<double( const Tournament::Pair & )> & getWorth )
    {
        const size_t count = isReference.size();
        std::vector<double> ratings( count, 0 );

        // The measurements of creatures do not include pairs from the same faction, so there is no simple formula.
        for ( int iteration = 0; iteration < 200; ++iteration ) {
            std::vector<double> sums( count, 0 );
            std::vector<int> opponents( count, 0 );

            for ( const Tournament::Pair & pair : tournament.pairs ) {
                const double worth = getWorth( pair );

                if ( isReference[pair.second] ) {
                    sums[pair.first] += ratings[pair.second] + worth;
                    ++opponents[pair.first];
                }
                if ( isReference[pair.first] ) {
                    sums[pair.second] += ratings[pair.first] - worth;
                    ++opponents[pair.second];
                }
            }

            double referenceSum = 0;
            int referenceCount = 0;

            for ( size_t i = 0; i < count; ++i ) {
                const double target = opponents[i] > 0 ? sums[i] / opponents[i] : 0;
                // Moving only half of the way prevents endless jumps from one side to the other.
                ratings[i] = isReference[i] ? ( ratings[i] + target ) / 2 : target;

                if ( isReference[i] ) {
                    referenceSum += ratings[i];
                    ++referenceCount;
                }
            }

            for ( double & rating : ratings ) {
                rating -= referenceSum / std::max( referenceCount, 1 );
            }
        }

        return ratings;
    }

    double getMeanWorth( const Tournament::Pair & pair )
    {
        double sum = 0;
        for ( const double worth : pair.worths ) {
            sum += worth;
        }

        return sum / static_cast<double>( pair.worths.size() );
    }

    // Estimates the standard error of the ratings by comparing the independent measurements with each other.
    double getNoise( const std::vector<std::vector<double>> & ratingsPerMeasurement )
    {
        const size_t measurements = ratingsPerMeasurement.size();
        if ( measurements < 2 ) {
            return 0;
        }

        const size_t count = ratingsPerMeasurement.front().size();

        double sum = 0;
        for ( size_t i = 0; i < count; ++i ) {
            double mean = 0;
            for ( const std::vector<double> & ratings : ratingsPerMeasurement ) {
                mean += ratings[i] / static_cast<double>( measurements );
            }

            for ( const std::vector<double> & ratings : ratingsPerMeasurement ) {
                sum += getSquare( ratings[i] - mean ) / static_cast<double>( measurements - 1 );
            }
        }

        return std::sqrt( sum / static_cast<double>( count * measurements ) );
    }

    // The mean ratings from the given tournaments. All of them must have the same participants.
    Ratings getMeanRatings( const std::vector<const Tournament *> & tournaments, const std::vector<bool> & isReference )
    {
        Ratings result;
        result.values.assign( isReference.size(), 0 );

        double noiseSum = 0;

        for ( const Tournament * tournament : tournaments ) {
            const std::vector<double> ratings = getRatings( *tournament, isReference, getMeanWorth );
            for ( size_t i = 0; i < ratings.size(); ++i ) {
                result.values[i] += ratings[i] / static_cast<double>( tournaments.size() );
            }

            std::vector<std::vector<double>> ratingsPerMeasurement;
            for ( size_t i = 0; i < getMeasurementCount( *tournament ); ++i ) {
                ratingsPerMeasurement.push_back( getRatings( *tournament, isReference, [i]( const Tournament::Pair & pair ) { return pair.worths[i]; } ) );
            }

            noiseSum += getSquare( getNoise( ratingsPerMeasurement ) );
        }

        if ( !tournaments.empty() ) {
            result.noise = std::sqrt( noiseSum ) / static_cast<double>( tournaments.size() );
        }

        return result;
    }

    // In sieges the participants have two ratings: for the attack and for the defense.
    std::array<Ratings, 2> getSiegeRatings( const std::vector<const Tournament *> & tournaments, const std::vector<bool> & isReference )
    {
        const size_t count = isReference.size();

        const auto getSideRatings = [&]( const Tournament & tournament, const bool isAttack, const std::function<double( const Tournament::Pair & )> & getWorth ) {
            // Everyone fights against the same opponents except for themselves, so the ratings of the opponents matter as well.
            std::array<std::vector<double>, 2> ratings{ std::vector<double>( count, 0 ), std::vector<double>( count, 0 ) };

            for ( int iteration = 0; iteration < 100; ++iteration ) {
                for ( const size_t side : { 0, 1 } ) {
                    std::vector<double> sums( count, 0 );
                    std::vector<int> opponents( count, 0 );

                    for ( const Tournament::Pair & pair : tournament.pairs ) {
                        const size_t self = side == 0 ? pair.first : pair.second;
                        const size_t opponent = side == 0 ? pair.second : pair.first;
                        if ( !isReference[opponent] ) {
                            continue;
                        }

                        sums[self] += ratings[1 - side][opponent] + ( side == 0 ? getWorth( pair ) : -getWorth( pair ) );
                        ++opponents[self];
                    }

                    double referenceSum = 0;
                    int referenceCount = 0;
                    for ( size_t i = 0; i < count; ++i ) {
                        ratings[side][i] = opponents[i] > 0 ? sums[i] / opponents[i] : 0;
                        if ( isReference[i] ) {
                            referenceSum += ratings[side][i];
                            ++referenceCount;
                        }
                    }
                    // The advantage of the castle is the same for everyone, so it does not matter here.
                    for ( double & rating : ratings[side] ) {
                        rating -= referenceSum / std::max( referenceCount, 1 );
                    }
                }
            }

            return ratings[isAttack ? 0 : 1];
        };

        std::array<Ratings, 2> result;

        for ( const size_t side : { 0, 1 } ) {
            result[side].values.assign( count, 0 );
            double noiseSum = 0;

            for ( const Tournament * tournament : tournaments ) {
                const std::vector<double> ratings = getSideRatings( *tournament, side == 0, getMeanWorth );
                for ( size_t i = 0; i < count; ++i ) {
                    result[side].values[i] += ratings[i] / static_cast<double>( tournaments.size() );
                }

                std::vector<std::vector<double>> ratingsPerMeasurement;
                for ( size_t i = 0; i < getMeasurementCount( *tournament ); ++i ) {
                    ratingsPerMeasurement.push_back( getSideRatings( *tournament, side == 0, [i]( const Tournament::Pair & pair ) { return pair.worths[i]; } ) );
                }

                noiseSum += getSquare( getNoise( ratingsPerMeasurement ) );
            }

            if ( !tournaments.empty() ) {
                result[side].noise = std::sqrt( noiseSum ) / static_cast<double>( tournaments.size() );
            }
        }

        return result;
    }

    Range getReferenceRange( const std::vector<double> & values, const std::vector<bool> & isReference )
    {
        Range range{ HUGE_VAL, -HUGE_VAL };

        for ( size_t i = 0; i < values.size(); ++i ) {
            if ( isReference[i] ) {
                range.min = std::min( range.min, values[i] );
                range.max = std::max( range.max, values[i] );
            }
        }

        return range;
    }

    // Returns a positive value if the participant is too strong, a negative value if it is too weak, or 0 if it is within the range.
    double getDeviation( const double value, const Range & range, const double noise )
    {
        const double margin = std::log( 1 + tolerance ) + 2 * noise;

        if ( value > range.max + margin ) {
            return value - range.max;
        }
        if ( value < range.min - margin ) {
            return value - range.min;
        }

        return 0;
    }

    int getPercent( const double value )
    {
        return static_cast<int>( std::lround( value * 100 ) );
    }

    std::string getWorthText( const double logarithm )
    {
        return std::to_string( getPercent( std::exp( logarithm ) ) );
    }

    std::string getDeviationText( const double deviation )
    {
        return std::to_string( std::abs( getPercent( std::exp( std::fabs( deviation ) ) - 1 ) ) )
               + ( deviation > 0 ? "% above the strongest original" : "% below the weakest original" );
    }

    std::string getNoiseText( const double noise )
    {
        // This is the plus-minus sign in UTF-8.
        return "\xC2\xB1" + std::to_string( std::max( getPercent( std::exp( 2 * noise ) - 1 ), 1 ) ) + '%';
    }

    void writeRow( std::ostream & os, const std::vector<std::string> & cells )
    {
        for ( const std::string & cell : cells ) {
            os << "| " << cell << ' ';
        }
        os << "|\n";
    }

    void writeHeader( std::ostream & os, const std::vector<std::string> & cells )
    {
        writeRow( os, cells );
        for ( size_t i = 0; i < cells.size(); ++i ) {
            os << ( i == 0 ? "|---" : "|--:" );
        }
        os << "|\n";
    }

    std::vector<bool> getReferenceFactions( const std::vector<int> & factions )
    {
        std::vector<bool> result;
        for ( const int race : factions ) {
            result.push_back( isOriginalFaction( race ) );
        }

        // Without all six original factions there is nothing to compare with, so the average of all factions is used instead.
        if ( std::count( result.begin(), result.end(), true ) < 6 ) {
            result.assign( result.size(), true );
        }

        return result;
    }

    struct FactionColumn
    {
        std::string name;
        Ratings ratings;
        Range range;
    };

    std::vector<const Tournament *> selectTournaments( const std::vector<Tournament> & tournaments, const std::function<bool( const Tournament & )> & isSuitable )
    {
        std::vector<const Tournament *> result;
        for ( const Tournament & tournament : tournaments ) {
            if ( isSuitable( tournament ) ) {
                result.push_back( &tournament );
            }
        }

        return result;
    }

    std::vector<FactionColumn> getFactionColumns( const Options & options, const std::vector<Tournament> & tournaments )
    {
        const std::vector<bool> isReference = getReferenceFactions( options.factions );

        std::vector<FactionColumn> columns;

        const auto addColumn = [&]( const std::string & name, const std::function<bool( const Tournament & )> & isSuitable ) {
            const std::vector<const Tournament *> selected
                = selectTournaments( tournaments, [&isSuitable]( const Tournament & item ) { return !item.isSiege && isSuitable( item ); } );
            if ( selected.empty() ) {
                return;
            }

            FactionColumn column;
            column.name = name;
            column.ratings = getMeanRatings( selected, isReference );
            column.range = getReferenceRange( column.ratings.values, isReference );
            columns.push_back( std::move( column ) );
        };

        addColumn( "Overall", []( const Tournament & ) { return true; } );

        if ( options.stages.size() > 1 ) {
            for ( const Stage stage : options.stages ) {
                std::string name = getStageName( stage );
                name.front() = static_cast<char>( std::toupper( static_cast<unsigned char>( name.front() ) ) );
                addColumn( name, [stage]( const Tournament & item ) { return item.stage == stage; } );
            }
        }
        if ( options.goldModes.size() > 1 ) {
            addColumn( "Unlimited gold", []( const Tournament & item ) { return !item.isGoldLimited; } );
            addColumn( "Limited gold", []( const Tournament & item ) { return item.isGoldLimited; } );
        }
        if ( options.heroModes.size() > 1 ) {
            addColumn( "No heroes", []( const Tournament & item ) { return !item.hasHeroes; } );
            addColumn( "Heroes", []( const Tournament & item ) { return item.hasHeroes; } );
        }

        const std::vector<const Tournament *> sieges = selectTournaments( tournaments, []( const Tournament & item ) { return item.isSiege; } );
        if ( !sieges.empty() ) {
            const std::array<Ratings, 2> ratings = getSiegeRatings( sieges, isReference );
            columns.push_back( { "Attacking a castle", ratings[0], getReferenceRange( ratings[0].values, isReference ) } );
            columns.push_back( { "Defending a castle", ratings[1], getReferenceRange( ratings[1].values, isReference ) } );
        }

        return columns;
    }

    struct UnitRating
    {
        int race{ 0 };
        int monsterId{ 0 };
        // Each, per week of growth and per gold.
        std::array<double, 3> values{};
        std::array<double, 3> deviations{};
    };

    struct UnitTable
    {
        int level{ 0 };
        double noise{ 0 };
        std::vector<UnitRating> units;
    };

    std::vector<UnitTable> getUnitTables( const std::vector<UnitTournament> & tournaments )
    {
        std::vector<UnitTable> tables;

        for ( const UnitTournament & current : tournaments ) {
            std::vector<int> factions;
            for ( const auto & [race, monsterId] : current.units ) {
                if ( std::find( factions.begin(), factions.end(), race ) == factions.end() ) {
                    factions.push_back( race );
                }
            }

            const bool hasAllOriginals = std::count_if( factions.begin(), factions.end(), isOriginalFaction ) == 6;

            std::vector<bool> isReference;
            for ( const auto & [race, monsterId] : current.units ) {
                isReference.push_back( isOriginalFaction( race ) );
            }

            if ( std::count( isReference.begin(), isReference.end(), true ) < 2 ) {
                // Only new factions are tested, so there is nothing to compare with.
                continue;
            }

            UnitTable & table = tables.emplace_back();
            table.level = current.level;

            const Ratings ratings = getMeanRatings( { &current.tournament }, isReference );
            table.noise = ratings.noise;

            std::array<std::vector<double>, 3> values;
            values[0] = ratings.values;
            for ( size_t i = 0; i < current.units.size(); ++i ) {
                const fheroes2::MonsterGeneralStats & stats = fheroes2::getMonsterData( current.units[i].second ).generalStats;
                values[1].push_back( ratings.values[i] + std::log( stats.baseGrowth ) );
                values[2].push_back( ratings.values[i] - std::log( stats.cost.gold ) );
            }

            for ( const auto & [race, monsterId] : current.units ) {
                UnitRating & unit = table.units.emplace_back();
                unit.race = race;
                unit.monsterId = monsterId;
            }

            for ( size_t type = 0; type < values.size(); ++type ) {
                double mean = 0;
                for ( size_t i = 0; i < values[type].size(); ++i ) {
                    if ( isReference[i] ) {
                        mean += values[type][i] / static_cast<double>( std::count( isReference.begin(), isReference.end(), true ) );
                    }
                }
                for ( double & value : values[type] ) {
                    value -= mean;
                }

                const Range range = getReferenceRange( values[type], isReference );
                for ( size_t i = 0; i < values[type].size(); ++i ) {
                    table.units[i].values[type] = values[type][i];
                    table.units[i].deviations[type] = hasAllOriginals ? getDeviation( values[type][i], range, ratings.noise ) : 0;
                }
            }

            std::stable_sort( table.units.begin(), table.units.end(),
                              []( const UnitRating & left, const UnitRating & right ) { return left.values[0] > right.values[0]; } );
        }

        return tables;
    }

    std::string getUnitDeviationText( const UnitRating & unit )
    {
        const std::array<const char *, 3> names{ "each", "per week of growth", "per gold" };

        std::string result;
        for ( size_t type = 0; type < names.size(); ++type ) {
            if ( std::fabs( unit.deviations[type] ) > 0 ) {
                result += ( result.empty() ? "" : "; " ) + std::string( names[type] ) + ' ' + getDeviationText( unit.deviations[type] );
            }
        }

        return result;
    }

    bool isEveryOriginalFactionTested( const Options & options )
    {
        return std::count_if( options.factions.begin(), options.factions.end(), isOriginalFaction ) == 6;
    }

    void writeFindings( std::ostream & os, const Options & options, const std::vector<FactionColumn> & columns, const std::vector<UnitTable> & unitTables )
    {
        if ( !isEveryOriginalFactionTested( options ) ) {
            os << "Not all of the six original factions were tested, so there is no range to compare with. The average of the tested factions is 100.\n";
            return;
        }

        if ( std::all_of( options.factions.begin(), options.factions.end(), isOriginalFaction ) ) {
            os << "Only the original factions were tested. They define the range, so none of them can be outside of it.\n";
            return;
        }

        std::vector<std::string> lines;
        for ( size_t i = 0; i < options.factions.size(); ++i ) {
            for ( const FactionColumn & column : columns ) {
                const double deviation = getDeviation( column.ratings.values[i], column.range, column.ratings.noise );
                if ( std::fabs( deviation ) > 0 ) {
                    lines.push_back( getFactionName( options.factions[i] ) + " (" + column.name + "): " + getWorthText( column.ratings.values[i] ) + ", "
                                     + getDeviationText( deviation ) );
                }
            }
        }

        if ( lines.empty() ) {
            os << "All factions are within the range of the original ones.\n";
        }
        else {
            os << "Factions outside of the range of the original ones:\n\n";
            for ( const std::string & line : lines ) {
                os << "- " << line << '\n';
            }
        }

        if ( unitTables.empty() ) {
            return;
        }

        os << '\n';

        lines.clear();
        for ( const UnitTable & table : unitTables ) {
            for ( const UnitRating & unit : table.units ) {
                const std::string text = getUnitDeviationText( unit );
                if ( !text.empty() ) {
                    lines.push_back( getMonsterName( unit.monsterId ) + " (" + getFactionName( unit.race ) + ", level " + std::to_string( table.level ) + "): " + text );
                }
            }
        }

        if ( lines.empty() ) {
            os << "All creatures are within the range of the original ones of their level.\n";
        }
        else {
            os << "Creatures outside of the range of the original ones of their level:\n\n";
            for ( const std::string & line : lines ) {
                os << "- " << line << '\n';
            }
        }
    }

    void writeWorthTable( std::ostream & os, const Options & options, const std::vector<FactionColumn> & columns )
    {
        std::vector<std::string> cells{ "Faction" };
        for ( const FactionColumn & column : columns ) {
            cells.push_back( column.name );
        }
        writeHeader( os, cells );

        for ( size_t i = 0; i < options.factions.size(); ++i ) {
            cells = { getFactionName( options.factions[i] ) };
            for ( const FactionColumn & column : columns ) {
                const bool isOutside
                    = isEveryOriginalFactionTested( options ) && std::fabs( getDeviation( column.ratings.values[i], column.range, column.ratings.noise ) ) > 0;
                const std::string text = getWorthText( column.ratings.values[i] );
                cells.push_back( isOutside ? "**" + text + "**" : text );
            }
            writeRow( os, cells );
        }

        if ( isEveryOriginalFactionTested( options ) ) {
            cells = { "*Range of the original factions*" };
            for ( const FactionColumn & column : columns ) {
                cells.push_back( getWorthText( column.range.min ) + " to " + getWorthText( column.range.max ) );
            }
            writeRow( os, cells );
        }

        cells = { "*Precision*" };
        for ( const FactionColumn & column : columns ) {
            cells.push_back( getNoiseText( column.ratings.noise ) );
        }
        writeRow( os, cells );
    }

    // Every row shows how often the participant wins against the others.
    void writeWinRateTable( std::ostream & os, const std::vector<std::string> & names, const std::vector<const Tournament *> & tournaments )
    {
        const size_t count = names.size();

        const bool isSiege = tournaments.front()->isSiege;

        std::vector<std::vector<double>> winRates( count, std::vector<double>( count, 0 ) );
        for ( const Tournament * tournament : tournaments ) {
            for ( const Tournament::Pair & pair : tournament->pairs ) {
                winRates[pair.first][pair.second] += pair.winRate / static_cast<double>( tournaments.size() );
                if ( !isSiege ) {
                    winRates[pair.second][pair.first] += ( 1 - pair.winRate ) / static_cast<double>( tournaments.size() );
                }
            }
        }

        std::vector<std::string> cells{ isSiege ? "Attacker / defender" : "" };
        cells.insert( cells.end(), names.begin(), names.end() );
        cells.emplace_back( "Average" );
        writeHeader( os, cells );

        for ( size_t i = 0; i < count; ++i ) {
            cells = { names[i] };

            double sum = 0;
            for ( size_t j = 0; j < count; ++j ) {
                cells.push_back( i == j ? "" : std::to_string( getPercent( winRates[i][j] ) ) + '%' );
                sum += winRates[i][j];
            }

            cells.push_back( std::to_string( getPercent( sum / static_cast<double>( count - 1 ) ) ) + '%' );
            writeRow( os, cells );
        }
    }

    std::string getCaseTitle( const Tournament & tournament )
    {
        std::string title = getStageName( tournament.stage );
        title.front() = static_cast<char>( std::toupper( static_cast<unsigned char>( title.front() ) ) );
        title += tournament.isGoldLimited ? ", limited gold" : ", unlimited gold";

        if ( tournament.isSiege ) {
            title += ", siege";
        }
        else {
            title += tournament.hasHeroes ? ", heroes" : ", no heroes";
        }

        return title;
    }

    std::vector<std::string> getFactionNames( const Options & options )
    {
        std::vector<std::string> names;
        for ( const int race : options.factions ) {
            names.push_back( getFactionName( race ) );
        }

        return names;
    }

    std::vector<std::string> getArmyNames( const Options & options )
    {
        std::vector<std::string> names;
        for ( const CustomArmy & army : options.armies ) {
            names.push_back( army.name );
        }

        return names;
    }

    void writeArmyTournament( std::ostream & os, const Options & options, const Tournament & tournament )
    {
        for ( const Tournament::Pair & pair : tournament.pairs ) {
            const std::string & first = options.armies[pair.first].name;
            const std::string & second = options.armies[pair.second].name;

            const double worth = getMeanWorth( pair );
            const bool isFirstStronger = worth >= 0;
            const int percent = getPercent( std::exp( std::fabs( worth ) ) - 1 );

            os << "- " << first << ( tournament.isSiege ? " attacks the castle of " : " against " ) << second << ": " << getPercent( pair.winRate ) << "% wins. ";
            if ( percent == 0 ) {
                os << "Both are equally strong.\n";
            }
            else {
                os << "To be equal, " << ( isFirstStronger ? second : first ) << " would need an army that is " << percent << "% bigger in relation to the other one.\n";
            }
        }
    }

    void writeFactionReport( std::ostream & os, const Options & options, const Results & results )
    {
        const std::vector<FactionColumn> columns = getFactionColumns( options, results.factionTournaments );
        const std::vector<UnitTable> unitTables = getUnitTables( results.unitTournaments );

        os << "## Summary\n\n";
        writeFindings( os, options, columns, unitTables );

        os << "\n## Strength of factions\n\n"
           << "The average " << ( isEveryOriginalFactionTested( options ) ? "of the original factions" : "of the tested factions" )
           << " is 100. A faction with 120 is as strong as an average faction with an army that is 20% bigger.";
        if ( isEveryOriginalFactionTested( options ) ) {
            os << " Bold values are outside of the range of the original factions by more than " << getPercent( tolerance ) << "% and the precision.";
        }
        os << "\n\n";
        writeWorthTable( os, options, columns );
        os << "\nThe precision only covers the luck in battles. With another seed the simulator may choose other armies, which can move single values by up to about 5%.\n";

        const std::vector<std::string> names = getFactionNames( options );

        os << "\n## Win rates\n\n"
           << "How often the faction in the row wins against the faction in the column, on average over all tested conditions. "
           << "A small difference in strength is enough for a big difference in win rates.\n\n";
        const std::vector<const Tournament *> battles = selectTournaments( results.factionTournaments, []( const Tournament & item ) { return !item.isSiege; } );
        writeWinRateTable( os, names, battles );

        if ( !unitTables.empty() ) {
            os << "\n## Creatures\n\n"
               << "The average creature of the original factions at every level is 100. \"Per week\" takes the weekly growth into account, and \"per gold\" the price.\n";

            for ( const UnitTable & table : unitTables ) {
                os << "\n### Level " << table.level << "\n\nPrecision: " << getNoiseText( table.noise ) << "\n\n";
                writeHeader( os, { "Creature", "Faction", "Each", "Per week", "Per gold", "Outside of the range" } );

                for ( const UnitRating & unit : table.units ) {
                    std::vector<std::string> cells{ getMonsterName( unit.monsterId ), getFactionName( unit.race ) };
                    for ( size_t type = 0; type < unit.values.size(); ++type ) {
                        const std::string text = getWorthText( unit.values[type] );
                        cells.push_back( std::fabs( unit.deviations[type] ) > 0 ? "**" + text + "**" : text );
                    }
                    cells.push_back( getUnitDeviationText( unit ) );
                    writeRow( os, cells );
                }
            }
        }

        os << "\n## Armies\n\nThe simulator lets several possible armies of every faction fight and picks the best one.\n";
        for ( const ChosenArmies & chosen : results.chosenArmies ) {
            os << "\n### " << getStageName( chosen.stage ) << " stage, "
               << ( chosen.isGoldLimited ? std::to_string( getGoldLimit( chosen.stage ) ) + " gold" : std::string( "unlimited gold" ) ) << "\n\n";
            writeHeader( os, { "Faction", "Army", "Gold" } );

            for ( size_t i = 0; i < options.factions.size(); ++i ) {
                writeRow( os, { getFactionName( options.factions[i] ), getArmyDescription( chosen.armies[i] ),
                                std::to_string( std::lround( getCost( chosen.armies[i] ) ) ) } );
            }
        }

        if ( results.factionTournaments.size() > 1 ) {
            os << "\n## Win rates under every condition\n";
            for ( const Tournament & tournament : results.factionTournaments ) {
                os << "\n### " << getCaseTitle( tournament ) << "\n\n";
                writeWinRateTable( os, names, { &tournament } );
            }
        }
    }
}

namespace Simulator
{
    void writeReport( std::ostream & os, const Options & options, const Results & results, const TaskRunner & runner )
    {
        os << "# Fight simulator report\n\n"
           << "Options: `" << ( options.commandLine.empty() ? "none" : options.commandLine ) << "`, seed " << options.seed << ".\n\n"
           << runner.getBattleCount() << " battles in " << std::lround( runner.getSeconds() ) << " seconds with " << runner.getJobs()
           << " processes: " << std::lround( static_cast<double>( runner.getBattleCount() ) / std::max( runner.getSeconds(), 0.001 ) * 60 ) << " battles per minute. "
           << runner.getStalemateCount() << " of them had no winner and count as a victory of the defender.\n\n";

        if ( !options.statChanges.empty() ) {
            os << "Changed stats: ";
            for ( const StatChange & change : options.statChanges ) {
                static const std::array<const char *, 9> names{ "attack", "defense", "minimum damage", "maximum damage", "health", "speed", "shots", "growth", "gold" };

                os << ( &change == &options.statChanges.front() ? "" : ", " ) << getMonsterName( change.monsterId ) << ' ' << names[static_cast<size_t>( change.stat )]
                   << ' ' << change.value;
            }
            os << ".\n\n";
        }

        if ( options.armies.empty() ) {
            writeFactionReport( os, options, results );
            return;
        }

        os << "## Armies\n\n";
        writeHeader( os, { "Name", "Army", "Gold" } );
        for ( const CustomArmy & army : options.armies ) {
            writeRow( os, { army.name, getArmyDescription( army.side.stacks ), std::to_string( std::lround( getCost( army.side.stacks ) ) ) } );
        }

        for ( const Tournament & tournament : results.armyTournaments ) {
            os << "\n## Win rates\n\n";
            writeWinRateTable( os, getArmyNames( options ), { &tournament } );
            os << "\n## Strength\n\n";
            writeArmyTournament( os, options, tournament );
        }
    }

    void writeSummary( std::ostream & os, const Options & options, const Results & results )
    {
        for ( const Tournament & tournament : results.armyTournaments ) {
            writeArmyTournament( os, options, tournament );
        }

        if ( !results.factionTournaments.empty() ) {
            const std::vector<FactionColumn> columns = getFactionColumns( options, results.factionTournaments );

            os << "Strength of factions, the average is 100:\n";
            for ( size_t i = 0; i < options.factions.size(); ++i ) {
                os << "  " << std::left << std::setw( 14 ) << getFactionName( options.factions[i] ) << std::right << std::setw( 4 )
                   << getWorthText( columns.front().ratings.values[i] ) << '\n';
            }
            os << '\n';

            writeFindings( os, options, columns, getUnitTables( results.unitTournaments ) );
        }
    }

    void writeCsv( std::ostream & os, const Options & options, const Results & results )
    {
        os << "type,stage,gold,first,second,first_win_rate,first_worth\n";

        const auto writeTournament = [&os]( const std::string & type, const Tournament & tournament, const std::string & stage, const std::string & gold,
                                            const std::vector<std::string> & names, const bool hasWinRate ) {
            for ( const Tournament::Pair & pair : tournament.pairs ) {
                os << type << ',' << stage << ',' << gold << ",\"" << names[pair.first] << "\",\"" << names[pair.second] << "\",";
                if ( hasWinRate ) {
                    os << pair.winRate;
                }
                os << ',' << std::exp( getMeanWorth( pair ) ) << '\n';
            }
        };

        for ( const Tournament & tournament : results.factionTournaments ) {
            const std::string type = tournament.isSiege ? "siege" : ( tournament.hasHeroes ? "heroes" : "no heroes" );
            writeTournament( type, tournament, getStageName( tournament.stage ), tournament.isGoldLimited ? "limited" : "unlimited", getFactionNames( options ), true );
        }

        for ( const UnitTournament & current : results.unitTournaments ) {
            std::vector<std::string> names;
            for ( const auto & [race, monsterId] : current.units ) {
                names.push_back( getMonsterName( monsterId ) );
            }

            writeTournament( "creatures", current.tournament, "", "", names, false );
        }

        for ( const Tournament & tournament : results.armyTournaments ) {
            writeTournament( tournament.isSiege ? "siege" : "armies", tournament, "", "", getArmyNames( options ), true );
        }
    }

    void writeCreatureList( std::ostream & os )
    {
        const std::array<std::pair<const char *, Stat>, 9> columns{ { { "Attack", Stat::ATTACK },
                                                                      { "Defense", Stat::DEFENSE },
                                                                      { "Min", Stat::DAMAGE_MIN },
                                                                      { "Max", Stat::DAMAGE_MAX },
                                                                      { "Health", Stat::HEALTH },
                                                                      { "Speed", Stat::SPEED },
                                                                      { "Shots", Stat::SHOTS },
                                                                      { "Growth", Stat::GROWTH },
                                                                      { "Gold", Stat::GOLD } } };

        for ( const int race : Race::playableRaces ) {
            const std::string faction = getFactionName( race );
            const std::string heroClass = Race::String( race );

            os << faction;
            if ( faction != heroClass ) {
                os << " (hero class: " << heroClass << ')';
            }
            os << '\n' << "  " << std::left << std::setw( 24 ) << "Creature" << std::right;
            for ( const auto & [name, stat] : columns ) {
                os << std::setw( 8 ) << name;
            }
            os << '\n';

            for ( int level = 1; level <= 6; ++level ) {
                const int basic = getCreature( race, level, false );
                const int best = getCreature( race, level, true );

                for ( int monsterId = basic; monsterId <= best; ++monsterId ) {
                    os << "  " << std::left << std::setw( 24 ) << getMonsterName( monsterId ) << std::right;
                    for ( const auto & [name, stat] : columns ) {
                        os << std::setw( 8 ) << getStat( monsterId, stat );
                    }
                    os << '\n';
                }
            }

            os << '\n';
        }
    }
}
