"""Speaks the Darija lines with the HADRA voice model. Slow: one to two minutes a line without a graphics card.

python speak_darija.py <project> <model folder> <out folder> <part>/<parts> <id> [id ...]

Model: Jip7e/habibi-tts-doda-darija (Apache 2.0), a fine-tuned Habibi/F5-TTS. It speaks in the voice of a
short sample: refs/<speaker>.wav + .txt in the model folder, taken from the DODa recordings (CC BY 4.0).
make_voices.py then turns what comes out into street voices. A file that exists is not spoken again.
"""
import importlib.machinery
import json
import pathlib
import sys
import time
import types

# F5-TTS wants wandb, which only serves to train it.
_no = types.ModuleType("wandb")
_no.__spec__ = importlib.machinery.ModuleSpec("wandb", None)
sys.modules["wandb"] = _no

import soundfile as sf
import torch
import torchaudio

ROOT, MODEL, OUT = map(pathlib.Path, sys.argv[1:4])
PART, PARTS = map(int, sys.argv[4].split("/"))
ONLY = sys.argv[5:]
# Several speakers for each kind of voice, so that the street does not sound like one person.
WHO = {"man": ("M2_0", "M3_0", "M1_1", "M3_1", "M2_3"), "simo": ("M1_1",), "young": ("M1_2", "M1_0"), "old": ("M2_2", "M3_2"),
       "woman": ("F1_2", "F4_1", "F2_1", "F3_1"), "kid": ("F3_4", "F1_5")}
# Words the model reads better when they are written as they are said.
SPELL = {"50": "خمسين", "گ": "ڭ"}

torch.set_num_threads(16 // PARTS)


def load(path, *_a, **_k):
    x, rate = sf.read(path, dtype="float32", always_2d=True)
    return torch.from_numpy(x.T.copy()), rate


torchaudio.load = load
from f5_tts.infer import utils_infer as infer
from f5_tts.model import DiT

model = infer.load_model(DiT, dict(dim=1024, depth=22, heads=16, ff_mult=2, text_dim=512, conv_layers=4), str(MODEL / "m/model_ema.safetensors"), vocab_file=str(MODEL / "m/vocab.txt"), device="cpu").float()
# Whole numbers instead of fractions in the big layers: faster, and no difference to the ear at this size.
model.transformer = torch.ao.quantization.quantize_dynamic(model.transformer, {torch.nn.Linear}, dtype=torch.qint8)
vocoder = infer.load_vocoder("vocos", is_local=True, local_path=str(MODEL / "voc"), device="cpu")
lines = json.loads((ROOT / "tools/text/darija.json").read_text(encoding="utf-8"))
OUT.mkdir(parents=True, exist_ok=True)
for i, job in enumerate(ONLY):
    name, _, take = job.partition("#")
    take = int(take or 1)
    out = OUT / f"{name}#{take}.wav"
    if i % PARTS != PART or out.exists() or not lines[name][2]:
        continue
    began, (text, _french, who) = time.time(), lines[name]
    for a, b in SPELL.items():
        text = text.replace(a, b)
    ref = WHO[who][(sum(map(ord, name)) + take) % len(WHO[who])]
    said = (MODEL / f"refs/{ref}.txt").read_text(encoding="utf-8").strip() + ". "
    torch.manual_seed(take)
    x, rate, _ = infer.infer_process(str(MODEL / f"refs/{ref}.wav"), said, text.replace("\n", " "), model, vocoder, speed=0.85, nfe_step=16, cfg_strength=2.0, sway_sampling_coef=-1.0, device="cpu",
                                     progress=types.SimpleNamespace(tqdm=lambda it, **_k: it), show_info=lambda *_a: None)
    sf.write(out, x, rate)
    print("SPOKEN", out.name, ref, f"{len(x) / rate:.1f} s, made in {time.time() - began:.0f} s", flush=True)
