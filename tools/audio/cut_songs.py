"""Cuts one long MP3 into its songs, without encoding it again, and writes the list the game plays.

    python tools/audio/cut_songs.py <file.mp3> <project folder>

Needs `av` and `numpy`. The times are those given by the owner; each cut is moved to the quietest
moment near its time, the silence around each song is left out, and the loudness of each song is
measured so that the game can play them all equally loud.
"""
import pathlib
import sys

import av
import numpy as np

SONGS = [("0:00", "عهد الأصدقاء"), ("1:48", "القناص"), ("3:08", "ريمي"), ("5:13", "بليزينغ تيم"),
         ("6:41", "أبطال الكرة ج 2"), ("8:26", "أنا وأختي"), ("10:38", "الكابتن ماجد ج 3"),
         ("12:15", "النمر المقنع"), ("13:29", "الحديقة السرية"), ("15:19", "باتمان"),
         ("16:43", "المقاتل النبيل"), ("18:11", "سندريلا"), ("19:41", "دراغون بول"),
         ("22:03", "سلام دانك"), ("23:43", "دروبي مع دو ري مي"), ("25:25", "سابق ولاحق"),
         ("26:55", "هزيم الرعد"), ("29:07", "أنا وأخي"), ("30:45", "شوت"), ("32:35", "توم سوير")]
RATE = 8000
STEP = 200  # samples: 40 measures each second
LOUD = -17.0  # every song is brought to this loudness, in decibels

source, project = sys.argv[1], pathlib.Path(sys.argv[2])
folder = project / "audio/spacetoon"

with av.open(source) as f:
    low = av.AudioResampler("s16", "mono", RATE)
    x = np.concatenate([g.to_ndarray()[0] for a in f.decode(audio=0) for g in low.resample(a)]).astype(np.float32) / 32768
power = (x[: len(x) // STEP * STEP].reshape(-1, STEP) ** 2).mean(1)
level = 10 * np.log10(power + 1e-10)
per_second = RATE // STEP

cuts = []
for time, _ in SONGS:
    minutes, seconds = map(int, time.split(":"))
    first = max(0, (minutes * 60 + seconds - 3) * per_second)
    quiet = np.convolve(level[first : first + 5 * per_second], np.ones(12) / 12, "valid")
    cuts.append(0 if time == "0:00" else first + int(quiet.argmin()) + 6)
cuts.append(len(level))

parts, gains = [], []
for a, b in zip(cuts, cuts[1:]):
    heard = np.nonzero(level[a:b] > -52)[0]
    start, end = a + max(0, heard[0] - 4), min(b, a + heard[-1] + 8)
    parts.append((start / per_second, end / per_second))
    gains.append(round(float(np.clip(LOUD - 10 * np.log10(power[start:end].mean()), -8, 8)), 1))

for number, (start, end) in enumerate(parts):
    with av.open(source) as f, av.open(str(folder / f"{number + 1:02d}.mp3"), "w") as out:
        track = f.streams.audio[0]
        copy = out.add_stream_from_template(track)
        f.seek(int(start * 1e6))
        shift = None
        for packet in f.demux(track):
            if packet.pts is None or packet.pts * packet.time_base < start:
                continue
            if packet.pts * packet.time_base > end:
                break
            shift = packet.pts if shift is None else shift
            packet.pts -= shift
            packet.dts = packet.pts
            packet.stream = copy
            out.mux(packet)
    print(number + 1, SONGS[number][1], "%.1f s to %.1f s, gain %.1f" % (start, end, gains[number]))

text = '[gd_resource type="Resource" script_class="SongList" format=3]\n\n'
text += '[ext_resource type="Script" path="res://data/song_list.gd" id="1"]\n\n[resource]\nscript = ExtResource("1")\n'
text += "titles = PackedStringArray(%s)\n" % ", ".join('"%s"' % t for _, t in SONGS)
text += "files = PackedStringArray(%s)\n" % ", ".join('"res://audio/spacetoon/%02d.mp3"' % (i + 1) for i in range(len(SONGS)))
text += "gains = PackedFloat32Array(%s)\n" % ", ".join(map(str, gains))
(project / "data/spacetoon_songs.tres").write_text(text, encoding="utf-8", newline="\n")
