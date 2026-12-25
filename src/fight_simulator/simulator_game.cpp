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

#include "simulator_game.h"

#include <algorithm>
#include <cassert>
#include <cstddef>
#include <iomanip>
#include <istream>
#include <limits>
#include <ostream>
#include <stdexcept>
#include <utility>

#include "ai_planner.h"
#include "army.h"
#include "castle.h"
#include "color.h"
#include "game.h"
#include "game_auto_playtest.h"
#include "game_delays.h"
#include "game_interface.h"
#include "game_mode.h"
#include "game_over.h"
#include "heroes.h"
#include "interface_status.h"
#include "kingdom.h"
#include "map_format_helper.h"
#include "map_format_info.h"
#include "map_object_info.h"
#include "map_random_generator.h"
#include "maps_fileinfo.h"
#include "math_base.h"
#include "players.h"
#include "race.h"
#include "rand.h"
#include "resource.h"
#include "settings.h"
#include "simulator_watchdog.h"
#include "world.h"

namespace
{
    using Simulator::GameTask;

    Maps::Map_Format::MapFormat generateMap( const int size, const int players, const uint32_t seed )
    {
        Rand::PCG32 gen( seed );

        // Some seeds do not leave enough space for all castles.
        for ( int attempt = 0; attempt < 100; ++attempt ) {
            Maps::Random_Generator::Configuration configuration;
            configuration.playerCount = players;
            configuration.seed = static_cast<int32_t>( Rand::GetWithGen( 1, std::numeric_limits<int32_t>::max(), gen ) );

            // The generator expects an empty map of the right size.
            Maps::Map_Format::MapFormat map;
            map.width = size;
            map.tiles.resize( static_cast<size_t>( size ) * size );

            if ( Maps::Random_Generator::generateMap( map, configuration, size, size ) && Color::Count( map.availablePlayerColors ) == players ) {
                return map;
            }
        }

        throw std::runtime_error( "It is not possible to generate a random map with the size " + std::to_string( size ) + " for " + std::to_string( players )
                                  + " players." );
    }

    // Returns the index of the first object that has the given metadata, or the same index if there is no such object.
    uint32_t findObject( const Maps::ObjectGroup group, const uint32_t originalIndex, const uint32_t firstValue, const uint32_t secondValue )
    {
        const auto & objects = Maps::getObjectsByGroup( group );
        const auto iter = std::find_if( objects.begin(), objects.end(), [firstValue, secondValue]( const Maps::ObjectInfo & info ) {
            return info.metadata[0] == firstValue && info.metadata[1] == secondValue;
        } );

        return iter == objects.end() ? originalIndex : static_cast<uint32_t>( iter - objects.begin() );
    }

    uint32_t getRandomRaceIndex()
    {
        int index = 0;
        while ( Race::IndexToRace( index ) != Race::RAND ) {
            ++index;
        }

        return static_cast<uint32_t>( index );
    }

    // Any faction must be able to play at any position, and the only way to win is to defeat everyone else.
    void makeMapUniversal( Maps::Map_Format::MapFormat & map )
    {
        map.alliances.clear();
        map.victoryConditionType = Maps::FileInfo::VICTORY_DEFEAT_EVERYONE;
        map.victoryConditionMetadata.clear();
        map.lossConditionType = Maps::FileInfo::LOSS_EVERYTHING;
        map.lossConditionMetadata.clear();

        const uint32_t randomRaceIndex = getRandomRaceIndex();

        for ( size_t tileId = 0; tileId < map.tiles.size(); ++tileId ) {
            for ( auto & object : map.tiles[tileId].objects ) {
                if ( object.group == Maps::ObjectGroup::KINGDOM_TOWNS ) {
                    const PlayerColor color = Color::IndexToColor( Maps::getTownColorIndex( map, tileId, object.id ) );
                    if ( ( map.availablePlayerColors & color ) != 0 ) {
                        const uint32_t isCastle = Maps::getObjectInfo( object.group, static_cast<int32_t>( object.index ) ).metadata[1];
                        object.index = findObject( object.group, object.index, randomRaceIndex, isCastle );
                    }
                }
                else if ( object.group == Maps::ObjectGroup::KINGDOM_HEROES ) {
                    const uint32_t colorIndex = Maps::getObjectInfo( object.group, static_cast<int32_t>( object.index ) ).metadata[0];
                    object.index = findObject( object.group, object.index, colorIndex, randomRaceIndex );
                    map.heroMetadata[object.id].race = Race::RAND;
                }
            }
        }
    }

    // All players are controlled by the computer in the same way as in the auto playtest mode of the Editor.
    void setupPlayers( const std::vector<int> & factions )
    {
        Settings & conf = Settings::Get();

        Players & players = conf.GetPlayers();
        players.Init( conf.getCurrentMapInfo() );
        assert( players.size() == factions.size() );

        for ( size_t i = 0; i < players.size(); ++i ) {
            players[i]->SetRace( factions[i] );
        }

        players.SetStartGame();
    }

