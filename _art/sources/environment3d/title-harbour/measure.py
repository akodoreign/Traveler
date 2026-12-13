"""Mean colour, saturation and lightness of fixed screen regions of title captures (colour tuning receipts)."""
import colorsys
import sys
import numpy as np
from PIL import Image
REG = {'water_r': (1080, 420, 1240, 520), 'water_mid': (880, 300, 1000, 380), 'city_l': (20, 250, 300, 380),
       'hills_top': (0, 20, 300, 120), 'roofs_bl': (20, 520, 300, 700)}
for f in sys.argv[1:]:
    a = np.asarray(Image.open(f).convert('RGB'), float)
    for nm, (x0, y0, x1, y1) in REG.items():
        px = a[y0:y1, x0:x1].reshape(-1, 3)
        sat = np.mean([colorsys.rgb_to_hls(*(q / 255))[2] for q in px[::7]])
        print(f[-20:], nm, px.mean(0).astype(int), 'pixel-sat %.2f light %.2f' % (sat, px.mean() / 255))
