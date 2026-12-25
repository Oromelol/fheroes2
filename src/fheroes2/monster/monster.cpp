/***************************************************************************
 *   fheroes2: https://github.com/ihhub/fheroes2                           *
 *   Copyright (C) 2019 - 2026                                             *
 *                                                                         *
 *   Free Heroes2 Engine: http://sourceforge.net/projects/fheroes2         *
 *   Copyright (C) 2009 by Andrey Afletdinov <fheroes2@gmail.com>          *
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

#include "monster.h"

#include <algorithm>
#include <cassert>
#include <vector>

#include "castle.h"
#include "custom_creature.h"
#include "icn.h"
#include "luck.h"
#include "morale.h"
#include "race.h"
#include "rand.h"
#include "resource.h"
#include "spell.h"
#include "translations.h"

uint32_t Monster::GetMissileICN( uint32_t monsterID )
{
    switch ( getStandInId( static_cast<int32_t>( monsterID ) ) ) {
    case Monster::ARCHER:
    case Monster::RANGER:
        return ICN::ARCH_MSL;
    case Monster::ORC:
    case Monster::ORC_CHIEF:
        return ICN::ORC__MSL;
    case Monster::TROLL:
        return ICN::TROLLMSL;
    case Monster::WAR_TROLL:
        return ICN::TROLL2MSL;
    case Monster::ELF:
    case Monster::GRAND_ELF:
        return ICN::ELF__MSL;
    case Monster::DRUID:
    case Monster::GREATER_DRUID:
        return ICN::DRUIDMSL;
    case Monster::CENTAUR:
        // Doesn't have own missile file, game falls back to ELF__MSL
        return ICN::ELF__MSL;
    case Monster::HALFLING:
        return ICN::HALFLMSL;
    case Monster::TITAN:
        return ICN::TITANMSL;
    case Monster::LICH:
    case Monster::POWER_LICH:
        return ICN::LICH_MSL;

    default:
        break;
    }

    const fheroes2::CustomCreature * creature = fheroes2::getCustomCreature( static_cast<int32_t>( monsterID ) );
    return creature != nullptr ? static_cast<uint32_t>( creature->missileIcnId ) : static_cast<uint32_t>( ICN::UNKNOWN );
}

Monster::Monster( const Spell & sp )
    : id( UNKNOWN )
{
    switch ( sp.GetID() ) {
    case Spell::SETEGUARDIAN:
    case Spell::SUMMONEELEMENT:
        id = EARTH_ELEMENT;
        break;

    case Spell::SETAGUARDIAN:
    case Spell::SUMMONAELEMENT:
        id = AIR_ELEMENT;
        break;

    case Spell::SETFGUARDIAN:
    case Spell::SUMMONFELEMENT:
        id = FIRE_ELEMENT;
        break;

    case Spell::SETWGUARDIAN:
    case Spell::SUMMONWELEMENT:
        id = WATER_ELEMENT;
        break;

    case Spell::HAUNT:
        id = GHOST;
        break;

    default:
        break;
    }
}

Monster::Monster( const int race, const uint32_t dw )
    : id( UNKNOWN )
{
    id = FromDwelling( race, dw ).id;
}

uint32_t Monster::GetAttack() const
{
    return fheroes2::getMonsterData( id ).battleStats.attack;
}

uint32_t Monster::GetDefense() const
{
    return fheroes2::getMonsterData( id ).battleStats.defense;
}

int Monster::GetMorale() const
{
    return Morale::NORMAL;
}

int Monster::GetLuck() const
{
    return Luck::NORMAL;
}

int Monster::GetRace() const
{
    return fheroes2::getMonsterData( id ).generalStats.race;
}

uint32_t Monster::GetShots() const
{
    return fheroes2::getMonsterData( id ).battleStats.shots;
}

double Monster::GetMonsterStrength( int attack /* = -1 */, int defense /* = -1 */ ) const
{
    // TODO: do not use virtual functions when calculating strength for troops without hero's skills.

    if ( attack < 0 ) {
        // This is a virtual function that can be overridden in subclasses and take into account various bonuses (for example, hero bonuses)
        attack = GetAttack();
    }

    if ( defense < 0 ) {
        // This is a virtual function that can be overridden in subclasses and take into account various bonuses (for example, hero bonuses)
        defense = GetDefense();
    }

    const double attackDefense = 1.0 + attack * 0.1 + defense * 0.05;

    return attackDefense * fheroes2::getMonsterData( id ).battleStats.monsterBaseStrength;
}