    void loadMap( const GameTask & task )
    {
        Maps::Map_Format::MapFormat map;

        if ( task.map.path.empty() ) {
            map = generateMap( task.map.size, task.map.players, task.mapSeed );
        }
        else if ( !Maps::Map_Format::loadMap( task.map.path, map ) ) {
            throw std::runtime_error( "It is not possible to load the map \"" + task.map.path + "\"." );
        }

        if ( Color::Count( map.availablePlayerColors ) != static_cast<int>( task.factions.size() ) ) {
            throw std::runtime_error( "The number of factions is not equal to the number of players of the map." );
        }

        makeMapUniversal( map );

        Maps::FileInfo info;
        if ( !info.loadResurrectionMap( map, task.map.path ) ) {
            throw std::runtime_error( "It is not possible to use the map \"" + map.name + "\"." );
        }

        Settings & conf = Settings::Get();
        conf.setCurrentMapInfo( info );
        conf.SetGameDifficulty( task.difficulty );
        conf.SetGameType( Game::TYPE_AUTO_PLAYTEST );

        // The random map is a part of the task, but everything that happens on it depends on another seed.
        Rand::CurrentThreadRandomDevice() = Rand::PCG32( task.seed );

        setupPlayers( task.factions );

        if ( !world.loadResurrectionMap( map ) ) {
            throw std::runtime_error( "It is not possible to start a game on the map \"" + map.name + "\"." );
        }

        // The game remembers who the only human player is, and it must happen before all players become humans who are replaced by the computer.
        conf.SetCurrentColor( static_cast<PlayerColor>( Players::HumanColors() ) );

        for ( Player * player : conf.GetPlayers() ) {
            world.ClearFog( player->GetColor() );

            player->SetControl( CONTROL_HUMAN );
            player->setAIAutoControlMode( true );
        }

        fheroes2::AutoPlaytest & playtest = fheroes2::AutoPlaytest::instance();
        playtest.enableAnimation( false );
        playtest.enableSounds( false );
        playtest.reset( conf.GetPlayers().GetColors() );

        // The computer player shows its progress even though nobody sees it.
        Interface::AdventureMap::Get().getStatusPanel().SetState( Interface::StatusType::STATUS_AITURN );

        GameOver::Result::Get().Reset();
    }

    bool isGameOver()
    {
        return GameOver::Result::Get().checkGameOver() != fheroes2::GameMode::CANCEL;
    }

    // Returns false if the game is over. This is what Interface::AdventureMap::StartGame() does for computer players without all the graphics.
    bool playDay()
    {
        Settings & conf = Settings::Get();

        world.NewDay();

        if ( isGameOver() ) {
            return false;
        }

        bool isOver = false;

        for ( const Player * player : conf.GetPlayers() ) {
            Kingdom & kingdom = world.GetKingdom( player->GetColor() );
            if ( !kingdom.isPlay() ) {
                continue;
            }

            Simulator::reportProgress();

            conf.SetCurrentColor( player->GetColor() );

            kingdom.ActionNewDayResourceUpdate( nullptr );
            kingdom.ActionBeforeTurn();

            if ( AI::Planner::Get().KingdomTurn( kingdom ) != fheroes2::GameMode::END_TURN || isGameOver() ) {
                isOver = true;
                break;
            }
        }

        conf.SetCurrentColor( PlayerColor::NONE );

        return !isOver;
    }

    Simulator::KingdomState getState( const Kingdom & kingdom )
    {
        Simulator::KingdomState state;

        state.income = kingdom.GetIncome().gold;
        state.gold = kingdom.GetFunds().gold;
        state.castles = static_cast<double>( kingdom.GetCastles().size() );

        for ( const int resource : { Resource::WOOD, Resource::MERCURY, Resource::ORE, Resource::SULFUR, Resource::CRYSTAL, Resource::GEMS, Resource::GOLD } ) {
            state.mines += world.CountCapturedMines( resource, kingdom.GetColor() );
        }

        for ( const Heroes * hero : kingdom.GetHeroes() ) {
            state.armyStrength += hero->GetArmy().GetStrength();
            state.bestHeroLevel = std::max( state.bestHeroLevel, static_cast<double>( hero->GetLevel() ) );
        }

        for ( const Castle * castle : kingdom.GetCastles() ) {
            // The army of a hero in a castle is not the army of the castle.
            state.armyStrength += castle->GetArmy().GetStrength();
        }

        return state;
    }

    // The first castles of all players. A player may lose the first castle or start without any.
    std::vector<const Castle *> getFirstCastles()
    {
        std::vector<const Castle *> result;

        for ( const Player * player : Settings::Get().GetPlayers() ) {
            const VecCastles & castles = world.GetKingdom( player->GetColor() ).GetCastles();
            result.push_back( castles.empty() ? nullptr : castles.front() );
        }

        return result;
    }
}

