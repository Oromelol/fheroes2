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



"""Sounds of the new creatures. They are mixed from synthesized noises and the public domain recordings in the 'sounds' folder.

All sounds are made in the same way every time, so running the script again gives identical files. Creatures and their upgrades share sounds,
as in the original game. The length and the loudness follow the sounds of the original creatures.
"""

# pylint: disable=missing-function-docstring,too-many-arguments,too-many-positional-arguments

import os
import wave
import zlib

import numpy as np

from creature_assets import SOUND_SAMPLE_RATE as RATE, encode_sound

FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sounds")

# The middle of the original creatures: average loudness (root mean square) by the kind of the sound.
LOUDNESS = {"ATTK": 0.2, "KILL": 0.165, "MOVE": 0.12, "WNCE": 0.195, "SHOT": 0.14}

# Average frequency which a sound must have at least. Deep sounds are lost on small speakers, and the original ones are not that deep either.
BRIGHTNESS = {"ATTK": 480, "KILL": 480, "MOVE": 330, "WNCE": 600, "SHOT": 950}


class Mixer:
    """Synthesizer with its own random numbers, so that changing one sound does not change the others."""

    def __init__(self, name):
        self.random = np.random.default_rng(zlib.crc32(name.encode()))

    @staticmethod
    def time(seconds):
        return np.arange(int(RATE * seconds)) / RATE

    @staticmethod
    def band(sound, low, high):
        """Keep the frequencies from low to high, with soft edges."""
        size = len(sound)
        frequency = np.maximum(np.fft.rfftfreq(2 * size, 1 / RATE), 1)
        gain = 1 / np.sqrt((1 + (low / frequency) ** 6) * (1 + (frequency / high) ** 6))
        return np.fft.irfft(np.fft.rfft(sound, 2 * size) * gain)[:size]

    @staticmethod
    def unit(sound):
        return sound / max(np.abs(sound).max(), 1e-9)

    def noise(self, seconds, low, high):
        return self.unit(self.band(self.random.normal(size=len(self.time(seconds))), low, high))

    def sweep(self, seconds, start, end, decay=0.0, wobble=0.0, speed=0.0):
        """A sine which glides from one frequency to another."""
        t = self.time(seconds)
        frequency = start * (end / start) ** (t / seconds) * (1 + wobble * np.sin(2 * np.pi * speed * t))
        return np.sin(2 * np.pi * np.cumsum(frequency) / RATE) * np.exp(-decay * t)

    def recording(self, name, speed=1.0, low=40, high=9000):
        """A public domain recording. A speed below 1 makes it lower and longer."""
        with wave.open(os.path.join(FOLDER, name + ".wav"), "rb") as file:
            sound = np.frombuffer(file.readframes(file.getnframes()), "<i2") / 32768
        position = np.arange(0, len(sound) - 1, speed)
        return self.unit(self.band(np.interp(position, np.arange(len(sound)), sound), low, high))

    # Blows and steps.

    def thud(self, pitch=80, seconds=0.35, grit=0.5):
        """Something heavy hits the ground."""
        t = self.time(seconds)
        body = self.sweep(seconds, pitch * 1.9, pitch * 0.7, 4 / seconds)
        return self.unit(body + grit * self.noise(seconds, 60, 900) * np.exp(-t * 26))

    def step(self, pitch=150, bright=1800):
        """A light foot on the ground."""
        t = self.time(0.09)
        return self.unit(self.noise(0.09, 200, bright) * np.exp(-t * 60) + 0.6 * self.sweep(0.09, pitch * 1.5, pitch, 45))

    def hoof(self, pitch=230):
        t = self.time(0.12)
        knock = self.sweep(0.12, pitch * 1.3, pitch, 40) + 0.5 * self.sweep(0.12, pitch * 3.1, pitch * 2.6, 60)
        return self.unit(knock + 0.7 * self.noise(0.12, 300, 2600) * np.exp(-t * 55) + 0.6 * self.sweep(0.12, 110, 70, 28))

    def gallop(self, seconds, gap=0.11, rest=0.1, pitch=230):
        """Three quick beats and a pause."""
        parts, start = [], 0.0
        while start < seconds - 0.12:
            for beat in range(3):
                parts.append((start + beat * gap, self.hoof(pitch * self.random.uniform(0.9, 1.12)), (0.7, 0.8, 1.0)[beat]))
            start += 3 * gap + rest
        return self.mix(*parts)

    # Metal, stone and bells.

    def ring(self, pitch, seconds, partials=(1, 2.76, 5.4, 8.93), decay=6.0, bright=0.6):
        """Struck metal: partials which are not in tune with each other, high ones fade first."""
        t = self.time(seconds)
        sound = np.zeros(len(t))
        for i, ratio in enumerate(partials):
            if pitch * ratio < 9500:
                sound += bright**i * np.sin(2 * np.pi * pitch * ratio * t + i) * np.exp(-decay * (1 + 0.8 * i) * t)
        return self.unit(sound)

    def clank(self, pitch=520, seconds=0.35):
        t = self.time(seconds)
        plate = self.ring(pitch, seconds, (1, 1.47, 2.09, 2.56, 3.9, 5.1), 11, 0.8)
        return self.unit(plate + 0.6 * self.noise(seconds, 1500, 8000) * np.exp(-t * 70))

    def chain(self, seconds, count, pitch=1900):
        """Many small links hitting each other."""
        starts = np.sort(self.random.uniform(0, max(seconds - 0.12, 0.01), count))
        return self.mix(*((s, self.ring(pitch * self.random.uniform(0.7, 1.5), 0.12, decay=38, bright=0.8), self.random.uniform(0.3, 1)) for s in starts))

    def bell(self, pitch=620, seconds=0.9, decay=3.5):
        return self.ring(pitch, seconds, (0.5, 1, 1.19, 1.5, 2, 2.74, 3.76), decay, 0.72)

    def choir(self, seconds, *pitches):
        """A soft chord which swells and fades."""
        t = self.time(seconds)
        sound = sum(self.sweep(seconds, p * d, p * d, 0, 0.004, 5.5) for p in pitches for d in (0.996, 1, 1.005))
        return self.unit(sound * np.sin(np.pi * t / seconds) ** 1.2)

    def stones(self, seconds, count, pitch=700):
        """Stones knocking against each other."""
        starts = np.sort(self.random.uniform(0, max(seconds - 0.1, 0.01), count))
        parts = []
        for start in starts:
            p = pitch * self.random.uniform(0.55, 1.5)
            t = self.time(0.1)
            knock = self.sweep(0.1, p * 1.2, p, 55) + 0.8 * self.noise(0.1, p, 5000) * np.exp(-t * 80)
            parts.append((start, knock, self.random.uniform(0.4, 1)))
        return self.mix(*parts)

    def grind(self, seconds, low=90, high=900):
        """A stone slab is pushed over stone."""
        t = self.time(seconds)
        roughness = 0.35 + 0.65 * np.abs(self.unit(self.band(self.random.normal(size=len(t)), 8, 38)))
        return self.unit(self.noise(seconds, low, high) * roughness * np.sin(np.pi * t / seconds) ** 0.6)

    # Air, fire and water.

    def whoosh(self, seconds=0.3, low=300, high=2600):
        """A swing: noise which gets brighter and darker again."""
        t = self.time(seconds) / seconds
        swell = np.sin(np.pi * t) ** 2
        return self.unit(self.noise(seconds, low, high * 0.5) * swell + self.noise(seconds, high * 0.5, high) * swell**3)

    def flap(self, seconds=0.24, high=1100):
        t = self.time(seconds)
        return self.unit(self.noise(seconds, 70, high) * np.minimum(t / 0.05, 1) * np.exp(-t * 17) + 0.5 * self.sweep(seconds, 120, 60, 14))

    def wind(self, seconds, pitch=520, width=1.35):
        """A howling gust."""
        t = self.time(seconds) / seconds
        tone = sum(self.noise(seconds, pitch * s / width, pitch * s * width) * w for s, w in ((1, np.sin(np.pi * t) ** 2), (1.5, np.sin(np.pi * t) ** 5)))
        return self.unit(tone)

    def crackle(self, seconds, count):
        starts = self.random.uniform(0, max(seconds - 0.03, 0.01), count)
        return self.mix(*((s, self.noise(0.03, 900, 7500) * np.exp(-self.time(0.03) * 190), self.random.uniform(0.2, 1) ** 2) for s in starts))

    def fire(self, seconds, attack=0.08, fade=1.5, low=90, high=1900):
        """A burst of flames."""
        t = self.time(seconds)
        flicker = 0.65 + 0.35 * self.unit(self.band(self.random.normal(size=len(t)), 4, 24))
        body = self.noise(seconds, low, high) * flicker * np.minimum(t / attack, 1) * np.maximum(1 - t / seconds, 0) ** fade
        return self.mix((0, body, 1), (0, self.crackle(seconds, int(seconds * 45)), 0.35))

    def steam(self, seconds=0.4, decay=7.0):
        t = self.time(seconds)
        return self.unit(self.noise(seconds, 2600, 9000) * np.minimum(t / 0.02, 1) * np.exp(-t * decay))

    def splash(self, seconds=0.5, size=1.0):
        t = self.time(seconds)
        water = self.noise(seconds, 350 / size, 4200) * np.minimum(t / 0.015, 1) * np.exp(-t * 8 / size)
        parts = [(0, water, 1)]
        for _ in range(int(16 * seconds)):
            pitch = self.random.uniform(260, 1000) / size
            parts.append((self.random.uniform(0.02, seconds * 0.75), self.sweep(0.07, pitch, pitch * 1.9, 32), self.random.uniform(0.15, 0.5)))
        return self.mix(*parts)

    def thunder(self, seconds=0.9):
        t = self.time(seconds)
        rumble = self.noise(seconds, 35, 260) * (0.55 + 0.45 * self.unit(self.band(self.random.normal(size=len(t)), 3, 14)))
        crack = self.noise(seconds, 700, 8500) * np.exp(-t * 32)
        return self.unit(1.1 * crack + rumble * np.minimum(t / 0.02, 1) * np.exp(-t * 3.2 / seconds))

    def spark(self, seconds=0.3):
        """Electricity: a buzz which breaks off again and again."""
        t = self.time(seconds)
        gate = np.repeat(self.random.uniform(0, 1, len(t) // 180 + 1) > 0.4, 180)[: len(t)]
        buzz = np.sign(np.sin(2 * np.pi * 118 * t)) * self.noise(seconds, 1400, 8000)
        return self.unit(buzz * gate * np.exp(-t * 5 / seconds))

    def bellow(self, seconds, start, end, vowel=(420, 900, 2300), rough=0.35):
        """The voice of a big animal: a buzzing throat and the resonances of its mouth."""
        t = self.time(seconds)
        drift = 1 + 0.03 * self.unit(self.band(self.random.normal(size=len(t)), 2, 12))
        phase = np.cumsum(start * (end / start) ** (t / seconds) * drift) / RATE
        throat = 2 * (phase % 1) - 1 + rough * self.random.normal(size=len(t))
        sound = sum(gain * self.band(throat, f / 1.3, f * 1.3) for f, gain in zip(vowel, (1, 0.7, 0.3)))
        return self.unit(sound * np.minimum(t / 0.05, 1) * np.minimum((seconds - t) / (0.3 * seconds), 1))

    # Finishing.

    def echo(self, sound, delay=0.07, amount=0.45, repeats=6):
        """The sound in a hall."""
        return self.mix(*((i * delay * (1 + 0.07 * i), sound if i == 0 else self.band(sound, 60, 5000 / i), amount**i) for i in range(repeats)))

    def mix(self, *parts):
        """Join parts, each is a start in seconds, a sound and its volume."""
        size = max(int(start * RATE) + len(sound) for start, sound, _ in parts)
        result = np.zeros(size)
        for start, sound, volume in parts:
            first = int(start * RATE)
            result[first : first + len(sound)] += sound * volume
        return result


def master(sound, kind, seconds):
    """Cut the silence, limit the length, and bring the loudness to the one of the original sounds."""
    sound = Mixer.band(sound, 60, 9500)

    # Turn down low frequencies step by step until the sound is bright enough.
    spectrum = np.fft.rfft(sound, 2 * len(sound))
    frequency = np.maximum(np.fft.rfftfreq(2 * len(sound), 1 / RATE), 20)
    for tilt in np.arange(0, 1.55, 0.05):
        changed = spectrum * np.minimum(frequency / 1200, 1) ** tilt
        power = np.abs(changed) ** 2
        if np.sum(power * frequency) >= BRIGHTNESS[kind] * np.sum(power):
            break
    sound = Mixer.unit(np.fft.irfft(changed)[: len(sound)])
    loud = np.nonzero(np.abs(sound) > 0.01)[0]
    sound = sound[loud[0] : min(loud[-1] + 1, loud[0] + int(seconds * RATE))]

    # Soft limiting makes a sound louder without cutting its peaks. Find how much of it is needed.
    drive = 0.05
    for _ in range(60):
        result = np.tanh(drive * sound)
        result /= np.abs(result).max()
        if np.sqrt(np.mean(result**2)) >= LOUDNESS[kind]:
            break
        drive *= 1.15

    fade = np.minimum(1, np.arange(len(result))[::-1] / (0.12 * len(result)))
    return result * 0.98 * fade


# Every function returns the parts of all sounds of one kind of creatures.

# Cinder Court


def cinderling(m):
    steps = [(i * 0.11, m.step(210 - 30 * (i % 2), 2600), 1) for i in range(4)]
    return {
        "ATTK": [(0, m.recording("monster_11", 0.95), 0.8), (0.12, m.whoosh(0.2, 500, 3800), 0.6), (0.24, m.thud(130, 0.2), 0.7), (0.24, m.fire(0.35, 0.02), 0.7)],
        "WNCE": [(0, m.thud(150, 0.12), 0.6), (0.02, m.recording("hurt_03", 1.05), 1), (0.02, m.crackle(0.35, 18), 0.4)],
        "KILL": [(0, m.recording("die_01", 0.9), 1), (0.35, m.thud(110, 0.25), 0.7), (0.4, m.steam(0.6, 6), 0.45), (0.4, m.crackle(0.5, 16), 0.35)],
        "MOVE": steps + [(0, m.crackle(0.45, 16), 0.45)],
    }


def chainguard(m):
    return {
        "ATTK": [(0, m.recording("grunt_04", 0.95), 0.6), (0.05, m.chain(0.35, 12), 0.45), (0.1, m.whoosh(0.28), 0.6), (0.34, m.clank(410, 0.4), 0.9), (0.34, m.thud(85), 0.9), (0.4, m.chain(0.35, 14), 0.5)],
        "WNCE": [(0, m.clank(560, 0.3), 1), (0.04, m.recording("hurt_05", 0.9), 0.9), (0.08, m.chain(0.3, 8), 0.35)],
        "KILL": [(0, m.recording("die_03", 0.8), 1), (0.45, m.thud(70), 0.9), (0.45, m.clank(330, 0.4), 0.6), (0.5, m.chain(0.6, 26, 1600), 0.6)],
        "MOVE": [(0, m.thud(100, 0.15), 0.8), (0.02, m.chain(0.26, 8), 0.4), (0.32, m.thud(90, 0.15), 0.8), (0.34, m.chain(0.26, 8), 0.4)],
    }


def ember_bat(m):
    return {
        "ATTK": [(0, m.recording("monster_13", 1.1), 1), (0.05, m.flap(), 0.6), (0.3, m.recording("eat_03", 0.9), 0.8), (0.3, m.fire(0.3, 0.02), 0.5)],
        "WNCE": [(0, m.recording("hurt_01", 1.1), 1), (0.1, m.flap(0.2), 0.6)],
        "KILL": [(0, m.recording("scream_02", 1.15), 1), (0.2, m.flap(0.2), 0.5), (0.36, m.flap(0.2), 0.4), (0.68, m.thud(120, 0.2), 0.8), (0.7, m.steam(0.35), 0.35)],
        "MOVE": [(0, m.flap(0.24, 1500), 1), (0.22, m.flap(0.24, 1300), 0.9), (0, m.crackle(0.45, 14), 0.35)],
    }


def kiln(m):
    return {
        "ATTK": [(0, m.grind(0.25, 200, 1800), 0.4), (0.22, m.clank(190, 0.6), 1), (0.22, m.thud(60, 0.45), 1), (0.3, m.steam(0.45), 0.5)],
        "WNCE": [(0, m.clank(240, 0.45), 1), (0.03, m.thud(90, 0.2), 0.6), (0.1, m.steam(0.4), 0.5)],
        "KILL": [(0, m.steam(0.7, 3), 0.6), (0.1, m.recording("monster_04", 0.95), 0.6), (0.35, m.clank(170, 0.6), 0.9), (0.55, m.clank(260, 0.4), 0.6), (0.6, m.thud(48, 0.6), 1), (0.65, m.stones(0.6, 14, 500), 0.5)],
        "MOVE": [(0, m.thud(62, 0.3), 1), (0, m.clank(210, 0.25), 0.4), (0.2, m.steam(0.25, 12), 0.3), (0.42, m.thud(56, 0.3), 1), (0.42, m.clank(180, 0.25), 0.4)],
        "SHOT": [(0, m.clank(230, 0.25), 0.4), (0.08, m.thud(55, 0.5), 1), (0.08, m.fire(0.95, 0.03, 1.3), 1), (0.1, m.sweep(0.6, 340, 120, 5), 0.2)],
    }


def magma_scorpion(m):
    legs = [(i * 0.062, m.step(320 + 60 * (i % 3), 4200), 0.9) for i in range(8)]
    return {
        "ATTK": [(0, m.recording("bug_02", 0.62), 0.9), (0.22, m.whoosh(0.2, 700, 5000), 0.7), (0.38, m.thud(120, 0.2), 0.8), (0.4, m.steam(0.45), 0.7)],
        "WNCE": [(0, m.recording("bug_07", 0.72, 40, 3500), 1), (0, m.stones(0.12, 3, 1100), 0.7)],
        "KILL": [(0, m.recording("bug_04", 0.5), 1), (0.4, m.stones(0.3, 10, 900), 0.8), (0.5, m.thud(80, 0.35), 0.8), (0.55, m.steam(0.6, 5), 0.5)],
        "MOVE": legs + [(0, m.steam(0.5, 4), 0.12)],
    }


def tyrant(m):
    return {
        "ATTK": [(0, m.recording("roar_05", 0.8), 1), (0.35, m.whoosh(0.35, 150, 1700), 0.7), (0.62, m.thud(50, 0.55, 0.8), 1), (0.62, m.fire(0.55, 0.02), 0.7)],
        "WNCE": [(0, m.thud(80, 0.2), 0.7), (0.02, m.recording("monster_09", 0.72), 1)],
        "KILL": [(0, m.recording("roar_06", 0.68), 1), (0.05, m.recording("monster_20", 0.8), 0.5), (0.85, m.thud(42, 0.7, 0.8), 1), (0.85, m.fire(0.6, 0.02), 0.5), (0.9, m.clank(210, 0.4), 0.3)],
        "MOVE": [(0, m.thud(48, 0.4, 0.7), 1), (0.05, m.chain(0.2, 5), 0.15), (0.48, m.thud(44, 0.4, 0.7), 1), (0.52, m.chain(0.2, 5), 0.15)],
        "SHOT": [(0, m.recording("roar_04", 0.75), 0.7), (0.25, m.fire(1.0, 0.05, 1.2, 70, 2600), 1), (0.25, m.thud(45, 0.5), 0.8)],
    }


# Fourfold


def pebbling(m):
    return {
        "ATTK": [(0, m.recording("cute_08", 0.8), 0.7), (0.2, m.whoosh(0.15, 600, 3000), 0.4), (0.3, m.stones(0.12, 3, 620), 1), (0.3, m.thud(140, 0.18), 0.7)],
        "WNCE": [(0, m.stones(0.1, 2, 850), 1), (0.03, m.recording("cute_01", 1.0), 0.8)],
        "KILL": [(0, m.recording("cute_04", 0.75), 0.8), (0.4, m.stones(0.6, 18, 800), 1), (0.42, m.thud(110, 0.2), 0.6)],
        "MOVE": [(i * 0.17, m.stones(0.1, 2, 600 + 90 * (i % 2)), 1) for i in range(3)],
        "SHOT": [(0, m.recording("cute_07", 0.9), 0.5), (0.08, m.whoosh(0.4, 500, 3400), 1), (0.05, m.stones(0.1, 1, 700), 0.4), (0.5, m.whoosh(0.3, 700, 2600), 0.3)],
    }


def tidewalker(m):
    return {
        "ATTK": [(0, m.recording("slime_02", 0.6), 0.7), (0.05, m.wind(0.4, 420), 0.4), (0.35, m.splash(0.6, 1.3), 1), (0.35, m.thud(75, 0.35), 0.8)],
        "WNCE": [(0, m.splash(0.4), 1), (0.02, m.recording("slime_07", 0.7), 0.7)],
        "KILL": [(0, m.recording("burble_02", 0.65), 0.8), (0.4, m.splash(0.9, 1.6), 1), (0.85, m.splash(0.4, 0.8), 0.4)],
        "MOVE": [(0, m.splash(0.32, 1.1), 1), (0, m.thud(90, 0.18), 0.4), (0.34, m.splash(0.32, 1.2), 0.9), (0.34, m.thud(85, 0.18), 0.4)],
    }


def galewing(m):
    return {
        "ATTK": [(0, m.recording("monster_14", 0.85), 0.9), (0.05, m.whoosh(0.45, 400, 4200), 0.8), (0.42, m.thud(130, 0.18), 0.7), (0.4, m.wind(0.4, 800), 0.4)],
        "WNCE": [(0, m.recording("alien_10", 0.95), 0.9), (0.1, m.flap(0.25, 2200), 0.8)],
        "KILL": [(0, m.recording("monster_18", 0.85), 1), (0.3, m.wind(0.9, 620), 0.7), (0.8, m.flap(0.25), 0.4)],
        "MOVE": [(0, m.flap(0.35, 1700), 1), (0.02, m.wind(0.55, 700), 0.45), (0.33, m.flap(0.3, 1500), 0.7)],
    }


def firebrand(m):
    return {
        "ATTK": [(0, m.recording("alien_08", 0.75), 0.5), (0.05, m.fire(0.45, 0.12), 0.7), (0.35, m.fire(0.45, 0.01, 1.8, 90, 3200), 1), (0.35, m.thud(110, 0.2), 0.6)],
        "WNCE": [(0, m.recording("breath_02", 0.8), 0.7), (0, m.fire(0.45, 0.02, 1.4, 200, 3500), 1)],
        "KILL": [(0, m.fire(0.7, 0.1, 1.0, 100, 2600), 1), (0.1, m.recording("weird_06", 0.8), 0.6), (0.6, m.steam(0.6, 6), 0.6), (0.6, m.crackle(0.5, 14), 0.5)],
        "MOVE": [(0, m.fire(0.3, 0.1, 1, 80, 1300), 1), (0.3, m.fire(0.35, 0.1, 1, 80, 1200), 0.9)],
        "SHOT": [(0, m.whoosh(0.3, 200, 1800), 0.6), (0.18, m.fire(0.85, 0.03, 1.5, 110, 3600), 1), (0.18, m.sweep(0.5, 620, 190, 6), 0.2)],
    }


def thunderhead(m):
    return {
        "ATTK": [(0, m.spark(0.22), 0.6), (0.2, m.thunder(0.9), 1)],
        "WNCE": [(0, m.spark(0.35), 0.8), (0, m.thud(90, 0.25), 0.7), (0.1, m.wind(0.4, 480), 0.4)],
        "KILL": [(0, m.thunder(0.7), 0.9), (0.35, m.spark(0.3), 0.4), (0.45, m.thunder(1.0) * np.linspace(1, 0.1, len(m.time(1.0))), 0.7), (0.5, m.wind(0.9, 380), 0.5)],
        "MOVE": [(0, m.wind(0.7, 330), 1), (0.1, m.noise(0.55, 40, 200) * np.sin(np.pi * m.time(0.55) / 0.55), 0.6), (0.3, m.spark(0.12), 0.18)],
    }


def primordial(m):
    return {
        "ATTK": [(0, m.recording("roar_04", 0.6), 0.9), (0.3, m.whoosh(0.35, 150, 2000), 0.5), (0.58, m.thud(45, 0.55, 0.9), 1), (0.58, m.stones(0.4, 10, 420), 0.6), (0.6, m.fire(0.5, 0.02), 0.5), (0.62, m.splash(0.4), 0.35)],
        "WNCE": [(0, m.stones(0.25, 6, 420), 0.9), (0.02, m.recording("monster_12", 0.7), 0.9), (0.05, m.spark(0.2), 0.25)],
        "KILL": [(0, m.recording("monster_07", 0.6), 1), (0.3, m.fire(0.5, 0.05), 0.5), (0.55, m.splash(0.6, 1.4), 0.6), (0.7, m.stones(0.8, 24, 380), 0.9), (0.8, m.thud(40, 0.7, 0.9), 1), (0.9, m.wind(0.7, 420), 0.4)],
        "MOVE": [(0, m.thud(46, 0.42, 0.8), 1), (0.02, m.stones(0.3, 5, 420), 0.35), (0.25, m.wind(0.4, 420), 0.2), (0.5, m.thud(42, 0.42, 0.8), 1), (0.52, m.stones(0.3, 5, 380), 0.35)],
    }


# Duskmarch


def lamplighter(m):
    return {
        "ATTK": [(0, m.recording("human_05", 0.95), 0.7), (0.1, m.whoosh(0.25), 0.8), (0.32, m.clank(900, 0.25), 0.6), (0.32, m.thud(120, 0.2), 0.9), (0.36, m.ring(2300, 0.3, decay=12), 0.25)],
        "WNCE": [(0, m.thud(140, 0.14), 0.7), (0.02, m.recording("human_06", 0.95), 1), (0.05, m.ring(2100, 0.25, decay=14), 0.2)],
        "KILL": [(0, m.recording("human_01", 0.8), 1), (0.45, m.thud(95, 0.25), 0.8), (0.5, m.chain(0.4, 22, 3200), 0.7), (0.55, m.steam(0.35), 0.25)],
        "MOVE": [(0, m.step(120, 1500), 1), (0.12, m.ring(1700, 0.2, decay=16), 0.18), (0.3, m.step(110, 1400), 1), (0.4, m.ring(1500, 0.2, decay=16), 0.15)],
    }


def outrider(m):
    return {
        "ATTK": [(0, m.gallop(0.35), 0.7), (0.15, m.recording("human_07", 1.0), 0.6), (0.25, m.whoosh(0.25, 500, 4000), 0.7), (0.45, m.thud(110, 0.25), 1)],
        "WNCE": [(0, m.thud(120, 0.15), 0.6), (0.02, m.bellow(0.5, 620, 380, (900, 1700, 3000), 0.5), 0.9), (0.25, m.hoof(), 0.5)],
        "KILL": [(0, m.bellow(0.7, 700, 260, (900, 1700, 3000), 0.5), 0.9), (0.05, m.recording("human_02", 0.9), 0.6), (0.6, m.thud(62, 0.45), 1), (0.72, m.hoof(200), 0.5)],
        "MOVE": [(0, m.gallop(0.75), 1)],
        "SHOT": [(0, m.grind(0.2, 500, 2400), 0.25), (0.2, m.ring(190, 0.3, (1, 2, 3, 4.1), 14, 0.7), 0.8), (0.2, m.noise(0.05, 900, 6000) * np.exp(-m.time(0.05) * 70), 0.8), (0.24, m.whoosh(0.6, 1200, 6500), 0.8)],
    }


def moorhorn(m):
    return {
        "ATTK": [(0, m.gallop(0.4, 0.09, 0.05, 150), 0.7), (0, m.bellow(0.55, 118, 150), 0.9), (0.48, m.thud(60, 0.4, 0.8), 1), (0.48, m.stones(0.08, 2, 500), 0.4)],
        "WNCE": [(0, m.thud(95, 0.16), 0.6), (0.02, m.bellow(0.5, 170, 125, (520, 1050, 2400), 0.6), 1)],
        "KILL": [(0, m.bellow(1.0, 160, 72, (450, 900, 2200), 0.45), 1), (0.85, m.thud(48, 0.5, 0.8), 1)],
        "MOVE": [(0, m.hoof(140), 1), (0.17, m.hoof(125), 0.8), (0.36, m.hoof(145), 1), (0.53, m.hoof(120), 0.8), (0.25, m.recording("nose", 0.75), 0.25)],
    }


def shade(m):
    return {
        "ATTK": [(0, m.echo(m.recording("breath", 0.62)), 0.9), (0.1, m.wind(0.6, 880), 0.6), (0.35, m.whoosh(0.3, 900, 6000), 0.7), (0.5, m.thud(100, 0.2), 0.4)],
        "WNCE": [(0, m.echo(m.recording("human_08", 0.7, 300)), 0.9), (0, m.wind(0.4, 1100), 0.4)],
        "KILL": [(0, m.echo(m.recording("scream_01", 0.72, 200)), 1), (0.2, m.wind(1.2, 700) * np.linspace(1, 0.2, len(m.time(1.2))), 0.7)],
        "MOVE": [(0, m.wind(0.75, 560), 1), (0.15, m.echo(m.recording("breath_02", 0.55, 300)), 0.3)],
    }


def lancer(m):
    return {
        "ATTK": [(0, m.gallop(0.45, 0.09, 0.06), 0.7), (0.1, m.recording("human_03", 0.85), 0.6), (0.48, m.clank(470, 0.4), 0.9), (0.48, m.thud(68, 0.4), 1), (0.5, m.stones(0.12, 4, 1200), 0.4)],
        "WNCE": [(0, m.clank(640, 0.3), 1), (0.04, m.recording("human_02", 0.82), 0.8), (0.25, m.hoof(), 0.4)],
        "KILL": [(0, m.recording("human_04", 0.8), 0.9), (0.15, m.bellow(0.6, 640, 300, (900, 1700, 3000), 0.5), 0.5), (0.6, m.thud(58, 0.45), 1), (0.6, m.clank(380, 0.4), 0.7), (0.78, m.clank(520, 0.3), 0.4)],
        "MOVE": [(0, m.gallop(0.75, 0.11, 0.1, 210), 1), (0.05, m.chain(0.65, 14, 2200), 0.22)],
    }


def cairn_king(m):
    return {
        "ATTK": [(0, m.recording("troll_01", 0.58), 0.7), (0.05, m.grind(0.5), 0.7), (0.52, m.thud(44, 0.6, 0.9), 1), (0.52, m.stones(0.35, 9, 480), 0.7), (0.54, m.ring(310, 0.5, decay=8), 0.25)],
        "WNCE": [(0, m.stones(0.2, 6, 520), 1), (0.02, m.thud(75, 0.25), 0.7), (0.08, m.recording("grunt_09", 0.8), 0.7)],
        "KILL": [(0, m.echo(m.recording("die_03", 0.55)), 0.9), (0.35, m.grind(0.6), 0.5), (0.7, m.thud(40, 0.7, 1), 1), (0.65, m.stones(0.85, 30, 430), 0.9)],
        "MOVE": [(0, m.grind(0.3), 0.5), (0.18, m.thud(50, 0.35, 0.9), 1), (0.5, m.grind(0.3), 0.5), (0.68, m.thud(46, 0.3, 0.9), 1)],
    }


# Knight


def sentinel(m):
    return {
        "ATTK": [(0, m.choir(0.5, 523, 784), 0.35), (0.05, m.flap(0.3, 1800), 0.8), (0.12, m.whoosh(0.28, 500, 4500), 0.7), (0.36, m.bell(880, 0.75, 6), 0.9), (0.36, m.thud(110, 0.25), 0.8)],
        "WNCE": [(0, m.bell(660, 0.5, 9), 1), (0, m.thud(130, 0.14), 0.7), (0.08, m.flap(0.25), 0.5)],
        "KILL": [(0, m.bell(740, 0.9, 4), 0.8), (0.1, m.choir(0.9, 622, 440, 349), 0.7), (0.45, m.chain(0.55, 20, 3400), 0.45), (0.55, m.flap(0.3), 0.5)],
        "MOVE": [(0, m.flap(0.3, 1500), 1), (0.05, m.choir(0.6, 784), 0.12), (0.3, m.flap(0.3, 1400), 0.9)],
    }


def dawnwarden(m):
    return {
        "ATTK": [(0, m.recording("human_07", 0.82), 0.6), (0.02, m.flap(0.3, 1600), 0.6), (0.15, m.whoosh(0.32, 700, 6000), 0.8), (0.42, m.clank(620, 0.35), 0.7), (0.42, m.thud(75, 0.35), 0.9), (0.42, m.ring(1240, 0.8, decay=6), 0.4)],
        "WNCE": [(0, m.clank(720, 0.3), 0.9), (0.03, m.recording("human_03", 0.85), 0.9), (0.15, m.flap(0.25), 0.4)],
        "KILL": [(0, m.recording("human_01", 0.72), 0.9), (0.4, m.flap(0.3), 0.6), (0.6, m.thud(62, 0.4), 0.9), (0.6, m.clank(430, 0.4), 0.5), (0.5, m.choir(1.0, 523, 659, 784), 0.55)],
        "MOVE": [(0, m.flap(0.36, 1200), 1), (0.36, m.flap(0.36, 1100), 0.95), (0.1, m.whoosh(0.4, 200, 1400), 0.3)],
    }


# The first four letters of the files, and the longest attack, death, movement, reaction to a hit and shot in seconds.
CREATURES = {
    "CNDL": (cinderling, 0.8, 1.1, 0.5, 0.5, 0),
    "CHNG": (chainguard, 0.95, 1.2, 0.65, 0.55, 0),
    "EMBB": (ember_bat, 0.75, 1.1, 0.5, 0.5, 0),
    "KILN": (kiln, 1.0, 1.35, 0.75, 0.65, 1.15),
    "MGSC": (magma_scorpion, 0.95, 1.2, 0.6, 0.55, 0),
    "TYRN": (tyrant, 1.3, 1.6, 0.95, 0.75, 1.4),
    "PBBL": (pebbling, 0.6, 1.05, 0.5, 0.5, 0.85),
    "TIDE": (tidewalker, 1.0, 1.35, 0.7, 0.55, 0),
    "GALE": (galewing, 0.85, 1.25, 0.65, 0.6, 0),
    "FBRD": (firebrand, 0.85, 1.25, 0.65, 0.5, 1.05),
    "THND": (thunderhead, 1.1, 1.5, 0.75, 0.55, 0),
    "PRIM": (primordial, 1.25, 1.65, 0.95, 0.7, 0),
    "LMPL": (lamplighter, 0.75, 1.05, 0.6, 0.6, 0),
    "OUTR": (outrider, 0.8, 1.15, 0.85, 0.6, 0.95),
    "MOOR": (moorhorn, 0.95, 1.4, 0.7, 0.6, 0),
    "SHDE": (shade, 0.95, 1.5, 0.8, 0.8, 0),
    "LNCR": (lancer, 0.95, 1.2, 0.85, 0.65, 0),
    "CAIR": (cairn_king, 1.2, 1.6, 1.0, 0.65, 0),
    "SNTL": (sentinel, 1.05, 1.15, 0.65, 0.55, 0),
    "DAWN": (dawnwarden, 1.1, 1.5, 0.75, 0.6, 0),
}


def make(name):
    """Return the sounds of one kind of creatures as floating point samples: kind of the sound -> samples."""
    creature, attack, death, move, wince, shot = CREATURES[name]
    lengths = {"ATTK": attack, "KILL": death, "MOVE": move, "WNCE": wince, "SHOT": shot}
    mixer = Mixer(name)
    return {kind: master(mixer.mix(*parts), kind, lengths[kind]) for kind, parts in creature(mixer).items()}


def build():
    return {f"{name}{kind}.82M": encode_sound(sound) for name in CREATURES for kind, sound in make(name).items()}
