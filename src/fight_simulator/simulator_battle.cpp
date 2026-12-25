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

#include "simulator_battle.h"

#include <algorithm>
#include <atomic>
#include <cassert>
#include <chrono>
#include <cmath>
#include <cstddef>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <limits>
#include <map>
#include <memory>
#include <thread>

#include "ai_planner.h"
#include "army.h"
#include "army_troop.h"
#include "battle.h"
#include "battle_arena.h"
#include "battle_army.h"
#include "castle.h"
#include "color.h"
#include "ground.h"
#include "heroes.h"
#include "kingdom.h"
#include "map_format_info.h"
#include "maps.h"
#include "maps_tiles.h"
#include "monster.h"
#include "monster_info.h"
#include "mp2.h"
#include "players.h"
#include "race.h"
#include "rand.h"
#include "settings.h"
#include "skill.h"
#include "speed.h"
#include "spell.h"
#include "world.h"

namespace
{
    constexpr std::array<PlayerColor, 2> sideColors{ PlayerColor::BLUE, PlayerColor::RED };

    constexpr int32_t fieldTileIndex{ 1 };
    constexpr int32_t castleTileIndex{ 3 };

    // When nobody dies for 50 turns the computer player orders the attacking hero to leave the battle. An attacker without a hero has nobody who could do it,
    // so the battle would never end. It has to be stopped before this moment.
    constexpr uint32_t maxTurnsWithoutHero{ 45 };
    constexpr uint32_t maxTurns{ 1000 };

    // A battle normally takes about a millisecond.
    constexpr int maxSecondsWithoutBattles{ 60 };

    std::atomic<uint64_t> finishedBattles{ 0 };
    std::atomic<bool> isRunningTask{ false };

    // A battle that never ends must not go unnoticed.
    void watchForEndlessBattles()
    {
        uint64_t lastFinishedBattles = 0;
        int secondsWithoutBattles = 0;

        while ( true ) {
            std::this_thread::sleep_for( std::chrono::seconds( 1 ) );

            const uint64_t currentFinishedBattles = finishedBattles;
            if ( !isRunningTask || currentFinishedBattles != lastFinishedBattles ) {
                lastFinishedBattles = currentFinishedBattles;
                secondsWithoutBattles = 0;
                continue;
            }

            ++secondsWithoutBattles;
            if ( secondsWithoutBattles >= maxSecondsWithoutBattles ) {
                std::cerr << "A battle has not ended after " << maxSecondsWithoutBattles << " seconds." << std::endl;
                std::_Exit( EXIT_FAILURE );
            }
        }
    }

    double getRandomFraction( Rand::PCG32 & gen )
    {
        return gen() / 4294967296.0;
    }

    int getRandomlyRounded( const double value, Rand::PCG32 & gen )
    {
        const double lower = std::floor( value );
        return static_cast<int>( lower ) + ( getRandomFraction( gen ) < value - lower ? 1 : 0 );
    }

    void learnMageGuildSpells( Heroes & hero, const int guildLevel, const bool isWisdomIgnored, Rand::PCG32 & gen )
    {
        static const std::map<int, std::vector<int32_t>> spellsPerLevel = []() {
            std::map<int, std::vector<int32_t>> result;
            for ( int level = 1; level <= 5; ++level ) {
                result[level] = Spell::getAllSpellIdsSuitableForSpellBook( level );
            }
            return result;
        }();

        constexpr std::array<size_t, 5> spellCountPerLevel{ 3, 3, 2, 2, 1 };

        for ( int level = 1; level <= guildLevel; ++level ) {
            std::vector<int32_t> spells = spellsPerLevel.at( level );
            Rand::shuffle( spells.begin(), spells.end(), gen );
            spells.resize( std::min( spells.size(), spellCountPerLevel[level - 1] ) );

            for ( const int32_t spell : spells ) {
                hero.AppendSpellToBook( Spell( spell ), isWisdomIgnored );
            }
        }
    }