namespace Simulator
{
    int getPlayerCount( const std::string & mapPath )
    {
        Maps::Map_Format::BaseMapFormat map;
        return Maps::Map_Format::loadBaseMap( mapPath, map ) ? Color::Count( map.availablePlayerColors ) : 0;
    }

    void initEngineForGames()
    {
        Settings & conf = Settings::Get();

        // Maps of the new format need the rules of the expansion, but not its files.
        conf.EnablePriceOfLoyaltySupport( true );

        // The moves of the players must not be shown.
        conf.SetAIMoveSpeed( 0 );
        Game::UpdateGameSpeed();

        startWatchdog();
    }

    GameResult playGame( const GameTask & task )
    {
        setWorking( true );

        loadMap( task );

        const Players & players = Settings::Get().GetPlayers();
        const std::vector<const Castle *> firstCastles = getFirstCastles();

        GameResult result;
        result.players.resize( players.size() );

        bool isOver = false;

        while ( !isOver && result.days < task.maxDays ) {
            isOver = !playDay();
            result.days = static_cast<int>( world.CountDay() );

            int survivors = 0;

            for ( size_t i = 0; i < players.size(); ++i ) {
                const Kingdom & kingdom = world.GetKingdom( players[i]->GetColor() );
                PlayerResult & player = result.players[i];

                player.isSurvivor = kingdom.isPlay() && !kingdom.isLoss();
                if ( !player.isSurvivor ) {
                    continue;
                }

                ++survivors;
                player.lastDay = result.days;

                if ( firstCastles[i] != nullptr && firstCastles[i]->GetColor() == kingdom.GetColor() ) {
                    for ( size_t level = 0; level < player.dwellingDays.size(); ++level ) {
                        if ( player.dwellingDays[level] == 0 && firstCastles[i]->isBuild( static_cast<uint32_t>( DWELLING_MONSTER1 ) << level ) ) {
                            player.dwellingDays[level] = result.days;
                        }
                    }
                }

                if ( result.days % static_cast<int>( numOfDaysPerWeek ) == 0 ) {
                    player.weeks.push_back( getState( kingdom ) );
                }
            }

            // The winner is already known, there is no need to wait for the next day.
            isOver = isOver || survivors <= 1;
        }

        setWorking( false );

        return result;
    }

    void writeGameTask( std::ostream & os, const GameTask & task )
    {
        os << std::quoted( task.map.path ) << ' ' << task.map.size << ' ' << task.map.players << ' ' << task.mapSeed << ' ' << task.seed << ' ' << task.difficulty << ' '
           << task.maxDays;

        assert( static_cast<int>( task.factions.size() ) == task.map.players );
        for ( const int race : task.factions ) {
            os << ' ' << race;
        }
    }

    bool readGameTask( std::istream & is, GameTask & task )
    {
        is >> std::quoted( task.map.path ) >> task.map.size >> task.map.players >> task.mapSeed >> task.seed >> task.difficulty >> task.maxDays;
        if ( !is || task.map.players < 2 || task.map.players > maxNumOfPlayers ) {
            return false;
        }

        task.factions.resize( task.map.players );
        for ( int & race : task.factions ) {
            is >> race;
        }

        return !is.fail();
    }

    void writeGameResult( std::ostream & os, const GameResult & result )
    {
        os << std::setprecision( std::numeric_limits<double>::max_digits10 ) << result.days << ' ' << result.players.size();

        for ( const PlayerResult & player : result.players ) {
            os << ' ' << player.isSurvivor << ' ' << player.lastDay;
            for ( const int day : player.dwellingDays ) {
                os << ' ' << day;
            }

            os << ' ' << player.weeks.size();
            for ( const KingdomState & state : player.weeks ) {
                os << ' ' << state.income << ' ' << state.gold << ' ' << state.armyStrength << ' ' << state.castles << ' ' << state.mines << ' ' << state.bestHeroLevel;
            }
        }
    }

    bool readGameResult( std::istream & is, GameResult & result )
    {
        size_t playerCount = 0;
        is >> result.days >> playerCount;
        if ( !is || playerCount > static_cast<size_t>( maxNumOfPlayers ) ) {
            return false;
        }

        result.players.resize( playerCount );
        for ( PlayerResult & player : result.players ) {
            is >> player.isSurvivor >> player.lastDay;
            for ( int & day : player.dwellingDays ) {
                is >> day;
            }

            size_t weekCount = 0;
            is >> weekCount;
            if ( !is || weekCount > static_cast<size_t>( result.days ) ) {
                return false;
            }

            player.weeks.resize( weekCount );
            for ( KingdomState & state : player.weeks ) {
                is >> state.income >> state.gold >> state.armyStrength >> state.castles >> state.mines >> state.bestHeroLevel;
            }
        }

        return !is.fail();
    }
}
