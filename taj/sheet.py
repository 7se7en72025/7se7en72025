"""contact sheet of moments: sheet.py out.png frame when when ..."""
import sys; from datetime import datetime; from PIL import Image, ImageDraw; import taj, almanac
o, k, *w = sys.argv[1:]; S = Image.new("RGB", (3 * 672, -(-len(w) // 3) * 378))
for i, x in enumerate(w):
    x, _, kk = x.partition("@"); s = almanac.now(datetime.fromisoformat(x).replace(tzinfo=almanac.IST)); f = taj.Scene(s).frame(int(kk or k)); ImageDraw.Draw(f).text((6, 4), almanac.name(s), "white"); S.paste(f, (i % 3 * 672, i // 3 * 378))
S.save(o)
