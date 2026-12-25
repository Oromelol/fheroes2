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
#include <cassert>
#include <initializer_list>

#include "castle.h"
#include "h2d.h"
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
    constexpr uint32_t mapImagesPerTown{ 16 };

    const char * getMapImageName( const bool isCastle, const bool isShadow )
    {
        if ( isCastle ) {
            return isShadow ? "map_castle_shadow" : "map_castle";
        }

        return isShadow ? "map_town_shadow" : "map_town";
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
              ICN::CSTLINFR,
              192,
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
                  { DWELLING_UPGRADE2, ICN::TWNIUP_1, 0, "upgrade2", 6, { 60, 143, 68, 67 } },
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
              } } };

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

    bool readCustomTownImages( const int icnId, std::vector<Sprite> & images )
    {
        for ( const CustomTown & town : getCustomTowns() ) {
            if ( icnId == town.backgroundIcnId ) {
                images.resize( 1 );
                h2d::readCreatureImage( getNumberedImageName( town, "background", 0 ), images[0] );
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

    void addCustomTownMapImages( const bool isShadow, std::vector<Sprite> & images )
    {
        for ( const CustomTown & town : getCustomTowns() ) {
            const size_t firstIndex = town.mapImageIndex;
            if ( images.size() < firstIndex + mapImagesPerTown * 2 ) {
                images.resize( firstIndex + mapImagesPerTown * 2 );
            }

            for ( const bool isCastle : { true, false } ) {
                const char * name = getMapImageName( isCastle, isShadow );
                const size_t offset = firstIndex + ( isCastle ? 0 : mapImagesPerTown );

                for ( uint32_t i = 0; i < mapImagesPerTown; ++i ) {
                    h2d::readCreatureImage( getNumberedImageName( town, name, i ), images[offset + i] );
                }
            }
        }
    }

    std::vector<std::string> getCustomTownFileNames()
    {
        std::vector<std::string> names;

        for ( const CustomTown & town : getCustomTowns() ) {
            names.emplace_back( getNumberedImageName( town, "background", 0 ) );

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