uint32_t Monster::GetRNDSize() const
{
    if ( !isValid() )
        return 0;

    const uint32_t defaultArmySizePerLevel[7] = { 0, 50, 30, 25, 25, 12, 8 };
    uint32_t result = 0;

    // Check for outliers
    switch ( id ) {
    case PEASANT:
        result = 80;
        break;
    case ROGUE:
        result = 40;
        break;
    case PIKEMAN:
    case VETERAN_PIKEMAN:
    case WOLF:
    case ELF:
    case GRAND_ELF:
        result = 30;
        break;
    case GARGOYLE:
        result = 25;
        break;
    case GHOST:
    case MEDUSA:
    case SHADE:
    case DUSKWRAITH:
        result = 20;
        break;
    case MINOTAUR:
    case MINOTAUR_KING:
    case ROC:
    case VAMPIRE:
    case VAMPIRE_LORD:
    case UNICORN:
        result = 16;
        break;
    case CAVALRY:
    case CHAMPION:
    case LANCER:
    case BANNERET:
        result = 18;
        break;
    case PALADIN:
    case CRUSADER:
    case CYCLOPS:
    case PHOENIX:
        result = 12;
        break;
    default:
        // for most units default range is okay
        result = defaultArmySizePerLevel[GetMonsterLevel()];
        break;
    }

    return ( result > 1 ) ? Rand::Get( result / 2, result ) : 1;
}

bool Monster::isAbilityPresent( const fheroes2::MonsterAbilityType abilityType ) const
{
    return fheroes2::isAbilityPresent( fheroes2::getMonsterData( id ).battleStats.abilities, abilityType );
}

bool Monster::isWeaknessPresent( const fheroes2::MonsterWeaknessType weaknessType ) const
{
    return fheroes2::isWeaknessPresent( fheroes2::getMonsterData( id ).battleStats.weaknesses, weaknessType );
}

Monster Monster::GetDowngrade() const
{
    switch ( id ) {
    case RANGER:
        return Monster( ARCHER );
    case VETERAN_PIKEMAN:
        return Monster( PIKEMAN );
    case MASTER_SWORDSMAN:
        return Monster( SWORDSMAN );
    case CHAMPION:
        return Monster( CAVALRY );
    case CRUSADER:
        return Monster( PALADIN );
    case ORC_CHIEF:
        return Monster( ORC );
    case OGRE_LORD:
        return Monster( OGRE );
    case WAR_TROLL:
        return Monster( TROLL );
    case BATTLE_DWARF:
        return Monster( DWARF );
    case GRAND_ELF:
        return Monster( ELF );
    case GREATER_DRUID:
        return Monster( DRUID );
    case MUTANT_ZOMBIE:
        return Monster( ZOMBIE );
    case ROYAL_MUMMY:
        return Monster( MUMMY );
    case VAMPIRE_LORD:
        return Monster( VAMPIRE );
    case POWER_LICH:
        return Monster( LICH );
    case MINOTAUR_KING:
        return Monster( MINOTAUR );
    case RED_DRAGON:
        return Monster( GREEN_DRAGON );
    case BLACK_DRAGON:
        return Monster( RED_DRAGON );
    case STEEL_GOLEM:
        return Monster( IRON_GOLEM );
    case ARCHMAGE:
        return Monster( MAGE );
    case TITAN:
        return Monster( GIANT );
    case IRON_CHAINGUARD:
        return Monster( CHAINGUARD );
    case GREAT_KILN:
        return Monster( KILN );
    case CROWNED_TYRANT:
        return Monster( TYRANT );
    case GREAT_TIDEWALKER:
        return Monster( TIDEWALKER );
    case WHITE_FIREBRAND:
        return Monster( FIREBRAND );
    case PRIMORDIAL:
        return Monster( DORMANT_PRIMORDIAL );
    case FAR_OUTRIDER:
        return Monster( OUTRIDER );
    case DUSKWRAITH:
        return Monster( SHADE );
    case BANNERET:
        return Monster( LANCER );
    case HIGH_CAIRN_KING:
        return Monster( CAIRN_KING );

    default:
        break;
    }

    return Monster( id );
}

