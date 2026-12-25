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

#include "simulator_experiments.h"

#include <algorithm>
#include <cassert>
#include <cmath>
#include <cstddef>
#include <functional>
#include <iterator>
#include <numeric>
#include <utility>

#include "monster_info.h"
#include "race.h"

namespace
{
    using namespace Simulator;

    // Long tasks are divided into parts of this size, so they can run at the same time.
    constexpr int battlesPerTask{ 50 };

    // Armies without heroes are multiplied by this value, because with a few creatures the result depends on luck too much. Heroes change the balance
    // between creatures and spells, so armies with heroes must have a natural size.
    constexpr double multiplierWithoutHeroes{ 10 };

    // The total strength of an army of equal creatures when single creatures are compared.
    constexpr double unitArmyStrength{ 6000 };

    // Every task needs its own seed that depends only on the meaning of the task. Then the results of a pair of armies do not change when other pairs are
    // added or removed, or when the battles are distributed differently between processes.
    uint64_t getSeed( const uint32_t globalSeed, const std::string & name )
    {
        uint64_t hash = 0xCBF29CE484222325ULL;

        const auto add = [&hash]( const uint8_t value ) {
            hash ^= value;
            hash *= 0x100000001B3ULL;
        };

        for ( int shift = 0; shift < 32; shift += 8 ) {
            add( static_cast<uint8_t>( globalSeed >> shift ) );
        }
        for ( const char c : name ) {
            add( static_cast<uint8_t>( c ) );
        }

        return hash;
    }

    std::string getCaseName( const Stage stage, const bool isGoldLimited, const bool hasHeroes )
    {
        return std::string( getStageName( stage ) ) + ( isGoldLimited ? "/limited" : "/unlimited" ) + ( hasHeroes ? "/heroes" : "/no heroes" );
    }

    Conditions getConditions( const Options & options, const Stage stage, const bool hasHeroes )
    {
        Conditions conditions;

        if ( hasHeroes ) {
            conditions.heroLevel = options.heroLevel > 0 ? options.heroLevel : getHeroLevel( stage );
            conditions.isPlainHeroes = options.isPlainHeroes;
            conditions.mageGuildLevel = getMageGuildLevel( stage );
            conditions.isFixedSpells = options.isFixedSpells;
            conditions.spells = options.spells;
        }
        else {
            conditions.multiplier = multiplierWithoutHeroes;
        }

        return conditions;
    }

    // Collects the tasks for many tournaments, so all of them can run together, and puts the results into the right places.
    class Schedule final
    {
    public:
        explicit Schedule( const uint32_t seed )
            : _seed( seed )
        {
            // Do nothing.
        }

        void add( const Task & task, const std::string & name, std::function<void( const TaskResult & )> onResult )
        {
            _tasks.push_back( task );
            _tasks.back().seed = getSeed( _seed, name );
            _onResults.push_back( std::move( onResult ) );
        }

        // Adds all measurements for a pair. The pair must exist until the end of the schedule's work.
        void addPair( Tournament::Pair & pair, Task task, const std::string & name, const int battles, const bool isWinRateNeeded )
        {
            // At least 2 measurements are needed to estimate their precision.
            const int worthTasks = std::max( battles / battlesPerTask, 2 );
            pair.worths.resize( worthTasks );

            task.type = Task::Type::WORTH;
            for ( int i = 0; i < worthTasks; ++i ) {
                task.battles = battles / worthTasks;
                add( task, name + "/worth/" + std::to_string( i ), [&pair, i]( const TaskResult & result ) { pair.worths[i] = result.worth; } );
            }

            if ( !isWinRateNeeded ) {
                return;
            }

            task.type = Task::Type::WIN_RATE;
            for ( int i = 0; i * battlesPerTask < battles; ++i ) {
                task.battles = std::min( battlesPerTask, battles - i * battlesPerTask );
                add( task, name + "/win rate/" + std::to_string( i ), [&pair, battles]( const TaskResult & result ) { pair.winRate += 1.0 * result.wins / battles; } );
            }
        }

