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

#include "simulator_watchdog.h"

#include <atomic>
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <thread>

namespace
{
    // A battle normally takes about a millisecond, and a turn of a player in a whole game takes less than a second.
    constexpr int maxSecondsWithoutProgress{ 60 };

    std::atomic<uint64_t> progress{ 0 };
    std::atomic<bool> isWorkInProgress{ false };

    void watch()
    {
        uint64_t lastProgress = 0;
        int secondsWithoutProgress = 0;

        while ( true ) {
            std::this_thread::sleep_for( std::chrono::seconds( 1 ) );

            const uint64_t currentProgress = progress;
            if ( !isWorkInProgress || currentProgress != lastProgress ) {
                lastProgress = currentProgress;
                secondsWithoutProgress = 0;
                continue;
            }

            ++secondsWithoutProgress;
            if ( secondsWithoutProgress >= maxSecondsWithoutProgress ) {
                std::cerr << "A battle or a turn has not ended after " << maxSecondsWithoutProgress << " seconds." << std::endl;
                std::_Exit( EXIT_FAILURE );
            }
        }
    }
}

namespace Simulator
{
    void startWatchdog()
    {
        std::thread( watch ).detach();
    }

    void setWorking( const bool isWorking )
    {
        isWorkInProgress = isWorking;
    }

    void reportProgress()
    {
        ++progress;
    }
}
