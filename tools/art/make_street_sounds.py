"""Cuts, cleans and mixes the recordings listed in CREDITS.md into the sounds of the game.

blender -b --factory-startup -P make_street_sounds.py -- <folder of downloaded recordings> <project folder>
Blender is only used because it can read mp3 and write ogg. Hammer, bell, whoosh and the
little oud phrases are synthesised here.
"""
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from sound_tools import OUT, RATE, high_pass, loop, low_pass, mix, phrase, ringing, rng, save, shape, take

OUT.mkdir(exist_ok=True)
# Bumping into somebody: a dull thud and cloth. No cry, nobody is hurt.
thud, cloth, short = take(346695, 0.6, 1.25), take(504626, 0.33, 0.95), take(82027, 0.0, 0.34, fade_out=0.15)
save("bump_person_a", mix((thud, 0, 0.95), (low_pass(cloth, 2500), 0.03, 0.45)))
save("bump_person_b", mix((low_pass(short, 1800), 0, 0.8), (thud, 0.02, 0.6), (low_pass(cloth, 1800), 0.12, 0.3)))
save("bump_thing_a", mix((take(504626, 0.3, 1.5, fade_out=0.3), 0, 0.85), (low_pass(take(151624, 0, 0.4), 2200), 0.02, 0.35)))
save("bump_thing_b", mix((thud, 0, 0.8), (low_pass(take(151624, 0, 0.5, fade_out=0.25), 3000), 0.04, 0.5)))
# Metal on metal, with the glass that rolls away.
save("crash_a", take(237375, 0.4, 2.9, fade_out=1.0))
save("crash_b", take(592388, 0.0, 1.9, fade_out=0.9))
save("crash_c", take(420356, 0.0, 2.2, fade_out=0.8))
# In the taxi people always jump clear, so only the tyres are heard.
save("brakes_a", take(426021, 0.1, 1.25, fade_in=0.03, fade_out=0.35, peak=0.8))
save("brakes_b", take(426021, 0.35, 1.3, fade_in=0.03, fade_out=0.3, peak=0.8))
# A babouche on its target.
save("slap_a", take(444407, 0.0, 0.5, fade_out=0.2))
save("slap_b", take(390462, 0.0, 0.35, fade_out=0.15))
save("coin", take(396193, 0.0, 0.2, fade_out=0.05, peak=0.7))
save("bray", take(560692, 0.15, 1.6, fade_out=0.2))
save("taxi_horn", take(434878, 0.0, 0.8, fade_out=0.2))
save("horn", take(434878, 0.0, 0.8, fade_out=0.2, peak=0.95))
save("hooves", take(549882, 20.0, 22.6, fade_in=0.05, fade_out=0.4))
save("moped", mix((take(3185, 2.6, 6.0, fade_in=0.3, fade_out=0.9), 0, 1.0), (take(423990, 0.0, 0.7), 0.35, 0.4)))
# Synthesised.
hammer = lambda f: ringing([(f, 1), (f * 2.76, 0.6), (f * 5.4, 0.35), (f * 8.9, 0.2)], 0.5, 11) + shape(rng.uniform(-1, 1, int(0.5 * RATE)), 0.001, 0.49, 0.3) * np.exp(-np.arange(int(0.5 * RATE)) / 300)
save("hammer", mix((shape(hammer(920), 0.001, 0.2, 0.7), 0, 1), (shape(hammer(960), 0.001, 0.2, 0.45), 0.42, 1), (shape(hammer(905), 0.001, 0.2, 0.7), 1.2, 1), (shape(hammer(948), 0.001, 0.2, 0.4), 1.62, 1), (np.zeros(int(0.01 * RATE)), 2.39, 1)))
save("bell", mix(*[(shape(ringing([(1480, 1), (2960, 0.4), (4020, 0.35)], 0.7, 6), 0.001, 0.2, 0.6), i * 0.17, 1 - 0.12 * i) for i in range(4)]))
n = int(0.42 * RATE)
sweep = high_pass(low_pass(rng.uniform(-1, 1, n), 2600), 350) * np.sin(np.linspace(0, np.pi, n)) ** 2
save("whoosh", shape(sweep, 0.01, 0.1, 0.8))
save("served", phrase([0, 4, 7, 12], 0.09))
save("won", phrase([0, 1, 4, 5, 7, 8, 7, 12], 0.15))
save("lost", phrase([12, 8, 7, 5, 4, 1, 0], 0.17))
save("baraka", mix((phrase([0, 4, 7, 12, 16, 19], 0.06), 0, 0.9), (shape(ringing([(1174, 1), (1762, 0.6), (2349, 0.5)], 1.6, 2.6), 0.2, 0.5, 0.35), 0.1, 1)))
# The real places. No passage with the call to prayer or a sermon: the recording called
# "Medina Fez" has one, so it is not used.
market = take(467469, 14, 112, fade_out=0.01)
souk = take(424280, 4, 102, fade_out=0.01)
loop("medina_ambience", high_pass(market, 90) * 0.8 + high_pass(souk, 140) * 0.45)
city = take(451121, 6, 112, fade_out=0.01)
horns = take(457425, 0, 6.7, fade_out=0.01)
far = np.zeros(len(city))
for at, volume in ((9, 0.10), (31, 0.06), (52, 0.12), (77, 0.07)):
    far[at * RATE:at * RATE + len(horns)] += low_pass(horns, 1900) * volume
loop("casablanca_ambience", high_pass(city, 60) + far)
