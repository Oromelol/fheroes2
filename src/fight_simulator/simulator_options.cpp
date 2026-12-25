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

#include "simulator_options.h"

#include <algorithm>
#include <array>
#include <cstddef>
#include <fstream>
#include <iostream>
#include <iterator>
#include <limits>
#include <sstream>
#include <stdexcept>
#include <thread>
#include <utility>

#include "army.h"
#include "monster.h"
#include "race.h"
#include "spell.h"
#include "tools.h"

namespace
{
    const std::array<std::pair<const char *, Simulator::Stat>, 9> statNames{ { { "attack", Simulator::Stat::ATTACK },
                                                                               { "defense", Simulator::Stat::DEFENSE },
                                                                               { "damage-min", Simulator::Stat::DAMAGE_MIN },
                                                                               { "damage-max", Simulator::Stat::DAMAGE_MAX },
                                                                               { "health", Simulator::Stat::HEALTH },
                                                                               { "speed", Simulator::Stat::SPEED },
                                                                               { "shots", Simulator::Stat::SHOTS },
                                                                               { "growth", Simulator::Stat::GROWTH },
                                                                               { "gold", Simulator::Stat::GOLD } } };

    uint32_t parseNumber( const std::string & text, const std::string & what, const uint32_t min, const uint32_t max )
    {
        const bool isNumber = !text.empty() && text.size() <= 10 && std::all_of( text.begin(), text.end(), []( const char c ) { return c >= '0' && c <= '9'; } );
        const uint64_t value = isNumber ? std::stoull( text ) : 0;

        if ( !isNumber || value < min || value > max ) {
            throw std::invalid_argument( what + " must be a number from " + std::to_string( min ) + " to " + std::to_string( max ) + ", but it is \"" + text + "\"." );
        }

        return static_cast<uint32_t>( value );
    }

    std::vector<std::string> parseList( const std::string & text )
    {
        std::vector<std::string> result = StringSplit( text, ',' );
        for ( std::string & item : result ) {
            item = StringTrim( item );
        }

        result.erase( std::remove( result.begin(), result.end(), std::string() ), result.end() );
        return result;
    }

    // The order of factions does not matter, and it must not affect the results.
    std::vector<int> parseFactions( const std::string & text )
    {
        std::vector<int> found;

        for ( const std::string & name : parseList( text ) ) {
            const std::string lowerName = StringLower( name );
            if ( lowerName == "all" || lowerName == "original" ) {
                std::copy_if( Race::playableRaces.begin(), Race::playableRaces.end(), std::back_inserter( found ),
                              [&lowerName]( const int race ) { return lowerName == "all" || Simulator::isOriginalFaction( race ); } );
                continue;
            }

            const int race = Simulator::findFaction( name );
            if ( race == Race::NONE ) {
                throw std::invalid_argument( "There is no faction with the name \"" + name + "\". Use --list to see all of them." );
            }

            found.push_back( race );
        }

        std::vector<int> result;
        std::copy_if( Race::playableRaces.begin(), Race::playableRaces.end(), std::back_inserter( result ),
                      [&found]( const int race ) { return std::find( found.begin(), found.end(), race ) != found.end(); } );

        if ( result.size() < 2 ) {
            throw std::invalid_argument( "At least two factions are needed." );
        }

        return result;
    }

