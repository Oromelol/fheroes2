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

#pragma once

#include <cstddef>
#include <cstdint>
#include <string>
#include <utility>
#include <vector>

#include "math_base.h"

namespace fheroes2
{
    class Sprite;

    // Images of a building, or of another part of a town such as a bay. The first image is the building itself,
    // the others are its moving parts which are drawn over it one after another.
    struct CustomTownImages final
    {
        // The type of the building or BUILD_NOTHING for the other parts of the town.
        uint32_t building{ 0 };

        int icnId{ 0 };

        // The index of the first image within the ICN: all levels of a Mage Guild have the same ICN ID.
        uint32_t firstIndex{ 0 };

        // Names of all images within the H2D file start with the name of the town and this name.
        const char * assetName{ nullptr };

        uint32_t count{ 0 };

        // The area of the town view where the building can be clicked.
        Rect area;
    };

    // Images of a castle on the battlefield have the same indices as in the original game, except for these ones.
    enum CustomCastleImage : uint32_t
    {
        MOAT = 0,
        GROUND = 1,
        TOP_WALL = 2,
        GATE = 4,
        CLOSED_GATE = 25
    };

    // Images of a captain which are not used in battle. The first two are for the list of buildings: a captain who is not hired yet and a hired one.
    enum CustomCaptainImage : uint32_t
    {
        PORTRAIT = 2,
        SMALL_PORTRAIT = 3
    };

    // The number of images of the original NGEXTRA together with the ones which are made for the Editor.
    constexpr uint32_t firstCustomRaceIconIndex{ 88 };

    // A town which does not exist in the original game. All its images are stored in the 'creatures.h2d' file.
    struct CustomTown final
    {
        int race{ 0 };

        const char * assetName{ nullptr };

        int backgroundIcnId{ 0 };
        int bayIcnId{ 0 };
        int boatIcnId{ 0 };

        // Images for the list of buildings: their indices are the same as in the lists of the original towns.
        int buildingListIcnId{ 0 };

        // Images of the castle on the battlefield.
        int battleIcnId{ 0 };

        // Portraits of the captain, see CustomCaptainImage.
        int captainIcnId{ 0 };

        // Images of the captain on the battlefield have the same indices as in the original game.
        int battleCaptainIcnId{ 0 };

        // Large and then small portraits of heroes of this race, their IDs follow each other.
        int heroPortraitIcnId{ 0 };
        int firstHeroId{ 0 };

        // Images of a hero on the battlefield: 1 is standing, 2-5 sorrow, 6-9 joy, 10-14 casting spells, 15-18 waiting.
        int battleHeroIcnId{ 0 };

        // The index of the picture of this race within NGEXTRA for an active player. It is followed by the picture for an inactive one.
        uint32_t raceIconIndex{ 0 };

        // The place behind creatures of this race in windows.
        int sceneIcnId{ 0 };

        // The index of the first image of the castle within CUSTOM_TOWNS and CUSTOM_TOWN_SHADOWS.
        // It is followed by the images of the town, both have 16 images.
        uint8_t mapImageIndex{ 0 };

        std::vector<std::pair<size_t, const char *>> buildingListImages;

        // Buildings are drawn in the same order.
        std::vector<CustomTownImages> images;
    };

    const std::vector<CustomTown> & getCustomTowns();

    // Returns nullptr if the race uses a town of the original game.
    const CustomTown * getCustomTown( const int race );

    // Returns nullptr if there is no such building.
    const CustomTownImages * getCustomTownBuilding( const CustomTown & town, const uint32_t building );

    // Returns nullptr if this is a hero of the original game.
    const Sprite * getCustomHeroPortrait( const int heroId, const bool isSmall );

    // Load the picture of the race for the list of players. It has no frame.
    void readCustomRacePicture( const CustomTown & town, Sprite & output );

    // Returns true if this is a building, a bay or a boat of a custom town and it has moving parts.
    bool isMovingCustomTownPart( const int icnId );

    // Reads images of the given ICN. Returns false if it does not belong to a custom town.
    bool readCustomTownImages( const int icnId, std::vector<Sprite> & images );

    // Returns the names of all files which must be present in the H2D file.
    std::vector<std::string> getCustomTownFileNames();
}