Monster Monster::GetUpgrade() const
{
    switch ( id ) {
    case ARCHER:
        return Monster( RANGER );
    case PIKEMAN:
        return Monster( VETERAN_PIKEMAN );
    case SWORDSMAN:
        return Monster( MASTER_SWORDSMAN );
    case CAVALRY:
        return Monster( CHAMPION );
    case PALADIN:
        return Monster( CRUSADER );
    case ORC:
        return Monster( ORC_CHIEF );
    case OGRE:
        return Monster( OGRE_LORD );
    case TROLL:
        return Monster( WAR_TROLL );
    case DWARF:
        return Monster( BATTLE_DWARF );
    case ELF:
        return Monster( GRAND_ELF );
    case DRUID:
        return Monster( GREATER_DRUID );
    case ZOMBIE:
        return Monster( MUTANT_ZOMBIE );
    case MUMMY:
        return Monster( ROYAL_MUMMY );
    case VAMPIRE:
        return Monster( VAMPIRE_LORD );
    case LICH:
        return Monster( POWER_LICH );
    case MINOTAUR:
        return Monster( MINOTAUR_KING );
    case GREEN_DRAGON:
        return Monster( RED_DRAGON );
    case RED_DRAGON:
        return Monster( BLACK_DRAGON );
    case IRON_GOLEM:
        return Monster( STEEL_GOLEM );
    case MAGE:
        return Monster( ARCHMAGE );
    case GIANT:
        return Monster( TITAN );
    case CHAINGUARD:
        return Monster( IRON_CHAINGUARD );
    case KILN:
        return Monster( GREAT_KILN );
    case TYRANT:
        return Monster( CROWNED_TYRANT );
    case TIDEWALKER:
        return Monster( GREAT_TIDEWALKER );
    case FIREBRAND:
        return Monster( WHITE_FIREBRAND );
    case DORMANT_PRIMORDIAL:
        return Monster( PRIMORDIAL );
    case OUTRIDER:
        return Monster( FAR_OUTRIDER );
    case SHADE:
        return Monster( DUSKWRAITH );
    case LANCER:
        return Monster( BANNERET );
    case CAIRN_KING:
        return Monster( HIGH_CAIRN_KING );

    default:
        break;
    }

    return Monster( id );
}

