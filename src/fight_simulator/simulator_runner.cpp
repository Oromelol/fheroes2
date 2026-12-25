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

#include "simulator_runner.h"

#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cstddef>
#include <cstdio>
#include <cstdlib>
#include <exception>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <mutex>
#include <random>
#include <sstream>
#include <stdexcept>
#include <system_error>
#include <thread>
#include <utility>

#if defined( _WIN32 )
#include <io.h>
#else
#include <unistd.h>
#endif

namespace
{
    // The tasks take different time, so the work is divided into more parts than there are processes to keep all of them busy until the end.
    constexpr size_t partsPerJob{ 8 };

    // The kinds of tasks.
    const std::string battles{ "battles" };
    const std::string games{ "games" };

    // The last line printed by a process. It proves that the process has done all of its work.
    const std::string endOfResults{ "end" };

    // The progress is shown by writing over the same line again and again, which only makes sense in a terminal.
    bool isProgressVisible()
    {
#if defined( _WIN32 )
        static const bool result = ( _isatty( _fileno( stderr ) ) != 0 );
#else
        static const bool result = ( isatty( fileno( stderr ) ) != 0 );
#endif
        return result;
    }

    class TemporaryFile final
    {
    public:
        TemporaryFile()
        {
            std::random_device device;
            std::ostringstream name;
            name << "fight_simulator_" << std::hex << device() << device() << ".txt";

            _path = std::filesystem::temp_directory_path() / name.str();
        }

        TemporaryFile( const TemporaryFile & ) = delete;

        ~TemporaryFile()
        {
            std::error_code error;
            std::filesystem::remove( _path, error );
        }

        TemporaryFile & operator=( const TemporaryFile & ) = delete;

        const std::filesystem::path & getPath() const
        {
            return _path;
        }

    private:
        std::filesystem::path _path;
    };

    // Runs a command and returns everything that it printed, or throws an exception if the command failed.
    std::string getCommandOutput( const std::string & command )
    {
#if defined( _WIN32 )
        // The command interpreter removes the first and the last quotation marks.
        FILE * pipe = _popen( ( '"' + command + '"' ).c_str(), "r" );
#else
        FILE * pipe = popen( command.c_str(), "r" );
#endif
        if ( pipe == nullptr ) {
            throw std::runtime_error( "Cannot start a process: " + command );
        }

        std::string output;
        std::array<char, 4096> buffer{};

        size_t size = 0;
        while ( ( size = fread( buffer.data(), 1, buffer.size(), pipe ) ) > 0 ) {
            output.append( buffer.data(), size );
        }

#if defined( _WIN32 )
        const int status = _pclose( pipe );
#else
        const int status = pclose( pipe );
#endif
        if ( status != 0 ) {
            throw std::runtime_error( "A process failed: " + command );
        }

        return output;
    }

    template <typename Item, typename Writer>
    std::vector<std::string> getLines( const std::vector<Item> & items, const Writer & writer )
    {
        std::vector<std::string> result;
        result.reserve( items.size() );

        for ( const Item & item : items ) {
            std::ostringstream stream;
            writer( stream, item );
            result.push_back( stream.str() );
        }

        return result;
    }

    // Reads an item from a line of text, or throws an exception if there is something wrong with it.
    template <typename Item, typename Reader>
    Item parseLine( const std::string & line, const Reader & reader )
    {
        std::istringstream stream( line );

        Item item;
        if ( !reader( stream, item ) ) {
            throw std::runtime_error( "Unexpected data between processes: " + line );
        }

        return item;
    }
}

namespace Simulator
{
    TaskRunner::TaskRunner( std::string executablePath, std::vector<StatChange> statChanges, const int jobs )
        : _executablePath( std::move( executablePath ) )
        , _statChanges( std::move( statChanges ) )
        , _jobs( std::max( jobs, 1 ) )
    {
        // Do nothing.
    }

    uint64_t getTaskSeed( const uint32_t globalSeed, const std::string & taskName )
    {
        uint64_t hash = 0xCBF29CE484222325ULL;

        const auto add = [&hash]( const uint8_t value ) {
            hash ^= value;
            hash *= 0x100000001B3ULL;
        };

        for ( int shift = 0; shift < 32; shift += 8 ) {
            add( static_cast<uint8_t>( globalSeed >> shift ) );
        }
        for ( const char c : taskName ) {
            add( static_cast<uint8_t>( c ) );
        }

        return hash;
    }

    std::vector<TaskResult> TaskRunner::run( const std::string & description, const std::vector<Task> & tasks )
    {
        std::vector<TaskResult> results;
        results.reserve( tasks.size() );

        for ( const std::string & line : _run( description, battles, getLines( tasks, writeTask ) ) ) {
            const TaskResult result = parseLine<TaskResult>( line, readTaskResult );
            if ( result.battles != tasks[results.size()].battles ) {
                throw std::runtime_error( "The results of some battles are missing." );
            }

            _battleCount += result.battles;
            _stalemateCount += result.stalemates;

            results.push_back( result );
        }

        return results;
    }

    std::vector<GameResult> TaskRunner::run( const std::string & description, const std::vector<GameTask> & tasks )
    {
        std::vector<GameResult> results;
        results.reserve( tasks.size() );

        for ( const std::string & line : _run( description, games, getLines( tasks, writeGameTask ) ) ) {
            results.push_back( parseLine<GameResult>( line, readGameResult ) );
            if ( results.back().players.size() != tasks[results.size() - 1].factions.size() ) {
                throw std::runtime_error( "The results of some players are missing." );
            }
        }

        return results;
    }

