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

#include <iosfwd>
#include <vector>

#include "simulator_game_series.h"
#include "simulator_options.h"
#include "simulator_runner.h"

namespace Simulator
{
    // Writes a report about whole games in the Markdown format.
    void writeGameReport( std::ostream & os, const Options & options, const std::vector<GameRecord> & records, const TaskRunner & runner );

    // Writes only the most important part of the report.
    void writeGameSummary( std::ostream & os, const Options & options, const std::vector<GameRecord> & records );

    // Writes every player of every game as a line of a table.
    void writeGameCsv( std::ostream & os, const Options & options, const std::vector<GameRecord> & records );
}