        void run( const std::string & description, TaskRunner & runner )
        {
            const std::vector<TaskResult> results = runner.run( description, _tasks );

            for ( size_t i = 0; i < results.size(); ++i ) {
                _onResults[i]( results[i] );
            }

            _tasks.clear();
            _onResults.clear();
        }

    private:
        const uint32_t _seed;
        std::vector<Task> _tasks;
        std::vector<std::function<void( const TaskResult & )>> _onResults;
    };

    double getMean( const std::vector<double> & values )
    {
        return values.empty() ? 0 : std::accumulate( values.begin(), values.end(), 0.0 ) / static_cast<double>( values.size() );
    }
}

namespace Simulator
{
    std::vector<ChosenArmies> chooseArmies( const Options & options, TaskRunner & runner )
    {
        struct Candidate
        {
            size_t caseId{ 0 };
            size_t factionId{ 0 };
            size_t armyId{ 0 };
            std::vector<Stack> stacks;
            std::vector<double> worths;
        };

        // The opponents are always the same, so the chosen armies do not depend on the tested factions.
        std::vector<int> opponents;
        std::copy_if( Race::playableRaces.begin(), Race::playableRaces.end(), std::back_inserter( opponents ), isOriginalFaction );

        std::vector<ChosenArmies> cases;
        std::vector<Candidate> candidates;

        for ( const Stage stage : options.stages ) {
            for ( const bool isGoldLimited : options.goldModes ) {
                ChosenArmies & newCase = cases.emplace_back();
                newCase.stage = stage;
                newCase.isGoldLimited = isGoldLimited;
                newCase.armies.resize( options.factions.size() );

                for ( size_t factionId = 0; factionId < options.factions.size(); ++factionId ) {
                    const std::vector<std::vector<Stack>> armies = getPossibleArmies( options.factions[factionId], stage, isGoldLimited );
                    assert( !armies.empty() );

                    for ( size_t armyId = 0; armyId < armies.size(); ++armyId ) {
                        candidates.push_back( { cases.size() - 1, factionId, armyId, armies[armyId], {} } );
                    }
                }
            }
        }

        // It takes a lot of battles to compare all armies precisely. The first round only sorts out the bad ones.
        struct Round
        {
            int battlesPerOpponent;
            size_t winners;
        };

        const std::array<Round, 2> rounds{ { { 6, 5 }, { 18, 1 } } };

        for ( size_t roundId = 0; roundId < rounds.size(); ++roundId ) {
            const Round & round = rounds[roundId];

            Schedule schedule( options.seed );

            // The candidates of the same faction and case are always next to each other.
            const auto getGroupEnd = [&candidates]( const size_t begin ) {
                size_t end = begin;
                while ( end < candidates.size() && candidates[end].caseId == candidates[begin].caseId && candidates[end].factionId == candidates[begin].factionId ) {
                    ++end;
                }
                return end;
            };

            for ( size_t begin = 0; begin < candidates.size(); begin = getGroupEnd( begin ) ) {
                const size_t end = getGroupEnd( begin );
                if ( end - begin <= round.winners ) {
                    // There is nothing to choose from in this round.
                    continue;
                }

                for ( size_t i = begin; i < end; ++i ) {
                    Candidate & candidate = candidates[i];
                    const ChosenArmies & currentCase = cases[candidate.caseId];

                    candidate.worths.assign( opponents.size(), 0 );

                    for ( size_t opponentId = 0; opponentId < opponents.size(); ++opponentId ) {
                        Task task;
                        task.type = Task::Type::WORTH;
                        task.battles = round.battlesPerOpponent;
                        task.conditions = getConditions( options, currentCase.stage, false );
                        task.sides[0].stacks = candidate.stacks;
                        task.sides[1].stacks = getReferenceArmy( opponents[opponentId], currentCase.stage, currentCase.isGoldLimited );

                        const std::string name = "choice/" + getCaseName( currentCase.stage, currentCase.isGoldLimited, false ) + '/'
                                                 + getFactionName( options.factions[candidate.factionId] ) + '/' + std::to_string( candidate.armyId ) + '/'
                                                 + std::to_string( opponentId ) + '/' + std::to_string( roundId );
                        schedule.add( task, name, [&candidate, opponentId]( const TaskResult & result ) { candidate.worths[opponentId] = result.worth; } );
                    }
                }
            }

            schedule.run( "Choosing the best armies, round " + std::to_string( roundId + 1 ) + " of " + std::to_string( rounds.size() ), runner );

            std::vector<Candidate> winners;
            for ( size_t begin = 0; begin < candidates.size(); begin = getGroupEnd( begin ) ) {
                const size_t end = getGroupEnd( begin );

                std::vector<Candidate> group( candidates.begin() + static_cast<ptrdiff_t>( begin ), candidates.begin() + static_cast<ptrdiff_t>( end ) );
                std::stable_sort( group.begin(), group.end(),
                                  []( const Candidate & left, const Candidate & right ) { return getMean( left.worths ) > getMean( right.worths ); } );
                group.resize( std::min( group.size(), round.winners ) );

                winners.insert( winners.end(), group.begin(), group.end() );
            }

            candidates = std::move( winners );
        }

        for ( const Candidate & candidate : candidates ) {
            cases[candidate.caseId].armies[candidate.factionId] = candidate.stacks;
        }

        return cases;
    }