Monster Monster::FromDwelling( int race, uint32_t dwelling )
{
    switch ( dwelling ) {
    case DWELLING_MONSTER1:
        switch ( race ) {
        case Race::KNGT:
            return Monster( PEASANT );
        case Race::INFR:
            return Monster( CINDERLING );
        case Race::BARB:
            return Monster( GOBLIN );
        case Race::SORC:
            return Monster( SPRITE );
        case Race::WRLK:
            return Monster( CENTAUR );
        case Race::WZRD:
            return Monster( HALFLING );
        case Race::NECR:
            return Monster( SKELETON );
        case Race::ELEM:
            return Monster( PEBBLING );
        case Race::DUSK:
            return Monster( LAMPLIGHTER );
        default:
            break;
        }
        break;

    case DWELLING_MONSTER2:
        switch ( race ) {
        case Race::KNGT:
            return Monster( ARCHER );
        case Race::INFR:
            return Monster( CHAINGUARD );
        case Race::BARB:
            return Monster( ORC );
        case Race::SORC:
            return Monster( DWARF );
        case Race::WRLK:
            return Monster( GARGOYLE );
        case Race::WZRD:
            return Monster( BOAR );
        case Race::NECR:
            return Monster( ZOMBIE );
        case Race::ELEM:
            return Monster( TIDEWALKER );
        case Race::DUSK:
            return Monster( OUTRIDER );
        default:
            break;
        }
        break;

    case DWELLING_UPGRADE2:
        switch ( race ) {
        case Race::KNGT:
            return Monster( RANGER );
        case Race::INFR:
            return Monster( IRON_CHAINGUARD );
        case Race::BARB:
            return Monster( ORC_CHIEF );
        case Race::SORC:
            return Monster( BATTLE_DWARF );
        case Race::WRLK:
            return Monster( GARGOYLE );
        case Race::WZRD:
            return Monster( BOAR );
        case Race::NECR:
            return Monster( MUTANT_ZOMBIE );
        case Race::ELEM:
            return Monster( GREAT_TIDEWALKER );
        case Race::DUSK:
            return Monster( FAR_OUTRIDER );
        default:
            break;
        }
        break;

    case DWELLING_MONSTER3:
        switch ( race ) {
        case Race::KNGT:
            return Monster( PIKEMAN );
        case Race::INFR:
            return Monster( EMBER_BAT );
        case Race::BARB:
            return Monster( WOLF );
        case Race::SORC:
            return Monster( ELF );
        case Race::WRLK:
            return Monster( GRIFFIN );
        case Race::WZRD:
            return Monster( IRON_GOLEM );
        case Race::NECR:
            return Monster( MUMMY );
        case Race::ELEM:
            return Monster( GALEWING );
        case Race::DUSK:
            return Monster( MOORHORN );
        default:
            break;
        }
        break;

    case DWELLING_UPGRADE3:
        switch ( race ) {
        case Race::KNGT:
            return Monster( VETERAN_PIKEMAN );
        case Race::INFR:
            return Monster( EMBER_BAT );
        case Race::BARB:
            return Monster( WOLF );
        case Race::SORC:
            return Monster( GRAND_ELF );
        case Race::WRLK:
            return Monster( GRIFFIN );
        case Race::WZRD:
            return Monster( STEEL_GOLEM );
        case Race::NECR:
            return Monster( ROYAL_MUMMY );
        case Race::ELEM:
            return Monster( GALEWING );
        case Race::DUSK:
            return Monster( MOORHORN );
        default:
            break;
        }
        break;

    case DWELLING_MONSTER4:
        switch ( race ) {
        case Race::KNGT:
            return Monster( SWORDSMAN );
        case Race::INFR:
            return Monster( KILN );
        case Race::BARB:
            return Monster( OGRE );
        case Race::SORC:
            return Monster( DRUID );
        case Race::WRLK:
            return Monster( MINOTAUR );
        case Race::WZRD:
            return Monster( ROC );
        case Race::NECR:
            return Monster( VAMPIRE );
        case Race::ELEM:
            return Monster( FIREBRAND );
        case Race::DUSK:
            return Monster( SHADE );
        default:
            break;
        }
        break;

    case DWELLING_UPGRADE4:
        switch ( race ) {
        case Race::KNGT:
            return Monster( MASTER_SWORDSMAN );
        case Race::INFR:
            return Monster( GREAT_KILN );
        case Race::BARB:
            return Monster( OGRE_LORD );
        case Race::SORC:
            return Monster( GREATER_DRUID );
        case Race::WRLK:
            return Monster( MINOTAUR_KING );
        case Race::WZRD:
            return Monster( ROC );
        case Race::NECR:
            return Monster( VAMPIRE_LORD );
        case Race::ELEM:
            return Monster( WHITE_FIREBRAND );
        case Race::DUSK:
            return Monster( DUSKWRAITH );
        default:
            break;
        }
        break;

    case DWELLING_MONSTER5:
        switch ( race ) {
        case Race::KNGT:
            return Monster( CAVALRY );
        case Race::INFR:
            return Monster( MAGMA_SCORPION );
        case Race::BARB:
            return Monster( TROLL );
        case Race::SORC:
            return Monster( UNICORN );
        case Race::WRLK:
            return Monster( HYDRA );
        case Race::WZRD:
            return Monster( MAGE );
        case Race::NECR:
            return Monster( LICH );
        case Race::ELEM:
            return Monster( THUNDERHEAD );
        case Race::DUSK:
            return Monster( LANCER );
        default:
            break;
        }
        break;

    case DWELLING_UPGRADE5:
        switch ( race ) {
        case Race::KNGT:
            return Monster( CHAMPION );
        case Race::INFR:
            return Monster( MAGMA_SCORPION );
        case Race::BARB:
            return Monster( WAR_TROLL );
        case Race::SORC:
            return Monster( UNICORN );
        case Race::WRLK:
            return Monster( HYDRA );
        case Race::WZRD:
            return Monster( ARCHMAGE );
        case Race::NECR:
            return Monster( POWER_LICH );
        case Race::ELEM:
            return Monster( THUNDERHEAD );
        case Race::DUSK:
            return Monster( BANNERET );
        default:
            break;
        }
        break;

    case DWELLING_MONSTER6:
        switch ( race ) {
        case Race::KNGT:
            return Monster( PALADIN );
        case Race::INFR:
            return Monster( TYRANT );
        case Race::BARB:
            return Monster( CYCLOPS );
        case Race::SORC:
            return Monster( PHOENIX );
        case Race::WRLK:
            return Monster( GREEN_DRAGON );
        case Race::WZRD:
            return Monster( GIANT );
        case Race::NECR:
            return Monster( BONE_DRAGON );
        case Race::ELEM:
            return Monster( DORMANT_PRIMORDIAL );
        case Race::DUSK:
            return Monster( CAIRN_KING );
        default:
            break;
        }
        break;

    case DWELLING_UPGRADE6:
        switch ( race ) {
        case Race::KNGT:
            return Monster( CRUSADER );
        case Race::INFR:
            return Monster( CROWNED_TYRANT );
        case Race::BARB:
            return Monster( CYCLOPS );
        case Race::SORC:
            return Monster( PHOENIX );
        case Race::WRLK:
            return Monster( RED_DRAGON );
        case Race::WZRD:
            return Monster( TITAN );
        case Race::NECR:
            return Monster( BONE_DRAGON );
        case Race::ELEM:
            return Monster( PRIMORDIAL );
        case Race::DUSK:
            return Monster( HIGH_CAIRN_KING );
        default:
            break;
        }
        break;

    case DWELLING_UPGRADE7:
        switch ( race ) {
        case Race::KNGT:
            return Monster( CRUSADER );
        case Race::INFR:
            return Monster( CROWNED_TYRANT );
        case Race::BARB:
            return Monster( CYCLOPS );
        case Race::SORC:
            return Monster( PHOENIX );
        case Race::WRLK:
            return Monster( BLACK_DRAGON );
        case Race::WZRD:
            return Monster( TITAN );
        case Race::NECR:
            return Monster( BONE_DRAGON );
        case Race::ELEM:
            return Monster( PRIMORDIAL );
        case Race::DUSK:
            return Monster( HIGH_CAIRN_KING );
        default:
            break;
        }
        break;

    default:
        break;
    }

    return Monster( UNKNOWN );
}

