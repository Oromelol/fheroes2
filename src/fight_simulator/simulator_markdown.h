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
#include <string>
#include <vector>

#include "simulator_battle.h"

namespace Simulator
{
    // Functions for the parts of reports in the Markdown format.

    void writeTableRow( std::ostream & os, const std::vector<std::string> & cells );
    void writeTableHeader( std::ostream & os, const std::vector<std::string> & cells );

    // Writes nothing if there are no changes.
    void writeChangedStats( std::ostream & os, const std::vector<StatChange> & changes );
}