    // For example: "Riders (Knight): 10 Champion, 25 Veteran Pikeman"
    Simulator::CustomArmy parseArmy( const std::string & text )
    {
        const size_t colon = text.find( ':' );
        if ( colon == std::string::npos ) {
            throw std::invalid_argument( "The army \"" + text + "\" must look like this: \"Name: 10 Champion, 25 Veteran Pikeman\"." );
        }

        Simulator::CustomArmy army;
        army.name = StringTrim( text.substr( 0, colon ) );

        const size_t bracket = army.name.find( '(' );
        if ( bracket != std::string::npos && army.name.back() == ')' ) {
            const std::string heroClass = army.name.substr( bracket + 1, army.name.size() - bracket - 2 );

            army.side.heroRace = Simulator::findFaction( heroClass );
            if ( army.side.heroRace == Race::NONE ) {
                throw std::invalid_argument( "There is no hero class or faction with the name \"" + heroClass + "\". Use --list to see all of them." );
            }
        }

        if ( army.name.empty() || army.name.find( '|' ) != std::string::npos ) {
            throw std::invalid_argument( "The army \"" + text + "\" needs a name without special characters." );
        }

        for ( const std::string & stackText : parseList( text.substr( colon + 1 ) ) ) {
            const size_t space = stackText.find( ' ' );
            if ( space == std::string::npos ) {
                throw std::invalid_argument( "\"" + stackText + "\" must be a number and a creature, for example \"10 Champion\"." );
            }

            const std::string monsterName = StringTrim( stackText.substr( space + 1 ) );

            Simulator::Stack stack;
            stack.count = parseNumber( stackText.substr( 0, space ), "The number of creatures", 1, 100000 );
            stack.monsterId = Simulator::findMonster( monsterName );
            if ( stack.monsterId == Monster::UNKNOWN ) {
                throw std::invalid_argument( "There is no creature with the name \"" + monsterName + "\". Use --list to see all of them." );
            }

            army.side.stacks.push_back( stack );
        }

        if ( army.side.stacks.empty() || army.side.stacks.size() > Army::maximumTroopCount ) {
            throw std::invalid_argument( "The army \"" + army.name + "\" must have from 1 to 5 groups of creatures." );
        }

        return army;
    }

    // Every line of the file looks like this: "Veteran Pikeman health 21". Everything after # is a comment.
    std::vector<Simulator::StatChange> readStatChanges( const std::string & path )
    {
        std::ifstream file( path );
        if ( !file ) {
            throw std::invalid_argument( "Cannot open the file \"" + path + "\"." );
        }

        std::vector<Simulator::StatChange> result;

        std::string line;
        while ( std::getline( file, line ) ) {
            line = StringTrim( line.substr( 0, line.find( '#' ) ) );
            if ( line.empty() ) {
                continue;
            }

            std::istringstream stream( line );
            const std::vector<std::string> words{ std::istream_iterator<std::string>( stream ), std::istream_iterator<std::string>() };
            if ( words.size() < 3 ) {
                throw std::invalid_argument( "The line \"" + line + "\" in the file with stats must look like this: \"Veteran Pikeman health 21\"." );
            }

            std::string monsterName;
            for ( size_t i = 0; i + 2 < words.size(); ++i ) {
                monsterName += words[i];
            }

            Simulator::StatChange change;
            change.monsterId = Simulator::findMonster( monsterName );
            if ( change.monsterId == Monster::UNKNOWN ) {
                throw std::invalid_argument( "Unknown creature in the line \"" + line + "\" in the file with stats. Use --list to see all of them." );
            }

            const std::string statName = StringLower( words[words.size() - 2] );
            const auto iter = std::find_if( statNames.begin(), statNames.end(), [&statName]( const auto & item ) { return item.first == statName; } );
            if ( iter == statNames.end() ) {
                std::string allNames;
                for ( const auto & item : statNames ) {
                    allNames += allNames.empty() ? "" : ", ";
                    allNames += item.first;
                }

                throw std::invalid_argument( "Unknown stat in the line \"" + line + "\" in the file with stats. The known ones are: " + allNames + "." );
            }

            change.stat = iter->second;
            change.value = parseNumber( words.back(), "The value in the line \"" + line + "\"", 0, 100000 );

            result.push_back( change );
        }

        return result;
    }