int32_t Monster::getStandInId( const int32_t monsterId )
{
    if ( fheroes2::getCustomCreature( monsterId ) != nullptr ) {
        // The creature has its own images.
        return monsterId;
    }

    switch ( monsterId ) {
    case CINDERLING:
        return GOBLIN;
    case CHAINGUARD:
        return PIKEMAN;
    case IRON_CHAINGUARD:
        return VETERAN_PIKEMAN;
    case EMBER_BAT:
        return GARGOYLE;
    case KILN:
        return TROLL;
    case GREAT_KILN:
        return WAR_TROLL;
    case MAGMA_SCORPION:
        return MEDUSA;
    case TYRANT:
        return GIANT;
    case CROWNED_TYRANT:
        return TITAN;
    case PEBBLING:
        return HALFLING;
    case TIDEWALKER:
        return WATER_ELEMENT;
    case GREAT_TIDEWALKER:
        return WATER_ELEMENT;
    case GALEWING:
        return ROC;
    case FIREBRAND:
        return MAGE;
    case WHITE_FIREBRAND:
        return ARCHMAGE;
    case THUNDERHEAD:
        return AIR_ELEMENT;
    case DORMANT_PRIMORDIAL:
        return EARTH_ELEMENT;
    case PRIMORDIAL:
        return EARTH_ELEMENT;
    case LAMPLIGHTER:
        return ROGUE;
    case OUTRIDER:
    case FAR_OUTRIDER:
        return CENTAUR;
    case MOORHORN:
        return BOAR;
    case SHADE:
    case DUSKWRAITH:
        return GHOST;
    case LANCER:
        return CAVALRY;
    case BANNERET:
        return CHAMPION;
    case CAIRN_KING:
        return IRON_GOLEM;
    case HIGH_CAIRN_KING:
        return STEEL_GOLEM;
    default:
        break;
    }

    return monsterId;
}