    std::vector<Tournament> runFactionTournaments( const Options & options, const std::vector<ChosenArmies> & armies, TaskRunner & runner )
    {
        const std::vector<int> & factions = options.factions;

        std::vector<Tournament> tournaments;

        const auto addTournament = [&factions, &tournaments]( const ChosenArmies & chosen, const bool hasHeroes, const bool isSiege ) {
            Tournament & tournament = tournaments.emplace_back();
            tournament.stage = chosen.stage;
            tournament.isGoldLimited = chosen.isGoldLimited;
            tournament.hasHeroes = hasHeroes;
            tournament.isSiege = isSiege;

            for ( size_t i = 0; i < factions.size(); ++i ) {
                for ( size_t j = isSiege ? 0 : i + 1; j < factions.size(); ++j ) {
                    if ( i != j ) {
                        tournament.pairs.push_back( { i, j, 0, {} } );
                    }
                }
            }
        };

        for ( const ChosenArmies & chosen : armies ) {
            for ( const bool hasHeroes : options.heroModes ) {
                addTournament( chosen, hasHeroes, false );
            }

            // Nobody attacks castles in the very beginning of the game.
            if ( options.isSiegeTested && chosen.stage != Stage::EARLY ) {
                addTournament( chosen, true, true );
            }
        }

        Schedule schedule( options.seed );

        // From this moment the vector must not change because the schedule remembers the addresses of its elements.
        for ( Tournament & tournament : tournaments ) {
            const auto chosen = std::find_if( armies.begin(), armies.end(), [&tournament]( const ChosenArmies & item ) {
                return item.stage == tournament.stage && item.isGoldLimited == tournament.isGoldLimited;
            } );
            assert( chosen != armies.end() );

            for ( Tournament::Pair & pair : tournament.pairs ) {
                Task task;
                task.conditions = getConditions( options, tournament.stage, tournament.hasHeroes );
                task.conditions.isSiege = tournament.isSiege;

                const std::array<size_t, 2> factionIds{ pair.first, pair.second };
                for ( size_t i = 0; i < factionIds.size(); ++i ) {
                    // Castles are usually defended by armies without a hero.
                    if ( tournament.hasHeroes && ( !tournament.isSiege || i == 0 ) ) {
                        task.sides[i].heroRace = factions[factionIds[i]];
                    }
                    task.sides[i].stacks = chosen->armies[factionIds[i]];
                }

                const std::string name = ( tournament.isSiege ? "siege/" : "battle/" ) + getCaseName( tournament.stage, tournament.isGoldLimited, tournament.hasHeroes )
                                         + '/' + getFactionName( factions[pair.first] ) + '/' + getFactionName( factions[pair.second] );
                schedule.addPair( pair, task, name, options.battles, true );
            }
        }

        schedule.run( "Battles between factions", runner );

        return tournaments;
    }