    std::unique_ptr<Heroes> createHero( const int sideId, const int race, const Simulator::Conditions & conditions, Rand::PCG32 & gen )
    {
        // All heroes of a faction are equal except for their names and portraits, so any hero ID is suitable.
        auto hero = std::make_unique<Heroes>( Heroes::LORDKILBURN + sideId, race );
        hero->SetColor( sideColors[sideId] );
        hero->SetCenter( { sideId, 0 } );

        if ( conditions.heroLevel > 1 ) {
            // The hero gains skills in the same way as the heroes of computer players do.
            hero->IncreaseExperience( Heroes::GetExperienceFromLevel( conditions.heroLevel - 1 ) - hero->GetExperience(), true );
        }

        if ( conditions.isPlainHeroes ) {
            hero->GetSecondarySkills().ToVector().clear();
        }

        if ( conditions.isFixedSpells ) {
            if ( hero->HaveSpellBook() ) {
                hero->SpellBookDeactivate();
            }
            if ( !conditions.spells.empty() ) {
                hero->SpellBookActivate();
            }

            for ( const int spell : conditions.spells ) {
                hero->AppendSpellToBook( Spell( spell ), true );
            }
        }
        else if ( conditions.mageGuildLevel > 0 ) {
            hero->SpellBookActivate();
            learnMageGuildSpells( *hero, conditions.mageGuildLevel, conditions.isPlainHeroes, gen );
        }

        hero->SetSpellPoints( hero->GetMaxSpellPoints() );
        hero->GetArmy().Clean();

        return hero;
    }

    void buildCastle()
    {
        Maps::Tile & tile = world.getTile( castleTileIndex );
        tile.setMainObjectType( MP2::OBJ_CASTLE );

        world.addCastle( castleTileIndex, Race::KNGT, sideColors[1] );

        Castle * castle = world.getCastleEntrance( Maps::GetPoint( castleTileIndex ) );
        if ( castle == nullptr ) {
            std::cerr << "It is not possible to build a castle." << std::endl;
            std::_Exit( EXIT_FAILURE );
        }

        Maps::Map_Format::CastleMetadata metadata;
        metadata.customBuildings = true;
        metadata.builtBuildings = { BUILD_CASTLE, BUILD_LEFTTURRET, BUILD_RIGHTTURRET, BUILD_MOAT };
        castle->loadFromResurrectionMap( metadata );
    }

    // Returns true if the first side wins.
    bool fight( const Simulator::Task & task, const std::array<double, 2> & scales, const bool isFirstSideAttacker, Rand::PCG32 & gen, int & stalemates )
    {
        // This seed defines obstacles and the skills which heroes gain with their levels.
        world.setMapSeed( gen() );

        std::array<Army, 2> armies;
        std::array<std::unique_ptr<Heroes>, 2> heroes;

        const auto getArmy = [&armies, &heroes]( const size_t sideId ) -> Army & { return heroes[sideId] ? heroes[sideId]->GetArmy() : armies[sideId]; };

        // Side 0 of the battle is the attacker.
        for ( size_t i = 0; i < armies.size(); ++i ) {
            const size_t sideId = isFirstSideAttacker ? i : 1 - i;
            const Simulator::Side & side = task.sides[sideId];

            if ( side.heroRace != Race::NONE && task.conditions.heroLevel > 0 ) {
                heroes[i] = createHero( static_cast<int>( i ), side.heroRace, task.conditions, gen );
                world.GetKingdom( sideColors[i] ).AddHero( heroes[i].get() );
            }
            else {
                armies[i].SetColor( sideColors[i] );
            }

            constexpr std::array<size_t, 5> slotOrder{ 2, 1, 3, 0, 4 };
            assert( side.stacks.size() <= slotOrder.size() );

            Army & army = getArmy( i );

            for ( size_t stackId = 0; stackId < side.stacks.size(); ++stackId ) {
                const Simulator::Stack & stack = side.stacks[stackId];

                int count = getRandomlyRounded( stack.count * scales[sideId] * task.conditions.multiplier, gen );
                if ( stackId == 0 ) {
                    // An army must not be empty.
                    count = std::max( count, 1 );
                }

                if ( count > 0 ) {
                    army.GetTroop( slotOrder[stackId] )->Set( Monster( stack.monsterId ), static_cast<uint32_t>( count ) );
                }
            }
        }

        for ( size_t i = 0; i < heroes.size(); ++i ) {
            if ( heroes[i] ) {
                heroes[i]->ActionPreBattle();
                AI::Planner::HeroesPreBattle( *heroes[i], i == 0 );
            }
        }

        bool isAttackerWinner = false;

        {
            Rand::PCG32 battleGenerator( gen() );
            Battle::Arena arena( getArmy( 0 ), getArmy( 1 ), task.conditions.isSiege ? castleTileIndex : fieldTileIndex, false, battleGenerator );

            const uint32_t turnLimit = heroes[0] ? maxTurns : maxTurnsWithoutHero;
            while ( arena.BattleValid() && arena.GetTurnNumber() < turnLimit ) {
                arena.Turns();
            }

            if ( arena.BattleValid() ) {
                ++stalemates;
            }
            else {
                isAttackerWinner = ( arena.GetResult().attacker & Battle::RESULT_WINS ) != 0;
            }
        }

        for ( size_t i = 0; i < heroes.size(); ++i ) {
            if ( heroes[i] ) {
                world.GetKingdom( sideColors[i] ).RemoveHero( heroes[i].get() );
            }
        }

        ++finishedBattles;

        return isAttackerWinner == isFirstSideAttacker;
    }
}