Monster Monster::Rand( const LevelType type )
{
    static std::vector<Monster> allMonsters;
    static std::vector<Monster> monstersVec[static_cast<int>( LevelType::LEVEL_4 )];

    if ( allMonsters.empty() ) {
        for ( int i = UNKNOWN + 1; i < MONSTER_COUNT; ++i ) {
            const Monster monster( i );
            if ( !monster.isValid() ) {
                // Random monster placeholders are located between the original and custom creatures.
                continue;
            }

            allMonsters.push_back( monster );

            if ( monster.GetRandomUnitLevel() > LevelType::LEVEL_ANY )
                monstersVec[static_cast<int>( monster.GetRandomUnitLevel() ) - 1].push_back( monster );
        }
    }

    if ( type == LevelType::LEVEL_ANY )
        return Rand::Get( allMonsters );

    return Rand::Get( monstersVec[static_cast<int>( type ) - 1] );
}

Monster::LevelType Monster::GetRandomUnitLevel() const
{
    switch ( id ) {
    case PEASANT:
    case ARCHER:
    case GOBLIN:
    case ORC:
    case SPRITE:
    case CENTAUR:
    case HALFLING:
    case SKELETON:
    case ZOMBIE:
    case ROGUE:
    case CINDERLING:
    case PEBBLING:
    case LAMPLIGHTER:
    case OUTRIDER:
    case RANDOM_MONSTER_LEVEL_1:
        return LevelType::LEVEL_1;

    case RANGER:
    case PIKEMAN:
    case VETERAN_PIKEMAN:
    case ORC_CHIEF:
    case WOLF:
    case DWARF:
    case BATTLE_DWARF:
    case ELF:
    case GRAND_ELF:
    case GARGOYLE:
    case BOAR:
    case IRON_GOLEM:
    case MUTANT_ZOMBIE:
    case MUMMY:
    case NOMAD:
    case THORNSHELL:
    case CHAINGUARD:
    case IRON_CHAINGUARD:
    case EMBER_BAT:
    case TIDEWALKER:
    case GREAT_TIDEWALKER:
    case FAR_OUTRIDER:
    case MOORHORN:
    case RANDOM_MONSTER_LEVEL_2:
        return LevelType::LEVEL_2;

    case SWORDSMAN:
    case MASTER_SWORDSMAN:
    case CAVALRY:
    case CHAMPION:
    case OGRE:
    case OGRE_LORD:
    case TROLL:
    case WAR_TROLL:
    case DRUID:
    case GREATER_DRUID:
    case GRIFFIN:
    case MINOTAUR:
    case MINOTAUR_KING:
    case STEEL_GOLEM:
    case ROC:
    case MAGE:
    case ARCHMAGE:
    case ROYAL_MUMMY:
    case VAMPIRE:
    case VAMPIRE_LORD:
    case LICH:
    case GHOST:
    case MEDUSA:
    case EARTH_ELEMENT:
    case AIR_ELEMENT:
    case FIRE_ELEMENT:
    case WATER_ELEMENT:
    case KILN:
    case GREAT_KILN:
    case GALEWING:
    case FIREBRAND:
    case WHITE_FIREBRAND:
    case THUNDERHEAD:
    case SHADE:
    case DUSKWRAITH:
    case LANCER:
    case BANNERET:
    case RANDOM_MONSTER_LEVEL_3:
        return LevelType::LEVEL_3;

    case PALADIN:
    case CRUSADER:
    case CYCLOPS:
    case UNICORN:
    case PHOENIX:
    case HYDRA:
    case GREEN_DRAGON:
    case RED_DRAGON:
    case BLACK_DRAGON:
    case GIANT:
    case TITAN:
    case POWER_LICH:
    case BONE_DRAGON:
    case GENIE:
    case MAGMA_SCORPION:
    case TYRANT:
    case CROWNED_TYRANT:
    case DORMANT_PRIMORDIAL:
    case PRIMORDIAL:
    case CAIRN_KING:
    case HIGH_CAIRN_KING:
    case RANDOM_MONSTER_LEVEL_4:
        return LevelType::LEVEL_4;

    case RANDOM_MONSTER:
        switch ( Rand::Get( 0, 3 ) ) {
        default:
            return LevelType::LEVEL_1;
        case 1:
            return LevelType::LEVEL_2;
        case 2:
            return LevelType::LEVEL_3;
        case 3:
            return LevelType::LEVEL_4;
        }

    default:
        break;
    }

    return LevelType::LEVEL_ANY;
}

