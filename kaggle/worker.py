"""Private Kaggle worker. The submitter substitutes the exact GitHub revision."""
import sys, subprocess as sp, requests, json, os, tempfile
from pathlib import Path
import torch

if not torch.cuda.is_available():raise RuntimeError('A free Kaggle GPU is required')
device=torch.cuda.get_device_name(0)
sha='COMMIT_ID'
run='RUN_ID'
target=Path('/kaggle/working')
sp.run([sys.executable,'-m','pip','install','-q','-U','diffusers','accelerate','sentencepiece','imageio-ffmpeg'],check=True)
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)
    for path in ('opening.png','foley.py','colab/generate.py','colab/assemble.py','colab/edit.json'):
        r=requests.get('https://raw.githubusercontent.com/MAJUMDARcu/AnimeForge/'+sha+'/'+path,timeout=60)
        r.raise_for_status()
        (root/Path(path).name).write_bytes(r.content)
    for script in ('generate.py','assemble.py'):
        sp.run([sys.executable,'-u',script],cwd=root,check=True)
    import shutil
    for name in ('AnimeForge38.mp4','review.jpg'):shutil.copyfile(root/name,target/name)
    (target/'render.json').write_text(json.dumps(dict(sha=sha,run=run,gpu=device)))