namespace Simulator
{
    uint32_t getStat( const int monsterId, const Stat stat )
    {
        const fheroes2::MonsterData & data = fheroes2::getMonsterData( monsterId );

        switch ( stat ) {
        case Stat::ATTACK:
            return data.battleStats.attack;
        case Stat::DEFENSE:
            return data.battleStats.defense;
        case Stat::DAMAGE_MIN:
            return data.battleStats.damageMin;
        case Stat::DAMAGE_MAX:
            return data.battleStats.damageMax;
        case Stat::HEALTH:
            return data.battleStats.hp;
        case Stat::SPEED:
            return data.battleStats.speed;
        case Stat::SHOTS:
            return data.battleStats.shots;
        case Stat::GROWTH:
            return data.generalStats.baseGrowth;
        case Stat::GOLD:
            return data.generalStats.cost.gold;
        default:
            assert( 0 );
            break;
        }

        return 0;
    }

    bool applyStatChange( const StatChange & change )
    {
        const fheroes2::MonsterData & data = fheroes2::getMonsterData( change.monsterId );
        fheroes2::MonsterBattleStats battleStats = data.battleStats;
        fheroes2::MonsterGeneralStats generalStats = data.generalStats;

        const auto isShooter = []( const fheroes2::MonsterBattleStats & stats ) { return stats.shots > 0; };

        switch ( change.stat ) {
        case Stat::ATTACK:
            battleStats.attack = change.value;
            break;
        case Stat::DEFENSE:
            battleStats.defense = change.value;
            break;
        case Stat::DAMAGE_MIN:
            battleStats.damageMin = change.value;
            break;
        case Stat::DAMAGE_MAX:
            battleStats.damageMax = change.value;
            break;
        case Stat::HEALTH:
            battleStats.hp = change.value;
            break;
        case Stat::SPEED:
            battleStats.speed = change.value;
            break;
        case Stat::SHOTS:
            battleStats.shots = change.value;
            break;
        case Stat::GROWTH:
            generalStats.baseGrowth = change.value;
            break;
        case Stat::GOLD:
            if ( change.value > std::numeric_limits<decltype( generalStats.cost.gold )>::max() ) {
                return false;
            }
            generalStats.cost.gold = static_cast<decltype( generalStats.cost.gold )>( change.value );
            break;
        default:
            assert( 0 );
            return false;
        }

        // A shooter has its own animation and abilities, so a melee creature cannot simply become a shooter and vice versa.
        if ( isShooter( battleStats ) != isShooter( data.battleStats ) || battleStats.hp == 0 || battleStats.damageMax == 0 || generalStats.baseGrowth == 0
             || generalStats.cost.gold == 0 || battleStats.speed < Speed::CRAWLING || battleStats.speed > Speed::INSTANT ) {
            return false;
        }

        fheroes2::setMonsterStats( change.monsterId, battleStats, generalStats );
        return true;
    }

    void initEngine()
    {
        world.generateBattleOnlyMap( Maps::Ground::GRASS );
        world.setMapSeed( 0 );

        Settings & conf = Settings::Get();

        PlayerColorsSet colors = 0;
        for ( const PlayerColor color : sideColors ) {
            colors |= static_cast<PlayerColorsSet>( color );
        }

        conf.GetPlayers().Init( colors );
        world.InitKingdoms();
        conf.SetCurrentColor( sideColors[0] );

        for ( const PlayerColor color : sideColors ) {
            Players::SetPlayerControl( color, CONTROL_AI );
        }

        buildCastle();

        std::thread( watchForEndlessBattles ).detach();
    }

