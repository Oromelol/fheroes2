/***************************************************************************
 *   fheroes2: https://github.com/ihhub/fheroes2                           *
 *   Copyright (C) 2026                                                    *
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

#include "custom_town.h"

#include <algorithm>
#include <array>
#include <cassert>
#include <initializer_list>
#include <set>

#include "castle.h"
#include "game_assets.h"
#include "h2d.h"
#include "heroes.h"
#include "icn.h"
#include "image.h"
#include "race.h"

namespace
{
    std::string getImageName( const fheroes2::CustomTown & town, const char * name )
    {
        std::string result( town.assetName );
        result += '_';
        result += name;

        return result;
    }

    std::string getNumberedImageName( const fheroes2::CustomTown & town, const char * name, const uint32_t number )
    {
        assert( number < 100 );

        return getImageName( town, name ) + ( number < 10 ? "_0" : "_" ) + std::to_string( number ) + ".image";
    }

    // A town and its shadow on the Adventure Map consist of 16 tiles each.
    constexpr size_t mapImagesPerTown{ 16 };

    // Every hero has a large portrait. They are followed by the small ones.
    constexpr uint32_t heroesPerRace{ 9 };

    const char * const racePictureName{ "race_picture" };

    struct NumberedImages final
    {
        int icnId{ 0 };
        const char * assetName{ nullptr };
        uint32_t count{ 0 };
    };

    std::array<NumberedImages, 7> getNumberedImages( const fheroes2::CustomTown & town )
    {
        return { { { town.backgroundIcnId, "background", 1 },
                   { town.battleIcnId, "battle", 27 },
                   { town.captainIcnId, "captain_portrait", 4 },
                   { town.battleCaptainIcnId, "battle_captain", 11 },
                   { town.heroPortraitIcnId, "hero_portrait", heroesPerRace * 2 },
                   { town.battleHeroIcnId, "battle_hero", 19 },
                   { town.sceneIcnId, "creature_scene", 1 } } };
    }

    const char * getMapImageName( const bool isCastle, const bool isShadow )
    {
        if ( isCastle ) {
            return isShadow ? "map_castle_shadow" : "map_castle";
        }

        return isShadow ? "map_town_shadow" : "map_town";
    }

    void readMapImages( const bool isShadow, std::vector<fheroes2::Sprite> & images )
    {
        for ( const fheroes2::CustomTown & town : fheroes2::getCustomTowns() ) {
            const size_t firstIndex = town.mapImageIndex;
            if ( images.size() < firstIndex + mapImagesPerTown * 2 ) {
                images.resize( firstIndex + mapImagesPerTown * 2 );
            }

            for ( const bool isCastle : { true, false } ) {
                const char * name = getMapImageName( isCastle, isShadow );
                const size_t offset = firstIndex + ( isCastle ? 0 : mapImagesPerTown );

                for ( uint32_t i = 0; i < mapImagesPerTown; ++i ) {
                    fheroes2::h2d::readCreatureImage( getNumberedImageName( town, name, i ), images[offset + i] );
                }
            }
        }
    }
}

namespace fheroes2
{
    const std::vector<CustomTown> & getCustomTowns()
    {
        static const std::vector<CustomTown> towns{
            { Race::INFR,
              "cinder_court",
              ICN::TOWNBKG_INFR,
              ICN::TWNIBAY,
              ICN::TWNIBOAT,
              ICN::CSTLINFR,
              ICN::CASTLE_INFR,
              ICN::CAPTAIN_INFR,
              ICN::CMBTCAP_INFR,
              ICN::HEROES_INFR,
              Heroes::ASHKAREL,
              ICN::CMBTHRO_INFR,
              firstCustomRaceIconIndex,
              ICN::SCENE_INFR,
              0,
              {
                  { 0, "icon_mage_guild3" }, { 1, "icon_thieves_guild" }, { 2, "icon_tavern" },      { 3, "icon_shipyard" },     { 4, "icon_well" },
                  { 6, "icon_castle" },      { 7, "icon_statue" },        { 8, "icon_left_turret" }, { 9, "icon_right_turret" }, { 10, "icon_marketplace" },
                  { 11, "icon_wel2" },       { 12, "icon_moat" },         { 13, "icon_special" },    { 15, "icon_captain" },     { 19, "icon_dwelling1" },
                  { 20, "icon_dwelling2" },  { 21, "icon_dwelling3" },    { 22, "icon_dwelling4" },  { 23, "icon_dwelling5" },   { 24, "icon_dwelling6" },
                  { 25, "icon_upgrade2" },   { 27, "icon_upgrade4" },     { 29, "icon_upgrade6" },
              },
              {
                  // building | ICN ID | first index | asset name | number of images | area
                  { BUILD_TENT, ICN::UNKNOWN, 0, nullptr, 0, { 118, 94, 64, 38 } },
                  { BUILD_WEL2, ICN::TWNIWEL2, 0, "wel2", 1, { 208, 194, 75, 36 } },
                  { BUILD_CASTLE, ICN::TWNICSTL, 0, "castle", 6, { 10, 4, 236, 139 } },
                  { BUILD_CAPTAIN, ICN::TWNICAPT, 0, "captain", 6, { 266, 69, 46, 70 } },
                  { BUILD_LEFTTURRET, ICN::TWNILTUR, 0, "left_turret", 6, { 1, 61, 34, 89 } },
                  { BUILD_RIGHTTURRET, ICN::TWNIRTUR, 0, "right_turret", 6, { 221, 61, 34, 89 } },
                  { BUILD_MOAT, ICN::TWNIMOAT, 0, "moat", 6, { 0, 119, 262, 40 } },
                  { DWELLING_MONSTER3, ICN::TWNIDW_2, 0, "dwelling3", 6, { 364, 46, 69, 90 } },
                  { BUILD_TAVERN, ICN::TWNITVRN, 0, "tavern", 6, { 408, 110, 80, 51 } },
                  { BUILD_MAGEGUILD1, ICN::TWNIMAGE, 0, "mage_guild1", 6, { 304, 122, 68, 61 } },
                  { BUILD_MAGEGUILD2, ICN::TWNIMAGE, 6, "mage_guild2", 6, { 304, 103, 68, 80 } },
                  { BUILD_MAGEGUILD3, ICN::TWNIMAGE, 12, "mage_guild3", 6, { 304, 85, 68, 98 } },
                  { BUILD_MAGEGUILD4, ICN::TWNIMAGE, 18, "mage_guild4", 6, { 304, 66, 68, 117 } },
                  { BUILD_MAGEGUILD5, ICN::TWNIMAGE, 24, "mage_guild5", 6, { 304, 47, 68, 136 } },
                  { BUILD_THIEVESGUILD, ICN::TWNITHIE, 0, "thieves_guild", 1, { 9, 130, 39, 64 } },
                  { BUILD_MARKETPLACE, ICN::TWNIMARK, 0, "marketplace", 1, { 171, 159, 88, 31 } },
                  { DWELLING_MONSTER6, ICN::TWNIDW_5, 0, "dwelling6", 6, { 473, 13, 167, 204 } },
                  { DWELLING_UPGRADE6, ICN::TWNIUP_5, 0, "upgrade6", 6, { 473, 13, 167, 204 } },
                  { DWELLING_MONSTER2, ICN::TWNIDW_1, 0, "dwelling2", 6, { 60, 151, 68, 59 } },
                  { DWELLING_UPGRADE2, ICN::TWNIUP_1, 0, "upgrade2", 6, { 41, 143, 87, 67 } },
                  { BUILD_SPEC, ICN::TWNISPEC, 0, "special", 6, { 374, 193, 85, 48 } },
                  { DWELLING_MONSTER1, ICN::TWNIDW_0, 0, "dwelling1", 6, { 127, 211, 76, 32 } },
                  { DWELLING_MONSTER4, ICN::TWNIDW_3, 0, "dwelling4", 6, { 268, 163, 104, 71 } },
                  { DWELLING_UPGRADE4, ICN::TWNIUP_3, 0, "upgrade4", 6, { 268, 163, 104, 71 } },
                  { DWELLING_MONSTER5, ICN::TWNIDW_4, 0, "dwelling5", 1, { 0, 189, 114, 67 } },
                  { BUILD_WELL, ICN::TWNIWELL, 0, "well", 1, { 357, 217, 38, 36 } },
                  { BUILD_NOTHING, ICN::TWNIBAY, 0, "bay", 6, { 485, 211, 155, 45 } },
                  { BUILD_SHIPYARD, ICN::TWNIDOCK, 0, "shipyard", 1, { 542, 200, 84, 50 } },
                  { BUILD_NOTHING, ICN::TWNIBOAT, 0, "boat", 6, { 505, 199, 62, 48 } },
                  { BUILD_STATUE, ICN::TWNISTAT, 0, "statue", 1, { 251, 199, 30, 57 } },
              } },
            { Race::ELEM,
              "fourfold",
              ICN::TOWNBKG_ELEM,
              ICN::TWNEBAY,
              ICN::TWNEBOAT,
              ICN::CSTLELEM,
              ICN::CASTLE_ELEM,
              ICN::CAPTAIN_ELEM,
              ICN::CMBTCAP_ELEM,
              ICN::HEROES_ELEM,
              Heroes::TAMSEL,
              ICN::CMBTHRO_ELEM,
              firstCustomRaceIconIndex + 2,
              ICN::SCENE_ELEM,
              32,
              {
                  { 0, "icon_mage_guild3" }, { 1, "icon_thieves_guild" }, { 2, "icon_tavern" },      { 3, "icon_shipyard" },     { 4, "icon_well" },
                  { 6, "icon_castle" },      { 7, "icon_statue" },        { 8, "icon_left_turret" }, { 9, "icon_right_turret" }, { 10, "icon_marketplace" },
                  { 11, "icon_wel2" },       { 12, "icon_moat" },         { 13, "icon_special" },    { 15, "icon_captain" },     { 19, "icon_dwelling1" },
                  { 20, "icon_dwelling2" },  { 21, "icon_dwelling3" },    { 22, "icon_dwelling4" },  { 23, "icon_dwelling5" },   { 24, "icon_dwelling6" },
                  { 25, "icon_upgrade2" },   { 27, "icon_upgrade4" },     { 29, "icon_upgrade6" },
              },
              {
                  // building | ICN ID | first index | asset name | number of images | area
                  { BUILD_TENT, ICN::UNKNOWN, 0, nullptr, 0, { 456, 100, 64, 38 } },
                  { DWELLING_MONSTER3, ICN::TWNEDW_2, 0, "dwelling3", 6, { 211, 35, 110, 97 } },
                  { BUILD_CASTLE, ICN::TWNECSTL, 0, "castle", 6, { 348, 4, 236, 145 } },
                  { BUILD_CAPTAIN, ICN::TWNECAPT, 0, "captain", 6, { 296, 62, 51, 84 } },
                  { BUILD_LEFTTURRET, ICN::TWNELTUR, 0, "left_turret", 6, { 341, 73, 33, 81 } },
                  { BUILD_RIGHTTURRET, ICN::TWNERTUR, 0, "right_turret", 6, { 559, 73, 33, 81 } },
                  { BUILD_MOAT, ICN::TWNEMOAT, 0, "moat", 6, { 328, 137, 274, 25 } },
                  { BUILD_TAVERN, ICN::TWNETVRN, 0, "tavern", 6, { 270, 132, 83, 48 } },
                  { DWELLING_MONSTER6, ICN::TWNEDW_5, 0, "dwelling6", 6, { 0, 20, 196, 182 } },
                  { DWELLING_UPGRADE6, ICN::TWNEUP_5, 0, "upgrade6", 6, { 0, 20, 196, 182 } },
                  { BUILD_MAGEGUILD1, ICN::TWNEMAGE, 0, "mage_guild1", 6, { 185, 129, 66, 63 } },
                  { BUILD_MAGEGUILD2, ICN::TWNEMAGE, 6, "mage_guild2", 6, { 185, 110, 66, 82 } },
                  { BUILD_MAGEGUILD3, ICN::TWNEMAGE, 12, "mage_guild3", 6, { 185, 90, 66, 102 } },
                  { BUILD_MAGEGUILD4, ICN::TWNEMAGE, 18, "mage_guild4", 6, { 185, 71, 66, 121 } },
                  { BUILD_MAGEGUILD5, ICN::TWNEMAGE, 24, "mage_guild5", 6, { 185, 52, 66, 140 } },
                  { BUILD_WEL2, ICN::TWNEWEL2, 0, "wel2", 1, { 492, 147, 125, 61 } },
                  { BUILD_MARKETPLACE, ICN::TWNEMARK, 0, "marketplace", 1, { 351, 165, 88, 31 } },
                  { DWELLING_MONSTER5, ICN::TWNEDW_4, 0, "dwelling5", 6, { 566, 83, 74, 132 } },
                  { BUILD_THIEVESGUILD, ICN::TWNETHIE, 0, "thieves_guild", 1, { 231, 180, 66, 33 } },
                  { DWELLING_MONSTER1, ICN::TWNEDW_0, 0, "dwelling1", 1, { 376, 180, 85, 55 } },
                  { DWELLING_MONSTER4, ICN::TWNEDW_3, 0, "dwelling4", 6, { 334, 137, 51, 97 } },
                  { DWELLING_UPGRADE4, ICN::TWNEUP_3, 0, "upgrade4", 6, { 334, 134, 51, 100 } },
                  { BUILD_SPEC, ICN::TWNESPEC, 0, "special", 6, { 486, 196, 92, 49 } },
                  { DWELLING_MONSTER2, ICN::TWNEDW_1, 0, "dwelling2", 6, { 171, 196, 108, 58 } },
                  { DWELLING_UPGRADE2, ICN::TWNEUP_1, 0, "upgrade2", 6, { 171, 194, 108, 60 } },
                  { BUILD_NOTHING, ICN::TWNEBAY, 0, "bay", 6, { 0, 213, 173, 43 } },
                  { BUILD_SHIPYARD, ICN::TWNEDOCK, 0, "shipyard", 1, { 11, 201, 87, 49 } },
                  { BUILD_NOTHING, ICN::TWNEBOAT, 0, "boat", 6, { 89, 199, 63, 48 } },
                  { BUILD_WELL, ICN::TWNEWELL, 0, "well", 1, { 448, 210, 32, 41 } },
                  { BUILD_STATUE, ICN::TWNESTAT, 0, "statue", 1, { 280, 203, 32, 52 } },
              } },
            { Race::DUSK,
              "duskmarch",
              ICN::TOWNBKG_DUSK,
              ICN::TWNDBAY,
              ICN::TWNDBOAT,
              ICN::CSTLDUSK,
              ICN::CASTLE_DUSK,
              ICN::CAPTAIN_DUSK,
              ICN::CMBTCAP_DUSK,
              ICN::HEROES_DUSK,
              Heroes::HARROW,
              ICN::CMBTHRO_DUSK,
              firstCustomRaceIconIndex + 4,
              ICN::SCENE_DUSK,
              64,
              {
                  { 0, "icon_mage_guild3" }, { 1, "icon_thieves_guild" }, { 2, "icon_tavern" },      { 3, "icon_shipyard" },     { 4, "icon_well" },
                  { 6, "icon_castle" },      { 7, "icon_statue" },        { 8, "icon_left_turret" }, { 9, "icon_right_turret" }, { 10, "icon_marketplace" },
                  { 11, "icon_wel2" },       { 12, "icon_moat" },         { 13, "icon_special" },    { 15, "icon_captain" },     { 19, "icon_dwelling1" },
                  { 20, "icon_dwelling2" },  { 21, "icon_dwelling3" },    { 22, "icon_dwelling4" },  { 23, "icon_dwelling5" },   { 24, "icon_dwelling6" },
                  { 25, "icon_upgrade2" },   { 27, "icon_upgrade4" },     { 28, "icon_upgrade5" },   { 29, "icon_upgrade6" },
              },
              {
                  // building | ICN ID | first index | asset name | number of images | area
                  { BUILD_TENT, ICN::UNKNOWN, 0, nullptr, 0, { 300, 92, 64, 38 } },
                  { DWELLING_MONSTER6, ICN::TWNDDW_5, 0, "dwelling6", 6, { 5, 41, 173, 140 } },
                  { DWELLING_UPGRADE6, ICN::TWNDUP_5, 0, "upgrade6", 6, { 5, 41, 173, 140 } },
                  { BUILD_CASTLE, ICN::TWNDCSTL, 0, "castle", 6, { 198, 13, 236, 131 } },
                  { BUILD_LEFTTURRET, ICN::TWNDLTUR, 0, "left_turret", 6, { 188, 63, 34, 87 } },
                  { BUILD_RIGHTTURRET, ICN::TWNDRTUR, 0, "right_turret", 6, { 410, 63, 34, 87 } },
                  { BUILD_MOAT, ICN::TWNDMOAT, 0, "moat", 6, { 187, 121, 257, 37 } },
                  { BUILD_CAPTAIN, ICN::TWNDCAPT, 0, "captain", 6, { 451, 79, 46, 74 } },
                  { DWELLING_MONSTER4, ICN::TWNDDW_3, 0, "dwelling4", 6, { 549, 86, 91, 81 } },
                  { DWELLING_UPGRADE4, ICN::TWNDUP_3, 0, "upgrade4", 6, { 549, 86, 91, 81 } },
                  { BUILD_MAGEGUILD1, ICN::TWNDMAGE, 0, "mage_guild1", 6, { 493, 147, 71, 50 } },
                  { BUILD_MAGEGUILD2, ICN::TWNDMAGE, 6, "mage_guild2", 6, { 493, 131, 71, 66 } },
                  { BUILD_MAGEGUILD3, ICN::TWNDMAGE, 12, "mage_guild3", 6, { 493, 114, 71, 83 } },
                  { BUILD_MAGEGUILD4, ICN::TWNDMAGE, 18, "mage_guild4", 6, { 493, 98, 71, 99 } },
                  { BUILD_MAGEGUILD5, ICN::TWNDMAGE, 24, "mage_guild5", 6, { 493, 82, 71, 115 } },
                  { BUILD_MARKETPLACE, ICN::TWNDMARK, 0, "marketplace", 1, { 293, 155, 88, 31 } },
                  { BUILD_TAVERN, ICN::TWNDTVRN, 0, "tavern", 6, { 362, 163, 76, 49 } },
                  { DWELLING_MONSTER1, ICN::TWNDDW_0, 0, "dwelling1", 6, { 226, 111, 52, 80 } },
                  { BUILD_THIEVESGUILD, ICN::TWNDTHIE, 0, "thieves_guild", 1, { 412, 131, 85, 70 } },
                  { DWELLING_MONSTER5, ICN::TWNDDW_4, 0, "dwelling5", 6, { 114, 142, 136, 77 } },
                  { DWELLING_UPGRADE5, ICN::TWNDUP_4, 0, "upgrade5", 6, { 114, 142, 136, 77 } },
                  { BUILD_WEL2, ICN::TWNDWEL2, 0, "wel2", 6, { 30, 174, 73, 39 } },
                  { BUILD_SPEC, ICN::TWNDSPEC, 0, "special", 1, { 236, 183, 92, 55 } },
                  { DWELLING_MONSTER3, ICN::TWNDDW_2, 0, "dwelling3", 1, { 389, 200, 102, 54 } },
                  { DWELLING_MONSTER2, ICN::TWNDDW_1, 0, "dwelling2", 6, { 10, 206, 119, 48 } },
                  { DWELLING_UPGRADE2, ICN::TWNDUP_1, 0, "upgrade2", 6, { 10, 206, 119, 48 } },
                  { BUILD_NOTHING, ICN::TWNDBAY, 0, "bay", 6, { 480, 205, 160, 51 } },
                  { BUILD_SHIPYARD, ICN::TWNDDOCK, 0, "shipyard", 1, { 541, 195, 85, 55 } },
                  { BUILD_NOTHING, ICN::TWNDBOAT, 0, "boat", 6, { 503, 199, 71, 48 } },
                  { BUILD_WELL, ICN::TWNDWELL, 0, "well", 1, { 339, 212, 42, 39 } },
                  { BUILD_STATUE, ICN::TWNDSTAT, 0, "statue", 1, { 174, 195, 49, 57 } },
              } },
        };

        return towns;
    }

    const CustomTown * getCustomTown( const int race )
    {
        const std::vector<CustomTown> & towns = getCustomTowns();
        const auto iter = std::find_if( towns.begin(), towns.end(), [race]( const CustomTown & town ) { return town.race == race; } );

        return iter != towns.end() ? &*iter : nullptr;
    }

    const CustomTownImages * getCustomTownBuilding( const CustomTown & town, const uint32_t building )
    {
        const auto iter = std::find_if( town.images.begin(), town.images.end(), [building]( const CustomTownImages & images ) { return images.building == building; } );

        return iter != town.images.end() ? &*iter : nullptr;
    }

    bool isMovingCustomTownPart( const int icnId )
    {
        static const std::set<int> parts = []() {
            std::set<int> result;
            for ( const CustomTown & town : getCustomTowns() ) {
                for ( const CustomTownImages & part : town.images ) {
                    if ( part.count > 1 ) {
                        result.emplace( part.icnId );
                    }
                }
            }
            return result;
        }();

        return parts.count( icnId ) > 0;
    }

    bool readCustomTownImages( const int icnId, std::vector<Sprite> & images )
    {
        if ( icnId == ICN::CUSTOM_TOWNS || icnId == ICN::CUSTOM_TOWN_SHADOWS ) {
            readMapImages( icnId == ICN::CUSTOM_TOWN_SHADOWS, images );
            return true;
        }

        for ( const CustomTown & town : getCustomTowns() ) {
            for ( const NumberedImages & item : getNumberedImages( town ) ) {
                if ( icnId != item.icnId ) {
                    continue;
                }

                images.resize( item.count );
                for ( uint32_t i = 0; i < item.count; ++i ) {
                    h2d::readCreatureImage( getNumberedImageName( town, item.assetName, i ), images[i] );
                }
                return true;
            }

            if ( icnId == town.buildingListIcnId ) {
                for ( const auto & [index, name] : town.buildingListImages ) {
                    if ( images.size() <= index ) {
                        images.resize( index + 1 );
                    }

                    h2d::readCreatureImage( getImageName( town, name ) + ".image", images[index] );
                }
                return true;
            }

            bool isFound = false;

            for ( const CustomTownImages & part : town.images ) {
                if ( part.count == 0 || part.icnId != icnId ) {
                    continue;
                }

                images.resize( std::max<size_t>( images.size(), part.firstIndex + part.count ) );

                for ( uint32_t i = 0; i < part.count; ++i ) {
                    h2d::readCreatureImage( getNumberedImageName( town, part.assetName, i ), images[part.firstIndex + i] );
                }

                isFound = true;
            }

            if ( isFound ) {
                return true;
            }
        }

        return false;
    }

    const Sprite * getCustomHeroPortrait( const int heroId, const bool isSmall )
    {
        for ( const CustomTown & town : getCustomTowns() ) {
            if ( heroId >= town.firstHeroId && heroId < town.firstHeroId + static_cast<int>( heroesPerRace ) ) {
                const uint32_t index = static_cast<uint32_t>( heroId - town.firstHeroId );
                return &Assets::getImage( town.heroPortraitIcnId, isSmall ? index + heroesPerRace : index );
            }
        }

        return nullptr;
    }

    void readCustomRacePicture( const CustomTown & town, Sprite & output )
    {
        h2d::readCreatureImage( getNumberedImageName( town, racePictureName, 0 ), output );
    }

    std::vector<std::string> getCustomTownFileNames()
    {
        std::vector<std::string> names;

        for ( const CustomTown & town : getCustomTowns() ) {
            for ( const NumberedImages & item : getNumberedImages( town ) ) {
                for ( uint32_t i = 0; i < item.count; ++i ) {
                    names.emplace_back( getNumberedImageName( town, item.assetName, i ) );
                }
            }

            names.emplace_back( getNumberedImageName( town, racePictureName, 0 ) );

            for ( const auto & item : town.buildingListImages ) {
                names.emplace_back( getImageName( town, item.second ) + ".image" );
            }

            for ( const bool isCastle : { true, false } ) {
                for ( const bool isShadow : { true, false } ) {
                    for ( uint32_t i = 0; i < mapImagesPerTown; ++i ) {
                        names.emplace_back( getNumberedImageName( town, getMapImageName( isCastle, isShadow ), i ) );
                    }
                }
            }

            for ( const CustomTownImages & part : town.images ) {
                for ( uint32_t i = 0; i < part.count; ++i ) {
                    names.emplace_back( getNumberedImageName( town, part.assetName, i ) );
                }
            }
        }

        return names;
    }
}