uint32_t Monster::GetDwelling() const
{
    switch ( id ) {
    case PEASANT:
    case GOBLIN:
    case SPRITE:
    case CENTAUR:
    case HALFLING:
    case SKELETON:
    case CINDERLING:
    case PEBBLING:
    case LAMPLIGHTER:
        return DWELLING_MONSTER1;

    case ARCHER:
    case ORC:
    case ZOMBIE:
    case DWARF:
    case GARGOYLE:
    case BOAR:
    case CHAINGUARD:
    case TIDEWALKER:
    case OUTRIDER:
        return DWELLING_MONSTER2;

    case RANGER:
    case ORC_CHIEF:
    case BATTLE_DWARF:
    case MUTANT_ZOMBIE:
    case IRON_CHAINGUARD:
    case GREAT_TIDEWALKER:
    case FAR_OUTRIDER:
        return DWELLING_UPGRADE2;

    case PIKEMAN:
    case WOLF:
    case ELF:
    case IRON_GOLEM:
    case MUMMY:
    case GRIFFIN:
    case EMBER_BAT:
    case GALEWING:
    case MOORHORN:
        return DWELLING_MONSTER3;

    case VETERAN_PIKEMAN:
    case GRAND_ELF:
    case STEEL_GOLEM:
    case ROYAL_MUMMY:
        return DWELLING_UPGRADE3;

    case SWORDSMAN:
    case OGRE:
    case DRUID:
    case MINOTAUR:
    case ROC:
    case VAMPIRE:
    case KILN:
    case FIREBRAND:
    case SHADE:
        return DWELLING_MONSTER4;

    case MASTER_SWORDSMAN:
    case OGRE_LORD:
    case GREATER_DRUID:
    case MINOTAUR_KING:
    case VAMPIRE_LORD:
    case GREAT_KILN:
    case WHITE_FIREBRAND:
    case DUSKWRAITH:
        return DWELLING_UPGRADE4;

    case CAVALRY:
    case TROLL:
    case MAGE:
    case LICH:
    case UNICORN:
    case HYDRA:
    case MAGMA_SCORPION:
    case THUNDERHEAD:
    case LANCER:
        return DWELLING_MONSTER5;

    case CHAMPION:
    case WAR_TROLL:
    case ARCHMAGE:
    case POWER_LICH:
    case BANNERET:
        return DWELLING_UPGRADE5;

    case PALADIN:
    case CYCLOPS:
    case PHOENIX:
    case GREEN_DRAGON:
    case GIANT:
    case BONE_DRAGON:
    case TYRANT:
    case DORMANT_PRIMORDIAL:
    case CAIRN_KING:
        return DWELLING_MONSTER6;

    case CRUSADER:
    case RED_DRAGON:
    case TITAN:
    case CROWNED_TYRANT:
    case PRIMORDIAL:
    case HIGH_CAIRN_KING:
        return DWELLING_UPGRADE6;

    case BLACK_DRAGON:
        return DWELLING_UPGRADE7;

    default:
        break;
    }

    return 0;
}

