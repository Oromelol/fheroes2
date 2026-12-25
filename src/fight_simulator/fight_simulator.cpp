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

#include <cstdlib>
#include <exception>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

#include <SDL_filesystem.h>
#include <SDL_stdinc.h>

#include "simulator_battle.h"
#include "simulator_experiments.h"
#include "simulator_game_report.h"
#include "simulator_game_series.h"
#include "simulator_options.h"
#include "simulator_report.h"
#include "simulator_runner.h"

namespace
{
    // The program may be started from any directory, so its first argument is not always a path.
    std::string getExecutablePath( const std::string & firstArgument )
    {
        if ( char * directory = SDL_GetBasePath(); directory != nullptr ) {
            const std::filesystem::path path = std::filesystem::path( directory ) / std::filesystem::path( firstArgument ).filename();
            SDL_free( directory );

            for ( const char * extension : { "", ".exe" } ) {
                const std::filesystem::path fullPath = path.string() + extension;
                if ( std::filesystem::is_regular_file( fullPath ) ) {
                    return fullPath.string();
                }
            }
        }

        return firstArgument;
    }

    template <typename Writer>
    void writeFile( const std::string & path, const Writer & writer )
    {
        std::ofstream file( path );
        writer( file );

        file.close();
        if ( !file ) {
            throw std::runtime_error( "Cannot write the file \"" + path + "\"." );
        }
    }

    int runSimulator( const std::string & executablePath, const std::vector<std::string> & arguments )
    {
        using namespace Simulator;

        const Options options = parseOptions( arguments );

        if ( options.isHelpRequested ) {
            printHelp();
            return EXIT_SUCCESS;
        }

        for ( const StatChange & change : options.statChanges ) {
            if ( !applyStatChange( change ) ) {
                throw std::invalid_argument( "The value " + std::to_string( change.value ) + " is not possible for one of the stats of "
                                             + getMonsterName( change.monsterId ) + '.' );
            }
        }

        if ( options.isListRequested ) {
            writeCreatureList( std::cout );
            return EXIT_SUCCESS;
        }

        TaskRunner runner( executablePath, options.statChanges, options.jobs );

        if ( options.areWholeGamesPlayed ) {
            const std::vector<GameRecord> records = playGames( options, runner );

            writeFile( options.reportPath, [&]( std::ostream & os ) { writeGameReport( os, options, records, runner ); } );
            if ( !options.csvPath.empty() ) {
                writeFile( options.csvPath, [&]( std::ostream & os ) { writeGameCsv( os, options, records ); } );
            }

            std::cout << '\n';
            writeGameSummary( std::cout, options, records );
            std::cout << '\n' << records.size() << " games in " << runner.getSeconds() << " seconds. The full report is in " << options.reportPath << std::endl;

            return EXIT_SUCCESS;
        }

        Results results;

        if ( options.armies.empty() ) {
            results.chosenArmies = chooseArmies( options, runner );
            results.factionTournaments = runFactionTournaments( options, results.chosenArmies, runner );
            if ( options.areUnitsTested ) {
                results.unitTournaments = runUnitTournaments( options, runner );
            }
        }
        else {
            results.armyTournaments.push_back( runArmyTournament( options, runner ) );
        }

        writeFile( options.reportPath, [&]( std::ostream & os ) { writeReport( os, options, results, runner ); } );
        if ( !options.csvPath.empty() ) {
            writeFile( options.csvPath, [&]( std::ostream & os ) { writeCsv( os, options, results ); } );
        }

        std::cout << '\n';
        writeSummary( std::cout, options, results );
        std::cout << '\n' << runner.getBattleCount() << " battles in " << runner.getSeconds() << " seconds. The full report is in " << options.reportPath << std::endl;

        return EXIT_SUCCESS;
    }
}

int main( int argc, char ** argv )
{
    try {
        const std::vector<std::string> arguments( argv + 1, argv + argc );

        if ( arguments.size() == 4 && arguments[0] == "--worker" ) {
            return Simulator::runWorker( arguments[1], std::stoul( arguments[2] ), std::stoul( arguments[3] ) );
        }

        return runSimulator( getExecutablePath( argv[0] ), arguments );
    }
    catch ( const std::exception & ex ) {
        std::cerr << ex.what() << std::endl;
        return EXIT_FAILURE;
    }
}
