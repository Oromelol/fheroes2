###########################################################################
#   fheroes2: https://github.com/ihhub/fheroes2                           #
#   Copyright (C) 2025 - 2026                                             #
#                                                                         #
#   This program is free software; you can redistribute it and/or modify  #
#   it under the terms of the GNU General Public License as published by  #
#   the Free Software Foundation; either version 2 of the License, or     #
#   (at your option) any later version.                                   #
#                                                                         #
#   This program is distributed in the hope that it will be useful,       #
#   but WITHOUT ANY WARRANTY; without even the implied warranty of        #
#   MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the         #
#   GNU General Public License for more details.                          #
#                                                                         #
#   You should have received a copy of the GNU General Public License     #
#   along with this program; if not, write to the                         #
#   Free Software Foundation, Inc.,                                       #
#   59 Temple Place - Suite 330, Boston, MA  02111-1307, USA.             #
###########################################################################

# The simulator consists of the whole game except for its entry point.
file(GLOB_RECURSE FIGHT_SIMULATOR_GAME_SOURCES CONFIGURE_DEPENDS ${CMAKE_CURRENT_SOURCE_DIR}/../fheroes2/*.cpp)
list(FILTER FIGHT_SIMULATOR_GAME_SOURCES EXCLUDE REGEX "/game/fheroes2\\.cpp$")

file(GLOB FIGHT_SIMULATOR_SOURCES CONFIGURE_DEPENDS *.cpp)

add_compile_options("$<$<COMPILE_LANG_AND_ID:C,AppleClang,Clang,GNU>:${GNU_CC_WARN_OPTS}>")
add_compile_options("$<$<COMPILE_LANG_AND_ID:CXX,AppleClang,Clang,GNU>:${GNU_CXX_WARN_OPTS}>")
add_compile_options("$<$<OR:$<COMPILE_LANG_AND_ID:C,MSVC>,$<COMPILE_LANG_AND_ID:CXX,MSVC>>:${MSVC_CC_WARN_OPTS}>")

add_executable(fight_simulator ${FIGHT_SIMULATOR_SOURCES} ${FIGHT_SIMULATOR_GAME_SOURCES})

target_compile_definitions(
	fight_simulator
	PRIVATE
	# MSVC: suppress deprecation warnings
	$<$<OR:$<COMPILE_LANG_AND_ID:C,MSVC>,$<COMPILE_LANG_AND_ID:CXX,MSVC>>:_CRT_SECURE_NO_WARNINGS>
	$<$<CONFIG:Debug>:WITH_DEBUG>
	)

get_target_property(FIGHT_SIMULATOR_INCLUDES fheroes2 INCLUDE_DIRECTORIES)
list(TRANSFORM FIGHT_SIMULATOR_INCLUDES PREPEND "${CMAKE_CURRENT_SOURCE_DIR}/../fheroes2/" REGEX "^[^/$]*$")
target_include_directories(fight_simulator PRIVATE ${FIGHT_SIMULATOR_INCLUDES})

target_link_libraries(fight_simulator engine)

# Battles run noticeably faster when the compiler can optimize the whole program at once.
include(CheckIPOSupported)
check_ipo_supported(RESULT FIGHT_SIMULATOR_IPO_SUPPORTED OUTPUT FIGHT_SIMULATOR_IPO_OUTPUT LANGUAGES CXX)
if(FIGHT_SIMULATOR_IPO_SUPPORTED)
	set_target_properties(
		fight_simulator
		PROPERTIES
		INTERPROCEDURAL_OPTIMIZATION_RELEASE ON
		INTERPROCEDURAL_OPTIMIZATION_RELWITHDEBINFO ON
		)
endif()
