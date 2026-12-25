# 色觉模拟与辨识度测量. Machado, Oliveira & Fernandes (2009), DOI 10.1109/TVCG.2009.113.
# 以下是 severity=1.0 的线性 RGB 变换, 不可直接应用在 gamma 编码的 sRGB 字节上.
from functools import lru_cache
from colorlib import _gam, _lin, de2000

MATRICES = {
    'protanomaly': ((.152286, 1.052583, -.204868), (.114503, .786281, .099216), (-.003882, -.048116, 1.051998)),
    'deuteranomaly': ((.367322, .860646, -.227968), (.280085, .672501, .047413), (-.011820, .042940, .968881)),
    'tritanomaly': ((1.255528, -.076749, -.178779), (-.078411, .930809, .147602), (.004733, .691367, .303900)),
}
CVD_TARGET = 5.0
ANSI_PAIRS = [('Red', 'Green'), ('BrightRed', 'BrightGreen'), ('Blue', 'Magenta'), ('BrightBlue', 'BrightMagenta')]
DIFF_PAIR = ('diffEditor.insertedLineBackground', 'diffEditor.removedLineBackground')


@lru_cache(maxsize=8192)
def simulate(rgb, mode):
    linear = tuple(map(_lin, rgb))
    return tuple(_gam(min(1, max(0, sum(a * b for a, b in zip(row, linear))))) for row in MATRICES[mode])


def distances(a, b):
    return {mode: de2000(simulate(a, mode), simulate(b, mode)) for mode in MATRICES}


def separation(a, b):
    return min(de2000(a, b), *distances(a, b).values())
