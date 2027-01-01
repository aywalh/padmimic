"""contact sheet: python sheet.py FOLDER OUT.png [columns] [cell width] [background]"""
import sys, glob, os
from PIL import Image, ImageDraw
d, out = sys.argv[1:3]; c = int(sys.argv[3]) if len(sys.argv) > 3 else 8; w = int(sys.argv[4]) if len(sys.argv) > 4 else 230; bg = sys.argv[5] if len(sys.argv) > 5 else '#16181c'
fs = sorted(glob.glob(d+'/*.png')); h = w*500//576; o = Image.new('RGB', (c*w, -(-len(fs)//c)*(h+14)), bg); q = ImageDraw.Draw(o)
for i, f in enumerate(fs): b = Image.open(f).convert('RGBA').resize((w, h), Image.LANCZOS); x, y = i % c*w, i//c*(h+14); o.paste(b, (x, y), b); q.text((x+6, y+h), os.path.basename(f)[:-4], fill='#9aa0aa')
o.save(out)
