"""Before / after film sheet: the same grab, same camera, frames at matching times, before on top."""
import glob, os, re, sys
from PIL import Image, ImageDraw, ImageFont

def frames(d, trial):
    out = {}
    for f in sorted(glob.glob(os.path.join(d, "t%02d_*.png" % trial))):
        m = re.search(r"t\d+_(\d+)_\+?(-?[\d.]+)s\.png$", os.path.basename(f))
        out[float(m.group(2))] = f
    return out

def nearest(fr, t):
    k = min(fr, key=lambda x: abs(x - t))
    return k, fr[k]

def sheet(before_dir, after_dir, trial, times, dst, title, cell_w=400, crop=None):
    fb, fa = frames(before_dir, trial), frames(after_dir, trial)
    font = ImageFont.truetype("segoeuib.ttf", 17)
    small = ImageFont.truetype("segoeui.ttf", 14)
    pad, lab, head = 6, 24, 30
    im0 = Image.open(next(iter(fb.values())))
    box = crop or (0, 0, im0.width, im0.height)
    cw, ch = box[2] - box[0], box[3] - box[1]
    cell_h = int(cell_w * ch / cw)
    W = 86 + len(times) * (cell_w + pad) + pad
    H = head + 2 * (cell_h + lab + pad) + pad
    S = Image.new("RGB", (W, H), (28, 28, 32))
    d = ImageDraw.Draw(S)
    d.text((pad, 5), title, font=font, fill=(235, 235, 235))
    for row, (fr, name, col) in enumerate(((fb, "BEFORE", (240, 150, 110)), (fa, "AFTER", (130, 215, 150)))):
        y = head + row * (cell_h + lab + pad)
        d.text((pad, y + cell_h // 2 - 10), name, font=font, fill=col)
        for i, t in enumerate(times):
            k, f = nearest(fr, t)
            im = Image.open(f).convert("RGBA")
            im.putalpha(255)
            im = im.convert("RGB").crop(box).resize((cell_w, cell_h), Image.LANCZOS)
            x = 86 + i * (cell_w + pad)
            S.paste(im, (x, y))
            d.text((x + 3, y + cell_h + 3), "+%.2f s" % k, font=small, fill=(230, 230, 230))
    S.save(dst, quality=90)
    print("SAVED", dst, S.size)

if __name__ == "__main__":
    # film_pair.py <before stills dir> <after stills dir> <out.jpg> <trial index> "<title>" t1,t2,... [x0,y0,x1,y1]
    # The stills are what pound_scripted.py's film option writes (Saved/Pound/Scripted/film_<run name>/).
    a = sys.argv[1:]
    assert len(a) >= 6, "usage: film_pair.py BEFORE_DIR AFTER_DIR OUT.jpg TRIAL TITLE t1,t2,... [crop x0,y0,x1,y1]"
    crop = tuple(int(v) for v in a[6].split(",")) if len(a) > 6 else None
    sheet(a[0], a[1], int(a[3]), tuple(float(v) for v in a[5].split(",")), a[2], a[4], cell_w=330, crop=crop)