    std::vector<int> parseSpells( const std::string & text )
    {
        std::vector<int> result;

        for ( const std::string & name : parseList( text ) ) {
            if ( StringLower( name ) == "none" ) {
                continue;
            }

            const int spellId = Simulator::findSpell( name );
            if ( spellId == Spell::NONE ) {
                throw std::invalid_argument( "There is no spell with the name \"" + name + "\"." );
            }

            result.push_back( spellId );
        }

        return result;
    }

    std::vector<Simulator::Stage> parseStages( const std::string & text )
    {
        std::vector<std::string> names = parseList( StringLower( text ) );

        std::vector<Simulator::Stage> result;
        for ( const Simulator::Stage stage : Simulator::allStages ) {
            const auto iter = std::find( names.begin(), names.end(), Simulator::getStageName( stage ) );
            const bool isAll = std::find( names.begin(), names.end(), "all" ) != names.end();
            if ( iter != names.end() || isAll ) {
                result.push_back( stage );
            }
            if ( iter != names.end() ) {
                names.erase( iter );
            }
        }

        names.erase( std::remove( names.begin(), names.end(), "all" ), names.end() );
        if ( !names.empty() || result.empty() ) {
            throw std::invalid_argument( "The stage of the game must be early, middle, late or all, but it is \"" + text + "\"." );
        }

        return result;
    }

    // Returns the modes in which something is off and on.
    std::vector<bool> parseModes( const std::string & option, const std::string & text, const char * offName, const char * onName )
    {
        const std::string name = StringLower( text );
        if ( name == offName ) {
            return { false };
        }
        if ( name == onName ) {
            return { true };
        }
        if ( name == "both" ) {
            return { false, true };
        }

        throw std::invalid_argument( option + " must be " + offName + ", " + onName + " or both, but it is \"" + text + "\"." );
    }
}

namespace Simulator
{
    Options parseOptions( const std::vector<std::string> & arguments )
    {
        Options options;
        options.factions.assign( Race::playableRaces.begin(), Race::playableRaces.end() );
        options.stages.assign( allStages.begin(), allStages.end() );
        options.jobs = static_cast<int>( std::max( std::thread::hardware_concurrency(), 1U ) );

        for ( size_t i = 0; i < arguments.size(); ++i ) {
            std::string name = arguments[i];
            std::string value;

            const size_t equalitySign = name.find( '=' );
            const bool hasOwnValue = ( equalitySign != std::string::npos );
            if ( hasOwnValue ) {
                value = name.substr( equalitySign + 1 );
                name.resize( equalitySign );
            }

            options.commandLine += ( options.commandLine.empty() ? "" : " " );
            options.commandLine += ( arguments[i].find( ' ' ) == std::string::npos ) ? arguments[i] : ( '"' + arguments[i] + '"' );

            if ( !hasOwnValue ) {
                bool isFlag = true;

                if ( name == "--help" || name == "-h" ) {
                    options.isHelpRequested = true;
                }
                else if ( name == "--list" ) {
                    options.isListRequested = true;
                }
                else if ( name == "--siege" ) {
                    options.isSiegeTested = true;
                }
                else if ( name == "--no-units" ) {
                    options.areUnitsTested = false;
                }
                else if ( name == "--plain-heroes" ) {
                    options.isPlainHeroes = true;
                }
                else {
                    isFlag = false;
                }

                if ( isFlag ) {
                    continue;
                }

                if ( i + 1 >= arguments.size() ) {
                    throw std::invalid_argument( "The option " + name + " is unknown or its value is missing. Use --help to see all options." );
                }

                ++i;
                value = arguments[i];
                options.commandLine += ( value.find( ' ' ) == std::string::npos ) ? ( ' ' + value ) : ( " \"" + value + '"' );
            }

            if ( name == "--factions" ) {
                options.factions = parseFactions( value );
            }
            else if ( name == "--army" ) {
                options.armies.push_back( parseArmy( value ) );
            }
            else if ( name == "--stage" ) {
                options.stages = parseStages( value );
            }
            else if ( name == "--gold" ) {
                options.goldModes = parseModes( name, value, "unlimited", "limited" );
            }
            else if ( name == "--heroes" ) {
                options.heroModes = parseModes( name, value, "no", "yes" );
            }
            else if ( name == "--hero-level" ) {
                options.heroLevel = static_cast<int>( parseNumber( value, "The level of heroes", 1, 50 ) );
            }
            else if ( name == "--spells" ) {
                options.isFixedSpells = true;
                options.spells = parseSpells( value );
            }
            else if ( name == "--battles" ) {
                options.battles = static_cast<int>( parseNumber( value, "The number of battles", 10, 1000000 ) );
            }
            else if ( name == "--seed" ) {
                options.seed = parseNumber( value, "The seed", 0, std::numeric_limits<uint32_t>::max() );
            }
            else if ( name == "--jobs" ) {
                options.jobs = static_cast<int>( parseNumber( value, "The number of jobs", 1, 1024 ) );
            }
            else if ( name == "--stats" ) {
                const std::vector<StatChange> changes = readStatChanges( value );
                options.statChanges.insert( options.statChanges.end(), changes.begin(), changes.end() );
            }
            else if ( name == "--output" ) {
                options.reportPath = value;
            }
            else if ( name == "--csv" ) {
                options.csvPath = value;
            }
            else {
                throw std::invalid_argument( "Unknown option " + name + ". Use --help to see all options." );
            }
        }

        if ( options.armies.size() == 1 ) {
            throw std::invalid_argument( "Give at least two armies: use the option --army for each of them." );
        }

        for ( size_t i = 0; i < options.armies.size(); ++i ) {
            for ( size_t j = i + 1; j < options.armies.size(); ++j ) {
                if ( options.armies[i].name == options.armies[j].name ) {
                    throw std::invalid_argument( "Two armies have the same name \"" + options.armies[i].name + "\"." );
                }
            }
        }

        return options;
    }