    std::vector<std::string> TaskRunner::_run( const std::string & description, const std::string & kind, const std::vector<std::string> & tasks )
    {
        if ( tasks.empty() ) {
            return {};
        }

        const auto startTime = std::chrono::steady_clock::now();

        const TemporaryFile taskFile;

        {
            std::ofstream file( taskFile.getPath() );

            file << kind << '\n';

            file << _statChanges.size() << '\n';
            for ( const StatChange & change : _statChanges ) {
                writeStatChange( file, change );
                file << '\n';
            }

            file << tasks.size() << '\n';
            for ( const std::string & task : tasks ) {
                file << task << '\n';
            }

            file.close();
            if ( !file ) {
                throw std::runtime_error( "Cannot write the file " + taskFile.getPath().string() );
            }
        }

        // A whole game takes much longer than anything else that a process does, so every game is a part of its own.
        const size_t partCount = kind == games ? tasks.size() : std::min( tasks.size(), static_cast<size_t>( _jobs ) * partsPerJob );

        std::vector<std::string> results( tasks.size() );
        std::vector<bool> isFinished( tasks.size(), false );

        std::atomic<size_t> nextPart{ 0 };
        std::mutex mutex;
        size_t finishedParts = 0;
        std::string errorMessage;

        const auto runParts = [&]() {
            while ( true ) {
                const size_t part = nextPart++;
                if ( part >= partCount ) {
                    return;
                }

                try {
                    std::ostringstream command;
                    command << '"' << _executablePath << "\" --worker \"" << taskFile.getPath().string() << "\" " << part << ' ' << partCount;

                    std::istringstream output( getCommandOutput( command.str() ) );

                    const std::scoped_lock<std::mutex> lock( mutex );

                    std::string line;
                    bool isComplete = false;

                    while ( std::getline( output, line ) ) {
                        if ( line == endOfResults ) {
                            isComplete = true;
                            break;
                        }

                        const size_t space = line.find( ' ' );
                        if ( space == std::string::npos ) {
                            throw std::runtime_error( "Unexpected output of a process: " + line );
                        }

                        const size_t taskId = std::stoul( line.substr( 0, space ) );
                        results.at( taskId ) = line.substr( space + 1 );
                        isFinished.at( taskId ) = true;
                    }

                    if ( !isComplete ) {
                        throw std::runtime_error( "A process stopped before it finished its work: " + command.str() );
                    }

                    ++finishedParts;
                    if ( isProgressVisible() ) {
                        std::cerr << '\r' << description << ": " << finishedParts * 100 / partCount << '%' << std::flush;
                    }
                }
                catch ( const std::exception & ex ) {
                    const std::scoped_lock<std::mutex> lock( mutex );

                    errorMessage = ex.what();
                    // There is no point in doing the rest.
                    nextPart = partCount;
                }
            }
        };

        std::vector<std::thread> threads;
        for ( size_t i = 0; i < std::min( partCount, static_cast<size_t>( _jobs ) ); ++i ) {
            threads.emplace_back( runParts );
        }
        for ( std::thread & thread : threads ) {
            thread.join();
        }

        if ( isProgressVisible() ) {
            std::cerr << std::endl;
        }

        if ( !errorMessage.empty() ) {
            throw std::runtime_error( errorMessage );
        }

        if ( std::find( isFinished.begin(), isFinished.end(), false ) != isFinished.end() ) {
            throw std::runtime_error( "The results of some tasks are missing." );
        }

        _seconds += std::chrono::duration<double>( std::chrono::steady_clock::now() - startTime ).count();

        return results;
    }

    int runWorker( const std::string & taskFilePath, const size_t part, const size_t partCount )
    {
        std::ifstream file( taskFilePath );

        std::string kind;
        file >> kind;

        const bool isWholeGame = ( kind == games );
        if ( isWholeGame ) {
            initEngineForGames();
        }
        else {
            initEngineForBattles();
        }

        size_t changeCount = 0;
        file >> changeCount;
        for ( size_t i = 0; i < changeCount && file; ++i ) {
            StatChange change;
            if ( !readStatChange( file, change ) || !applyStatChange( change ) ) {
                std::cerr << "Cannot change the stats of a creature." << std::endl;
                return EXIT_FAILURE;
            }
        }

        size_t taskCount = 0;
        file >> taskCount;
        if ( !file || partCount == 0 ) {
            std::cerr << "Cannot read the list of tasks." << std::endl;
            return EXIT_FAILURE;
        }

        std::string line;
        std::getline( file, line );

        for ( size_t i = 0; i < taskCount; ++i ) {
            if ( !std::getline( file, line ) ) {
                std::cerr << "Cannot read the list of tasks." << std::endl;
                return EXIT_FAILURE;
            }

            if ( i % partCount != part ) {
                continue;
            }

            std::cout << i << ' ';
            if ( isWholeGame ) {
                writeGameResult( std::cout, playGame( parseLine<GameTask>( line, readGameTask ) ) );
            }
            else {
                writeTaskResult( std::cout, runTask( parseLine<Task>( line, readTask ) ) );
            }
            std::cout << '\n';
        }

        std::cout << endOfResults << std::endl;

        return EXIT_SUCCESS;
    }
}
