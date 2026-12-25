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

#pragma once

#include <cstddef>
#include <vector>

#include "simulator_game.h"
#include "simulator_options.h"
#include "simulator_runner.h"

namespace Simulator
{
    struct GameRecord
    {
        // The index of the map in the options.
        size_t mapId{ 0 };
        // The same factions play on the same map as many times as there are players, so that everyone starts once at every position. These games have the same group ID.
        size_t groupId{ 0 };
        GameTask task;
        GameResult result;
    };

    std::vector<GameRecord> playGames( const Options & options, TaskRunner & runner );
}
