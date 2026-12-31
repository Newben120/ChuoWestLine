"""Pictures for phones: the large ones once more in ASTC, which the graphics chip of a phone reads as it is, at a quarter to a tenth of the memory.
Written to public/astc with all smaller sizes; src/viewer/lean.js uses them instead of the .webp of the same name.
Run after a picture has changed: python tools/pack_astc.py [part of a name]   (pip install astc-encoder-py numpy pillow)"""
import json, os, sys, zlib
from concurrent.futures import ThreadPoolExecutor
import astc_encoder as astc
import numpy as np
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'public')
SETS = [f[:-5] for f in sorted(os.listdir(f'{ROOT}/sets')) if f.endswith('.webp')]
CARS = ['kumoha211-5046', 'moha210-5046', 'saha211-5003', 'kuha210-5315']
# name: (square of texels per block, colours for the eye, upside down as three.js loads it, more)
WORK = {
    **{f'sets/{n}': (5, True, False, {}) for n in SETS},
    'k20/interior/atlas': (5, True, False, {}), 'k20/interior/map': (5, True, False, {}), 'k20/interior/cab': (5, True, False, {}), 'k20/interior/seat': (6, False, False, {}),
    **{f'k20/interior/{c}_{k}': (8, False, False, {}) for c in CARS for k in ('lamp', 'day')},
    'trains/k20': (6, True, False, {}), 'trains/a4': (6, True, False, {}), 'trains/k20_far': (6, True, True, {}), 'trains/a4_far': (6, True, True, {}),
    'parts/signals': (5, True, False, {}), 'parts/ballast': (6, True, True, {}), 'parts/ballast_normal': (4, False, True, {}),
    'world/surfaces': (4, False, False, {'list': 'world/surfaces.json', 'key': 'sheets'}), 'world/soils': (6, True, False, {'list': 'world/soils.json', 'key': 'sheets'}),
    'parts/fronts_colour': (5, True, False, {'list': 'parts/fronts.json', 'key': 'fronts', 'alpha': 'parts/fronts_mask'}), 'parts/fronts_mask': (4, False, False, {'list': 'parts/fronts.json', 'key': 'fronts'}),
}


def smaller(a, w, h, srgb, cut):
    """Half the size, averaged as light."""
    c = a.astype(np.float32) / 255
    if srgb:
        c[..., :3] = c[..., :3] ** 2.2
    weigh = np.maximum(c[..., 3:4], 1e-3) if cut else np.ones_like(c[..., 3:4])
    c[..., :3] *= weigh
    f = lambda p: np.asarray(Image.fromarray(p, 'F').resize((w, h), Image.BOX))
    d = np.stack([f(np.ascontiguousarray(c[..., i])) for i in range(4)], -1)
    d[..., :3] /= f(np.ascontiguousarray(weigh[..., 0]))[..., None]
    d = np.clip(d, 0, 1)
    if srgb:
        d[..., :3] = d[..., :3] ** (1 / 2.2)
    return (d * 255 + 0.5).astype(np.uint8)


def encode(a, block, srgb):
    h, w = a.shape[:2]
    cfg = astc.ASTCConfig(astc.ASTCProfile.LDR_SRGB if srgb else astc.ASTCProfile.LDR, block, block, 1, 60)
    ctx = astc.ASTCContext(cfg)
    img = astc.ASTCImage(astc.ASTCType.U8, w, h, 1, np.ascontiguousarray(a).tobytes())
    data = ctx.compress(img, astc.ASTCSwizzle.from_str('RGBA'))
    if max(w, h) >= 512:
        back = astc.ASTCImage(astc.ASTCType.U8, w, h, 1)
        ctx.decompress(data, back, astc.ASTCSwizzle.from_str('RGBA'))
        d = np.frombuffer(back.data, np.uint8).reshape(h, w, 4).astype(np.float32)[..., :3] - a[..., :3]
        encode.worst = 10 * math_log10(255 ** 2 / max(1e-9, float((d[a[..., 3] > 8] ** 2).mean() if (a[..., 3] > 8).any() else 1e-9)))
    return data


def math_log10(v):
    import math
    return math.log10(v)


def one(name):
    block, srgb, flip, more = WORK[name]
    a = np.asarray(Image.open(f'{ROOT}/{name}.webp').convert('RGBA')).copy()
    if 'alpha' in more:
        a[..., 3] = np.asarray(Image.open(f'{ROOT}/{more["alpha"]}.webp').convert('RGBA'))[..., 0]
    if flip:
        a = a[::-1]
    depth = 0
    if 'list' in more:
        info = json.load(open(f'{ROOT}/{more["list"]}'))
        n, depth = info['size'], len(info[more['key']])
        a = np.stack([a[k // info['across'] * n:(k // info['across'] + 1) * n, k % info['across'] * n:(k % info['across'] + 1) * n] for k in range(depth)])
    else:
        a = a[None]
    cut = not depth and (a[..., 3] < 250).any()
    h, w = a.shape[1:3]
    size, out, sizes, worst = [w, h], [], [], []
    while True:
        level = b''.join(encode(x, block, srgb) for x in a)
        if max(w, h) >= 512:
            worst.append(encode.worst)
        out.append(level)
        sizes.append(len(level))
        if w == h == 1:
            break
        w, h = max(1, w // 2), max(1, h // 2)
        a = np.stack([smaller(x, w, h, srgb, cut) for x in a])
    raw = b''.join(out)
    packed = zlib.compress(raw, 9)
    path = f'{ROOT}/astc/{name.replace("/", "_")}.bin'
    open(path, 'wb').write(packed)
    print(f'{name}: {size} x{depth or 1} block {block}, {len(raw) / 2 ** 20:.1f} MB in memory, {len(packed) / 2 ** 20:.2f} MB file, {worst[0] if worst else 0:.1f} dB', flush=True)
    return {'size': size, 'depth': depth, 'block': block, 'levels': sizes}


if __name__ == '__main__':
    want = [n for n in WORK if len(sys.argv) < 2 or any(v in n for v in sys.argv[1:])]
    os.makedirs(f'{ROOT}/astc', exist_ok=True)
    index = f'{ROOT}/astc/index.json'
    old = json.load(open(index)) if os.path.exists(index) else {}
    for n in want:
        old[n] = one(n)
        json.dump({k: old[k] for k in WORK if k in old}, open(index, 'w'), separators=(',', ':'))
