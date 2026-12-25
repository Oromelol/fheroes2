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

#include "simulator_armies.h"

#include <algorithm>
#include <cassert>
#include <cctype>
#include <cmath>
#include <cstddef>
#include <sstream>

#include "army.h"
#include "castle.h"
#include "game_static.h"
#include "monster.h"
#include "monster_info.h"
#include "race.h"
#include "spell.h"

namespace
{
    // An army can only have this many different creatures but there are 6 levels of them.
    constexpr size_t maxStacks{ Army::maximumTroopCount };

    // How many weeks of growth of each creature level belong to an army.
    const std::array<double, 6> & getWeeksOfGrowth( const Simulator::Stage stage )
    {
        static const std::array<std::array<double, 6>, 3> weeks{ { { 2, 2, 2, 1, 0, 0 }, { 4, 4, 4, 3, 2, 1 }, { 6, 6, 6, 6, 6, 5 } } };

        return weeks[static_cast<size_t>( stage )];
    }

    double getStrength( const int monsterId )
    {
        return fheroes2::getMonsterData( monsterId ).battleStats.monsterBaseStrength;
    }

    double getGold( const int monsterId )
    {
        return fheroes2::getMonsterData( monsterId ).generalStats.cost.gold;
    }

    bool isWorthMoreGold( const Simulator::Stack & left, const Simulator::Stack & right )
    {
        return getStrength( left.monsterId ) / getGold( left.monsterId ) > getStrength( right.monsterId ) / getGold( right.monsterId );
    }

    // Returns everyone who is available for hire, from level 1 to level 6.
    std::vector<Simulator::Stack> getAvailableCreatures( const int race, const Simulator::Stage stage )
    {
        const std::array<double, 6> & weeks = getWeeksOfGrowth( stage );

        std::vector<Simulator::Stack> result;

        for ( int level = 1; level <= 6; ++level ) {
            const double weekCount = weeks[level - 1];
            if ( weekCount <= 0 ) {
                continue;
            }

            // The upgrade of the most powerful creature is the last thing to be built.
            const bool isUpgraded = ( stage == Simulator::Stage::LATE || ( stage == Simulator::Stage::MIDDLE && level < 6 ) );
            const int monsterId = Simulator::getCreature( race, level, isUpgraded );

            double growth = fheroes2::getMonsterData( monsterId ).generalStats.baseGrowth;
            if ( stage == Simulator::Stage::LATE ) {
                growth += GameStatic::GetCastleGrownWell();
                if ( level == 1 ) {
                    growth += GameStatic::GetCastleGrownWel2();
                }
            }

            result.push_back( { monsterId, weekCount * growth } );
        }

        return result;
    }

    // Hires the creatures in the given order until there is no more gold.
    std::vector<Simulator::Stack> hireInOrder( const std::vector<Simulator::Stack> & available, double gold )
    {
        std::vector<Simulator::Stack> result;

        for ( const Simulator::Stack & stack : available ) {
            const double cost = getGold( stack.monsterId );
            const double count = std::min( stack.count, gold / cost );
            if ( count <= 0.05 ) {
                continue;
            }

            gold -= count * cost;
            result.push_back( { stack.monsterId, count } );
        }

        return result;
    }

    // Hires the same share of all creatures.
    std::vector<Simulator::Stack> hireEvenly( std::vector<Simulator::Stack> available, const double gold )
    {
        const double share = std::min( 1.0, gold / Simulator::getCost( available ) );
        for ( Simulator::Stack & stack : available ) {
            stack.count *= share;
        }

        return available;
    }

    std::vector<std::vector<Simulator::Stack>> getSelectionsOfCreatures( const std::vector<Simulator::Stack> & available )
    {
        if ( available.size() <= maxStacks ) {
            return { available };
        }

        assert( available.size() == maxStacks + 1 );

        std::vector<std::vector<Simulator::Stack>> result;
        for ( size_t skipped = 0; skipped < available.size(); ++skipped ) {
            std::vector<Simulator::Stack> selection = available;
            selection.erase( selection.begin() + static_cast<ptrdiff_t>( skipped ) );
            result.push_back( std::move( selection ) );
        }

        return result;
    }

    bool isSameArmy( const std::vector<Simulator::Stack> & left, const std::vector<Simulator::Stack> & right )
    {
        const auto contains = []( const std::vector<Simulator::Stack> & army, const Simulator::Stack & stack ) {
            return std::any_of( army.begin(), army.end(), [&stack]( const Simulator::Stack & other ) {
                return other.monsterId == stack.monsterId && std::fabs( other.count - stack.count ) < 0.01;
            } );
        };

        return left.size() == right.size() && std::all_of( left.begin(), left.end(), [&]( const Simulator::Stack & stack ) { return contains( right, stack ); } );
    }

    std::string getPlainName( const std::string & name )
    {
        std::string result;
        for ( const char c : name ) {
            const unsigned char symbol = static_cast<unsigned char>( c );
            if ( std::isalnum( symbol ) ) {
                result += static_cast<char>( std::tolower( symbol ) );
            }
        }

        return result;
    }
}

namespace Simulator
{
    const char * getStageName( const Stage stage )
    {
        switch ( stage ) {
        case Stage::EARLY:
            return "early";
        case Stage::MIDDLE:
            return "middle";
        case Stage::LATE:
            return "late";
        default:
            assert( 0 );
            break;
        }

        return "";
    }

    int getHeroLevel( const Stage stage )
    {
        constexpr std::array<int, 3> levels{ 3, 8, 15 };
        return levels[static_cast<size_t>( stage )];
    }

    int getMageGuildLevel( const Stage stage )
    {
        constexpr std::array<int, 3> levels{ 2, 3, 5 };
        return levels[static_cast<size_t>( stage )];
    }

