###########################################################################
#   fheroes2: https://github.com/ihhub/fheroes2                           #
#   Copyright (C) 2026                                                    #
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


"""Sounds of Thornshell: a thorny beetle. They are synthesized by this script.

Its images are made by models/thorn_beetle.py.
"""

import numpy as np

from creature_assets import SOUND_SAMPLE_RATE, encode_sound


def make_sounds():
    generator = np.random.default_rng(2026)

    def time(seconds):
        return np.arange(int(SOUND_SAMPLE_RATE * seconds)) / SOUND_SAMPLE_RATE

    def noise(count, smoothing):
        values = generator.uniform(-1, 1, count + smoothing - 1)
        values = np.convolve(values, np.ones(smoothing) / smoothing, "valid")
        return values / np.abs(values).max()

    def add(target, start, sound, volume=1.0):
        first = int(start * SOUND_SAMPLE_RATE)
        count = min(len(sound), len(target) - first)
        target[first : first + count] += sound[:count] * volume

    def tone(seconds, start_frequency, end_frequency, decay):
        t = time(seconds)
        frequency = np.linspace(start_frequency, end_frequency, len(t))
        phase = 2 * np.pi * np.cumsum(frequency) / SOUND_SAMPLE_RATE
        return (np.sin(phase) + 0.4 * np.sin(2.7 * phase)) * np.exp(-t * decay)

    def burst(seconds, smoothing, decay):
        t = time(seconds)
        return noise(len(t), smoothing) * np.exp(-t * decay)

    # A swing followed by a blow.
    attack = np.zeros(len(time(0.55)))
    swing = (
        noise(len(time(0.18)), 6) * np.sin(np.linspace(0, np.pi, len(time(0.18)))) ** 2
    )
    add(attack, 0.0, swing, 0.45)
    add(attack, 0.17, tone(0.3, 190, 70, 14))
    add(attack, 0.17, burst(0.2, 3, 28), 0.8)

    # Quick steps of six legs.
    move = np.zeros(len(time(0.42)))
    for step in range(6):
        add(move, 0.01 + step * 0.065, burst(0.05, 4, 90), 0.8)
        add(move, 0.01 + step * 0.065, tone(0.05, 420 - 40 * (step % 2), 260, 80), 0.6)

    # A short chitter.
    wince = np.zeros(len(time(0.4)))
    for pulse in range(7):
        add(wince, pulse * 0.045, tone(0.05, 1150 - pulse * 60, 800 - pulse * 40, 55))
    add(wince, 0.0, burst(0.1, 3, 40), 0.5)

    # The chitter goes down and the shell hits the ground.
    kill = np.zeros(len(time(1.1)))
    for pulse in range(12):
        add(
            kill, pulse * 0.05, tone(0.07, 1000 - pulse * 60, 600 - pulse * 35, 40), 0.7
        )
    add(kill, 0.62, tone(0.4, 130, 55, 10))
    add(kill, 0.62, burst(0.3, 8, 16), 0.9)
    add(kill, 0.78, burst(0.15, 5, 30), 0.4)

    sounds = {
        "THRNATTK.82M": attack,
        "THRNMOVE.82M": move,
        "THRNWNCE.82M": wince,
        "THRNKILL.82M": kill,
    }

    result = {}
    for name, samples in sounds.items():
        fade = np.minimum(1, np.arange(len(samples))[::-1] / 400)
        result[name] = encode_sound(samples / np.abs(samples).max() * 0.85 * fade)

    return result


def build():
    return make_sounds()