const char * Monster::GetName() const
{
    return _( fheroes2::getMonsterData( id ).generalStats.untranslatedName );
}

const char * Monster::GetMultiName() const
{
    return _( fheroes2::getMonsterData( id ).generalStats.untranslatedPluralName );
}

const char * Monster::GetPluralName( uint32_t count ) const
{
    const fheroes2::MonsterGeneralStats & generalStats = fheroes2::getMonsterData( id ).generalStats;
    return count == 1 ? _( generalStats.untranslatedName ) : _( generalStats.untranslatedPluralName );
}

const char * Monster::getRandomRaceMonstersName( const uint32_t building )
{
    switch ( building ) {
    case DWELLING_MONSTER1:
        return _( "randomRace|level 1 creatures" );
    case DWELLING_MONSTER2:
    case DWELLING_UPGRADE2:
        return _( "randomRace|level 2 creatures" );
    case DWELLING_MONSTER3:
    case DWELLING_UPGRADE3:
        return _( "randomRace|level 3 creatures" );
    case DWELLING_MONSTER4:
    case DWELLING_UPGRADE4:
        return _( "randomRace|level 4 creatures" );
    case DWELLING_MONSTER5:
    case DWELLING_UPGRADE5:
        return _( "randomRace|level 5 creatures" );
    case DWELLING_MONSTER6:
    case DWELLING_UPGRADE6:
    case DWELLING_UPGRADE7:
        return _( "randomRace|level 6 creatures" );
    default:
        assert( 0 );
        return _( "Unknown Monsters" );
    }
}

int32_t Monster::ICNMonh() const
{
    if ( id >= PEASANT && id <= WATER_ELEMENT ) {
        return ICN::MONH0000 + id - PEASANT;
    }

    if ( id >= CINDERLING && id <= CROWNED_TYRANT ) {
        return ICN::MONH_CINDERLING + id - CINDERLING;
    }

    if ( id >= PEBBLING && id <= PRIMORDIAL ) {
        return ICN::MONH_PEBBLING + id - PEBBLING;
    }

    if ( id >= LAMPLIGHTER && id <= HIGH_CAIRN_KING ) {
        return ICN::MONH_LAMPLIGHTER + id - LAMPLIGHTER;
    }

    const fheroes2::CustomCreature * creature = fheroes2::getCustomCreature( id );
    return creature != nullptr ? creature->portraitIcnId : ICN::UNKNOWN;
}

Funds Monster::GetUpgradeCost() const
{
    const Monster upgr = GetUpgrade();
    if ( id == upgr.id ) {
        return {};
    }

    return ( upgr.GetCost() - GetCost() ) * 2;
}

uint32_t Monster::GetCountFromHitPoints( const Monster & mons, const uint32_t hp )
{
    if ( hp == 0 ) {
        return 0;
    }

    const uint32_t singleMonsterHP = mons.GetHitPoints();
    const uint32_t quotient = hp / singleMonsterHP;
    const uint32_t remainder = hp % singleMonsterHP;

    return ( remainder > 0 ? quotient + 1 : quotient );
}
