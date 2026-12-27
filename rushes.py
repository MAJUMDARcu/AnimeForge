"""Six frames per take, in source order, for edit decisions."""
import subprocess
from PIL import Image
from pathlib import Path
for first,last in ((0,6),(6,13)):
    grid=Image.new("RGB",(6*192,(last-first)*112),"#141120")
    for idx in range(first,last):
        src=Path(f"site/duel-v1/{idx:02}.mp4")
        if not src.exists(): continue
        subprocess.run(["ffmpeg","-y","-loglevel","error","-i",str(src),"-vf","fps=2,scale=192:110,tile=6x1","-frames:v","1","tile.png"],check=True)
        grid.paste(Image.open("tile.png"),(0,(idx-first)*112))
    grid.save(f"site/takes{first}.jpg",quality=94)
