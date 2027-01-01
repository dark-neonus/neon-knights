"""Last step of scripts/commander_banners.sh: paints over the renders like the rest of the interface; the arms for the cloth become worn paint in a square."""
import pathlib, sys
import numpy as np
from PIL import Image
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from post import finish, fbm
src, look = pathlib.Path(sys.argv[1]), sys.argv[2]
game = pathlib.Path(__file__).resolve().parents[2] / "game/ui/art"
for race in ("human", "elf", "necropolis"):
    finish(src / race / "crest.png", f"{look}/{race}_crest.png" if look else game / f"skins/{race}/crest.png")
for f in sorted((src / "c").glob("*.png")):
    to = pathlib.Path(look or game / "commanders") / f.name
    to.parent.mkdir(exist_ok=True)
    finish(f, to)
    if f.stem.endswith("_mark"):
        im = Image.open(to); im = im.crop(im.getchannel("A").point(lambda a: 255 * (a > 20)).getbbox())
        side = int(max(im.size) * 1.06); out = Image.new("RGBA", (side, side)); out.paste(im, ((side - im.width) // 2, (side - im.height) // 2))
        a = np.asarray(out.resize((256, 256), Image.LANCZOS), float) / 255
        worn = np.clip((fbm(256, 5, 6) - .2) * 7, .72, 1)  # paint that has come off in places
        a[..., 3] *= worn; a[..., :3] **= .8  # and a little brighter, to be read from afar
        Image.fromarray((a * 255).astype(np.uint8)).save(to, optimize=True)