    TaskResult runTask( const Task & task )
    {
        isRunningTask = true;

        Rand::PCG32 gen( task.seed );

        TaskResult result;

        double worth = 0;
        double worthSum = 0;
        int worthCount = 0;

        for ( int i = 0; i < task.battles; ++i ) {
            // Both sides attack equally often because it is an advantage to attack.
            const bool isFirstSideAttacker = task.conditions.isSiege || i % 2 == 0;

            std::array<double, 2> scales{ 1, 1 };
            if ( task.type == Task::Type::WORTH ) {
                scales = { std::exp( -worth / 2 ), std::exp( worth / 2 ) };
            }

            const bool isWin = fight( task, scales, isFirstSideAttacker, gen, result.stalemates );
            if ( isWin ) {
                ++result.wins;
            }
            ++result.battles;

            if ( task.type == Task::Type::WORTH ) {
                // This is the stochastic approximation of the ratio at which each side wins half of the battles. The first steps are big and imprecise,
                // so they do not count.
                const double step = std::max( 0.04, 0.8 / ( 1 + i * 0.35 ) );
                worth += isWin ? step : -step;

                if ( i >= task.battles / 3 ) {
                    worthSum += worth;
                    ++worthCount;
                }
            }
        }

        if ( worthCount > 0 ) {
            result.worth = worthSum / worthCount;
        }

        isRunningTask = false;

        return result;
    }

    void writeStatChange( std::ostream & os, const StatChange & change )
    {
        os << change.monsterId << ' ' << static_cast<int>( change.stat ) << ' ' << change.value;
    }

    bool readStatChange( std::istream & is, StatChange & change )
    {
        int stat = 0;
        if ( !( is >> change.monsterId >> stat >> change.value ) ) {
            return false;
        }

        change.stat = static_cast<Stat>( stat );
        return true;
    }

    void writeTask( std::ostream & os, const Task & task )
    {
        const Conditions & conditions = task.conditions;

        os << std::setprecision( std::numeric_limits<double>::max_digits10 ) << static_cast<int>( task.type ) << ' ' << task.battles << ' ' << task.seed << ' '
           << conditions.heroLevel << ' ' << conditions.isPlainHeroes << ' ' << conditions.mageGuildLevel << ' ' << conditions.isSiege << ' ' << conditions.multiplier
           << ' ' << conditions.isFixedSpells << ' ' << conditions.spells.size();

        for ( const int spell : conditions.spells ) {
            os << ' ' << spell;
        }

        for ( const Side & side : task.sides ) {
            os << ' ' << side.heroRace << ' ' << side.stacks.size();

            for ( const Stack & stack : side.stacks ) {
                os << ' ' << stack.monsterId << ' ' << stack.count;
            }
        }
    }

    bool readTask( std::istream & is, Task & task )
    {
        Conditions & conditions = task.conditions;

        int type = 0;
        size_t spellCount = 0;

        is >> type >> task.battles >> task.seed >> conditions.heroLevel >> conditions.isPlainHeroes >> conditions.mageGuildLevel >> conditions.isSiege
            >> conditions.multiplier >> conditions.isFixedSpells >> spellCount;
        if ( !is || spellCount > static_cast<size_t>( Spell::SPELL_COUNT ) ) {
            return false;
        }

        task.type = static_cast<Task::Type>( type );

        conditions.spells.resize( spellCount );
        for ( int & spell : conditions.spells ) {
            is >> spell;
        }

        for ( Side & side : task.sides ) {
            size_t stackCount = 0;

            is >> side.heroRace >> stackCount;
            if ( !is || stackCount > Army::maximumTroopCount ) {
                return false;
            }

            side.stacks.resize( stackCount );
            for ( Stack & stack : side.stacks ) {
                is >> stack.monsterId >> stack.count;
            }
        }

        return !is.fail();
    }

    void writeTaskResult( std::ostream & os, const TaskResult & result )
    {
        os << std::setprecision( std::numeric_limits<double>::max_digits10 ) << result.battles << ' ' << result.wins << ' ' << result.stalemates << ' ' << result.worth;
    }

    bool readTaskResult( std::istream & is, TaskResult & result )
    {
        return static_cast<bool>( is >> result.battles >> result.wins >> result.stalemates >> result.worth );
    }
}