    void printHelp()
    {
        std::cout << R"(Lets armies fight against each other without any graphics or sound, and tells how strong they are.
The original game files are not needed.

Usage: fight_simulator [options]

Without options, every faction fights against every other faction at every stage of the game.

What to test:
  --factions LIST        Factions to test, separated by commas. "original" means the six factions of the
                         original game, and "all" means all factions (default).
  --army "NAME: ARMY"    Test your own armies instead of factions. Use this option for each of them.
                         For example: --army "Riders: 10 Champion, 25 Pikeman" --army "Dragons: 3 Black Dragon"
                         To add a hero, write the class after the name: "Riders (Knight): 10 Champion"
  --stage LIST           Stage of the game: early, middle, late or all (default).
  --gold MODE            unlimited: armies consist of everything that grew in the castle.
                         limited: there is not enough gold to hire everyone. both (default).
  --heroes MODE          Heroes lead the armies: yes, no or both (default).
  --siege                Also test attacks on castles.
  --no-units             Do not compare single creatures with the others of their level.
  --stats FILE           Try new stats of creatures. Every line of the file is a creature, a stat and a value,
                         for example: Veteran Pikeman health 21
                         Stats: attack, defense, damage-min, damage-max, health, speed, shots, growth, gold.

Heroes:
  --hero-level NUMBER    Level of all heroes. By default: 3 (early), 8 (middle) or 15 (late).
  --spells LIST          Spells of all heroes, separated by commas, or none.
                         By default heroes know random spells from their mage guild.
  --plain-heroes         Heroes have no secondary skills, and they know all spells of their mage guild.

Precision and speed:
  --battles NUMBER       Battles for each measurement of each pair of armies (default: 100).
  --seed NUMBER          The same seed always gives the same results (default: 1).
  --jobs NUMBER          Number of battles at the same time (default: one per processor core).

Results:
  --output FILE          Report in the Markdown format (default: fight-report.md).
  --csv FILE             All single results as a table for further processing.
  --list                 Show all factions and creatures with their stats, and exit.
  --help                 Show this help, and exit.
)";
    }
}
