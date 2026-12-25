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
#include <cstdint>
#include <string>
#include <vector>

#include "simulator_battle.h"
#include "simulator_game.h"

namespace Simulator
{
    // Every task needs its own seed that depends only on the meaning of the task. Then the results of a task do not change when other tasks are added or removed,
    // or when the tasks are distributed differently between processes.
    uint64_t getTaskSeed( const uint32_t globalSeed, const std::string & taskName );

    // Runs tasks on all cores of the processor. The game engine can only handle one battle or game at a time, so the program starts more copies of itself.
    class TaskRunner final
    {
    public:
        TaskRunner( std::string executablePath, std::vector<StatChange> statChanges, const int jobs );

        // Runs all tasks and returns their results in the same order. Throws an exception if the result of any task is missing.
        std::vector<TaskResult> run( const std::string & description, const std::vector<Task> & tasks );
        std::vector<GameResult> run( const std::string & description, const std::vector<GameTask> & tasks );

        int64_t getBattleCount() const
        {
            return _battleCount;
        }

        int64_t getStalemateCount() const
        {
            return _stalemateCount;
        }

        double getSeconds() const
        {
            return _seconds;
        }

        int getJobs() const
        {
            return _jobs;
        }

    private:
        // The tasks and the results are lines of text.
        std::vector<std::string> _run( const std::string & description, const std::string & kind, const std::vector<std::string> & tasks );

        const std::string _executablePath;
        const std::vector<StatChange> _statChanges;
        const int _jobs;

        int64_t _battleCount{ 0 };
        int64_t _stalemateCount{ 0 };
        double _seconds{ 0 };
    };

    // The entry point of the copies of the program. Runs a part of the tasks from the given file and prints the results.
    int runWorker( const std::string & taskFilePath, const size_t part, const size_t partCount );
}