    int getGoldLimit( const Stage stage )
    {
        constexpr std::array<int, 3> limits{ 4500, 12000, 60000 };
        return limits[static_cast<size_t>( stage )];
    }

    bool isOriginalFaction( const int race )
    {
        return ( race & ( Race::KNGT | Race::BARB | Race::SORC | Race::WRLK | Race::WZRD | Race::NECR ) ) != 0;
    }

    std::string getFactionName( const int race )
    {
        // The names of the original factions are the names of their hero classes.
        switch ( race ) {
        case Race::INFR:
            return "Cinder Court";
        case Race::ELEM:
            return "Fourfold";
        case Race::DUSK:
            return "Duskmarch";
        default:
            break;
        }

        return Race::String( race );
    }

    std::string getMonsterName( const int monsterId )
    {
        return fheroes2::getMonsterData( monsterId ).generalStats.untranslatedName;
    }

    int findFaction( const std::string & name )
    {
        const std::string plainName = getPlainName( name );

        const auto iter = std::find_if( Race::playableRaces.begin(), Race::playableRaces.end(), [&plainName]( const int race ) {
            return getPlainName( getFactionName( race ) ) == plainName || getPlainName( Race::String( race ) ) == plainName;
        } );
        return iter == Race::playableRaces.end() ? Race::NONE : *iter;
    }

    int findMonster( const std::string & name )
    {
        const std::string plainName = getPlainName( name );

        for ( int monsterId = Monster::UNKNOWN + 1; monsterId < Monster::MONSTER_COUNT; ++monsterId ) {
            const fheroes2::MonsterGeneralStats & stats = fheroes2::getMonsterData( monsterId ).generalStats;
            if ( Monster( monsterId ).isValid()
                 && ( getPlainName( stats.untranslatedName ) == plainName || getPlainName( stats.untranslatedPluralName ) == plainName ) ) {
                return monsterId;
            }
        }

        return Monster::UNKNOWN;
    }

    int findSpell( const std::string & name )
    {
        const std::string plainName = getPlainName( name );

        for ( const int32_t spellId : Spell::getAllSpellIdsSuitableForSpellBook() ) {
            if ( getPlainName( Spell( spellId ).GetName() ) == plainName ) {
                return spellId;
            }
        }

        return Spell::NONE;
    }

    int getCreature( const int race, const int level, const bool isUpgraded )
    {
        constexpr std::array<uint32_t, 6> dwellings{ DWELLING_MONSTER1, DWELLING_MONSTER2, DWELLING_MONSTER3, DWELLING_MONSTER4, DWELLING_MONSTER5, DWELLING_MONSTER6 };
        assert( level > 0 && static_cast<size_t>( level ) <= dwellings.size() );

        Monster monster( race, dwellings[level - 1] );

        while ( isUpgraded && monster.isAllowUpgrade() ) {
            monster = monster.GetUpgrade();
        }

        return monster.GetID();
    }

    double getCost( const std::vector<Stack> & stacks )
    {
        double result = 0;
        for ( const Stack & stack : stacks ) {
            result += stack.count * getGold( stack.monsterId );
        }

        return result;
    }

    std::string getArmyDescription( const std::vector<Stack> & stacks )
    {
        std::ostringstream os;
        for ( const Stack & stack : stacks ) {
            if ( &stack != &stacks.front() ) {
                os << ", ";
            }

            os << std::max( 1L, std::lround( stack.count ) ) << ' ' << getMonsterName( stack.monsterId );
        }

        return os.str();
    }

    std::vector<Stack> getReferenceArmy( const int race, const Stage stage, const bool isGoldLimited )
    {
        std::vector<Stack> best;
        double bestStrength = -1;

        for ( std::vector<Stack> & selection : getSelectionsOfCreatures( getAvailableCreatures( race, stage ) ) ) {
            if ( isGoldLimited ) {
                std::sort( selection.begin(), selection.end(), isWorthMoreGold );
                selection = hireInOrder( selection, getGoldLimit( stage ) );
            }

            double strength = 0;
            for ( const Stack & stack : selection ) {
                strength += getStrength( stack.monsterId ) * stack.count;
            }

            if ( strength > bestStrength ) {
                bestStrength = strength;
                best = std::move( selection );
            }
        }

        std::sort( best.begin(), best.end(),
                   []( const Stack & left, const Stack & right ) { return getStrength( left.monsterId ) * left.count > getStrength( right.monsterId ) * right.count; } );

        return best;
    }

    std::vector<std::vector<Stack>> getPossibleArmies( const int race, const Stage stage, const bool isGoldLimited )
    {
        std::vector<std::vector<Stack>> result;

        const auto addArmy = [&result]( std::vector<Stack> army ) {
            if ( std::none_of( result.begin(), result.end(), [&army]( const std::vector<Stack> & other ) { return isSameArmy( army, other ); } ) ) {
                result.push_back( std::move( army ) );
            }
        };

        for ( const std::vector<Stack> & selection : getSelectionsOfCreatures( getAvailableCreatures( race, stage ) ) ) {
            if ( !isGoldLimited ) {
                addArmy( selection );
                continue;
            }

            const double gold = getGoldLimit( stage );

            // The most powerful creatures first.
            std::vector<Stack> sorted = selection;
            std::reverse( sorted.begin(), sorted.end() );
            addArmy( hireInOrder( sorted, gold ) );

            // The creatures with the best value for gold first.
            std::sort( sorted.begin(), sorted.end(), isWorthMoreGold );
            addArmy( hireInOrder( sorted, gold ) );

            addArmy( hireEvenly( selection, gold ) );
        }

        return result;
    }
}
