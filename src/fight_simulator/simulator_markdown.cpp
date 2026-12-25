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

#include "simulator_markdown.h"

#include <array>
#include <cstddef>
#include <ostream>

#include "simulator_armies.h"

namespace Simulator
{
    void writeTableRow( std::ostream & os, const std::vector<std::string> & cells )
    {
        for ( const std::string & cell : cells ) {
            os << "| " << cell << ' ';
        }
        os << "|\n";
    }

    void writeTableHeader( std::ostream & os, const std::vector<std::string> & cells )
    {
        writeTableRow( os, cells );
        for ( size_t i = 0; i < cells.size(); ++i ) {
            os << ( i == 0 ? "|---" : "|--:" );
        }
        os << "|\n";
    }

    void writeChangedStats( std::ostream & os, const std::vector<StatChange> & changes )
    {
        if ( changes.empty() ) {
            return;
        }

        static const std::array<const char *, 9> names{ "attack", "defense", "minimum damage", "maximum damage", "health", "speed", "shots", "growth", "gold" };

        os << "Changed stats: ";
        for ( const StatChange & change : changes ) {
            os << ( &change == &changes.front() ? "" : ", " ) << getMonsterName( change.monsterId ) << ' ' << names[static_cast<size_t>( change.stat )] << ' '
               << change.value;
        }
        os << ".\n\n";
    }
}
