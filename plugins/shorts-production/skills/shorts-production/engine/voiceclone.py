"""Voice clone narration with Chatterbox Multilingual (MIT, local GPU, free). Runs in its own venv
(a venv with Python 3.13 + torch with CUDA + chatterbox-tts; point CHATTERBOX_PY at its python), called by block.py when a spec sets
"voice": {"engine": "chatterbox", "ref": "<workspace-relative reference wav>"}.

  <venv python> voiceclone.py jobs.json      jobs = [{"text", "out", "ref", "lang"?, "exaggeration"?, "cfg"?}]

The reference is a clean 10-30 s recording of the narrator. Only the owner's own voice, with their OK.
"""
import json
import sys

import numpy as np
import soundfile as sf
import torch
from chatterbox.mtl_tts import ChatterboxMultilingualTTS


def main():
    jobs = json.load(open(sys.argv[1], encoding="utf-8"))
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    model = ChatterboxMultilingualTTS.from_pretrained(device=dev)
    for j in jobs:
        torch.manual_seed(j.get("seed", 7))
        wav = model.generate(j["text"], language_id=j.get("lang", "pt"), audio_prompt_path=j["ref"],
                             exaggeration=j.get("exaggeration", 0.5), cfg_weight=j.get("cfg", 0.5))
        sf.write(j["out"], np.asarray(wav.squeeze(0).cpu(), dtype=np.float32), model.sr)
        print("wrote", j["out"], flush=True)


if __name__ == "__main__":
    main()