    std::vector<UnitTournament> runUnitTournaments( const Options & options, TaskRunner & runner )
    {
        std::vector<UnitTournament> tournaments;

        for ( int level = 1; level <= 6; ++level ) {
            UnitTournament & current = tournaments.emplace_back();
            current.level = level;

            for ( const int race : options.factions ) {
                const int basic = getCreature( race, level, false );
                const int best = getCreature( race, level, true );

                current.units.emplace_back( race, basic );
                if ( best != basic ) {
                    current.units.emplace_back( race, best );
                }
            }

            for ( size_t i = 0; i < current.units.size(); ++i ) {
                for ( size_t j = i + 1; j < current.units.size(); ++j ) {
                    const int firstRace = current.units[i].first;
                    const int secondRace = current.units[j].first;

                    // Creatures of the original factions are the reference for the others.
                    if ( firstRace != secondRace && ( isOriginalFaction( firstRace ) || isOriginalFaction( secondRace ) ) ) {
                        current.tournament.pairs.push_back( { i, j, 0, {} } );
                    }
                }
            }
        }

        const int battles = std::max( options.battles / 2, 20 );

        Schedule schedule( options.seed );

        for ( UnitTournament & current : tournaments ) {
            for ( Tournament::Pair & pair : current.tournament.pairs ) {
                Task task;
                const std::array<size_t, 2> unitIds{ pair.first, pair.second };

                std::array<double, 2> strengths{};

                for ( size_t i = 0; i < unitIds.size(); ++i ) {
                    const int monsterId = current.units[unitIds[i]].second;
                    strengths[i] = fheroes2::getMonsterData( monsterId ).battleStats.monsterBaseStrength;

                    // An army consists of 3 equal groups.
                    task.sides[i].stacks.assign( 3, { monsterId, unitArmyStrength / strengths[i] / 3 } );
                }

                const std::string name = "creatures/" + getMonsterName( current.units[pair.first].second ) + '/' + getMonsterName( current.units[pair.second].second );
                schedule.addPair( pair, task, name, battles, false );
            }
        }

        schedule.run( "Battles between creatures", runner );

        // The armies had different numbers of creatures, but the worth of a single creature is needed.
        for ( UnitTournament & current : tournaments ) {
            for ( Tournament::Pair & pair : current.tournament.pairs ) {
                const double firstStrength = fheroes2::getMonsterData( current.units[pair.first].second ).battleStats.monsterBaseStrength;
                const double secondStrength = fheroes2::getMonsterData( current.units[pair.second].second ).battleStats.monsterBaseStrength;

                for ( double & worth : pair.worths ) {
                    worth += std::log( firstStrength / secondStrength );
                }
            }
        }

        return tournaments;
    }

    Tournament runArmyTournament( const Options & options, TaskRunner & runner )
    {
        Tournament tournament;
        tournament.stage = options.stages.back();
        tournament.isSiege = options.isSiegeTested;

        for ( size_t i = 0; i < options.armies.size(); ++i ) {
            for ( size_t j = tournament.isSiege ? 0 : i + 1; j < options.armies.size(); ++j ) {
                if ( i != j ) {
                    tournament.pairs.push_back( { i, j, 0, {} } );
                }
            }
        }

        Schedule schedule( options.seed );

        for ( Tournament::Pair & pair : tournament.pairs ) {
            const CustomArmy & first = options.armies[pair.first];
            const CustomArmy & second = options.armies[pair.second];

            Task task;
            task.conditions = getConditions( options, tournament.stage, true );
            task.conditions.isSiege = tournament.isSiege;
            task.sides = { first.side, second.side };

            schedule.addPair( pair, task, "armies/" + first.name + '/' + second.name, options.battles, true );
        }

        schedule.run( "Battles between armies", runner );

        return tournament;
    }
}
