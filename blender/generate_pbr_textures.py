#!/usr/bin/env python3
"""
Synthesizes seamless, tileable PBR texture maps (BaseColor, Roughness, Normal)
for Lucien & 拯 · 乾道湘江湾 232㎡ Blender & WebGL 3D architectural model.
"""
import os
import numpy as np
from PIL import Image, ImageFilter

OUT_DIR = "/Users/lucien/Desktop/vibecoding/xiangjiangwan-232/blender/textures"
os.makedirs(OUT_DIR, exist_ok=True)
rng = np.random.default_rng(20261215)


def fbm_seamless(size, octaves=5, base_freq=4, persistence=0.52, scale_x=1.0, scale_y=1.0):
    """Generates genuinely seamless periodic 2D fBm noise via Fourier synthesis."""
    ky = np.fft.fftfreq(size)[:, None] * size / scale_y
    kx = np.fft.fftfreq(size)[None, :] * size / scale_x
    k = np.hypot(kx, ky)
    k[0, 0] = 1.0
    amp = np.zeros((size, size), dtype=np.float64)
    for o in range(octaves):
        f_lo = base_freq * (2 ** o) * 0.6
        f_hi = base_freq * (2 ** o) * 1.6
        band = np.exp(-((k - (f_lo + f_hi) * 0.5) ** 2) / (2 * ((f_hi - f_lo) * 0.65) ** 2))
        amp += (persistence ** o) * band
    amp[0, 0] = 0.0
    phase = rng.uniform(0, 2 * np.pi, (size, size))
    spec = amp * (np.cos(phase) + 1j * np.sin(phase))
    field = np.real(np.fft.ifft2(spec))
    field = (field - field.min()) / max(1e-8, (field.max() - field.min()))
    return field


def height_to_normal(height, strength=2.0):
    """Converts [0,1] seamless heightfield to tangent-space OpenGL Normal Map RGB."""
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    nx = -dx
    ny = dy
    nz = np.ones_like(height)
    norm = np.sqrt(nx * nx + ny * ny + nz * nz)
    rgb = np.stack([(nx / norm) * 0.5 + 0.5, (ny / norm) * 0.5 + 0.5, (nz / norm) * 0.5 + 0.5], axis=-1)
    return (np.clip(rgb, 0, 1) * 255).astype(np.uint8)


def save_rgb(arr01, filename, quality=92):
    arr = (np.clip(arr01, 0, 1) * 255).astype(np.uint8)
    img = Image.fromarray(arr)
    path = os.path.join(OUT_DIR, filename)
    if filename.endswith(".png"):
        img.save(path, "PNG", optimize=True)
    else:
        img.save(path, "JPEG", quality=quality, optimize=True)
    print(f"Generated {filename} ({os.path.getsize(path)//1024} KB)")


def save_gray(arr01, filename, quality=90):
    arr = (np.clip(arr01, 0, 1) * 255).astype(np.uint8)
    rgb = np.stack([arr, arr, arr], axis=-1)
    img = Image.fromarray(rgb)
    path = os.path.join(OUT_DIR, filename)
    img.save(path, "JPEG", quality=quality, optimize=True)
    print(f"Generated {filename} ({os.path.getsize(path)//1024} KB)")


# 1. 乳白色无缝哑光柔光砖 (900x1800mm 大板柔光砖 = 1.8m x 1.8m per UV repeat)
# Velvety creamy milky-white (#F2EFE8 -> #E7E1D6) with natural limestone clouding + flush同色环氧微缝 + 0.36 satin sheen
S = 1024
cloud1 = fbm_seamless(S, octaves=5, base_freq=2, persistence=0.56)
cloud2 = fbm_seamless(S, octaves=4, base_freq=6, persistence=0.46)
vein_whisper = np.clip(1.0 - np.abs(np.sin((cloud1 * 1.8 + cloud2 * 0.7) * np.pi)) / 0.14, 0, 1) ** 2.2
mineral = np.clip(0.62 * cloud1 + 0.28 * cloud2 + 0.10 * vein_whisper, 0, 1)

base_c = np.array([0.954, 0.941, 0.916])  # Warm milky ivory
tint_c = np.array([0.892, 0.873, 0.840])  # Velvety warm cream mineral cloud
tile_albedo = tint_c[None, None, :] + (base_c - tint_c)[None, None, :] * mineral[:, :, None]

# Ultra-fine 1mm same-color flush epoxy micro-seam (900x1800mm staggered slabs: barely visible to the naked eye, catches subtle grazing sheen!)
seam_mask = np.zeros((S, S), dtype=np.float64)
for idx in [0, S // 2]:
    seam_mask[idx % S, :] = 1.0
for idx in [0]:
    seam_mask[:S // 2, idx] = np.maximum(seam_mask[:S // 2, idx], 1.0)
    seam_mask[S // 2:, (idx + S // 2) % S] = np.maximum(seam_mask[S // 2:, (idx + S // 2) % S], 1.0)

tile_albedo = tile_albedo * (1.0 - 0.025 * seam_mask[:, :, None])
# Authentic "哑光柔光砖" 35° soft-satin roughness: 0.33 - 0.44 across mineral cloud, 0.62 in flush matte epoxy micro-line
tile_rough = 0.33 + 0.11 * (1.0 - mineral) + 0.24 * seam_mask
tile_height = 0.5 + 0.05 * mineral - 0.10 * seam_mask

save_rgb(tile_albedo, "soft_matte_tile_albedo.jpg", quality=94)
save_gray(tile_rough, "soft_matte_tile_roughness.jpg")
Image.fromarray(height_to_normal(tile_height, strength=0.75)).save(os.path.join(OUT_DIR, "soft_matte_tile_normal.png"))

# 2. 北美深黑胡桃木 (Architectural Crown-Cut American Black Walnut Veneer — silky straight-cathedral vertical grain)
W = 1024
y_grid, x_grid = np.mgrid[0:W, 0:W] / float(W)
warp = fbm_seamless(W, octaves=4, base_freq=2, persistence=0.48, scale_x=0.6, scale_y=5.5)
fine_pores = fbm_seamless(W, octaves=4, base_freq=24, persistence=0.5, scale_x=0.25, scale_y=8.0)
rings = 0.5 + 0.5 * np.sin((x_grid * 10.0 + warp * 2.2) * 2 * np.pi)
rings = rings ** 1.4
grain = np.clip(0.60 * rings + 0.40 * fine_pores, 0, 1)

walnut_dark = np.array([0.130, 0.085, 0.060])   # Deep chocolate espresso
walnut_warm = np.array([0.285, 0.188, 0.128])   # Rich warm walnut heartwood
walnut_albedo = walnut_dark[None, None, :] + (walnut_warm - walnut_dark)[None, None, :] * grain[:, :, None]
walnut_rough = 0.35 + 0.13 * (1.0 - grain)
save_rgb(walnut_albedo, "black_walnut_albedo.jpg", quality=93)
save_gray(walnut_rough, "black_walnut_roughness.jpg")
Image.fromarray(height_to_normal(fine_pores, strength=0.65)).save(os.path.join(OUT_DIR, "black_walnut_normal.png"))

# 3. 卧室黑胡桃木宽板地板 (Wide-plank staggered walnut wood floor)
plank_albedo = walnut_albedo.copy()
plank_height = grain * 0.4
n_planks = 6
pw = W // n_planks
for p in range(n_planks):
    x0 = p * pw
    x1 = (p + 1) * pw if p < n_planks - 1 else W
    # Slight natural board-to-board tone variation
    tone = 0.90 + 0.20 * ((p * 37 % 11) / 10.0)
    shift = (p * 341) % W
    plank_albedo[:, x0:x1, :] = np.clip(np.roll(walnut_albedo[:, x0:x1, :], shift, axis=0) * tone, 0, 1)
    # Micro V-groove between planks
    for d in [-1, 0, 1]:
        col = (x0 + d) % W
        plank_albedo[:, col, :] *= 0.68 if d == 0 else 0.85
        plank_height[:, col] -= 0.35 if d == 0 else 0.15
    # Staggered cross joint
    yj = ((p * 2 + 1) * W // (2 * n_planks) + shift) % W
    for d in [-1, 0]:
        plank_albedo[(yj + d) % W, x0:x1, :] *= 0.72
        plank_height[(yj + d) % W, x0:x1] -= 0.28

plank_rough = 0.38 + 0.12 * (1.0 - grain)
save_rgb(plank_albedo, "walnut_floor_albedo.jpg", quality=92)
save_gray(plank_rough, "walnut_floor_roughness.jpg")
Image.fromarray(height_to_normal(plank_height, strength=1.8)).save(os.path.join(OUT_DIR, "walnut_floor_normal.png"))

# 4. 乳白色肌理艺术漆 (Hand-troweled milky-white limewash artistic plaster)
P = 1024
trowel1 = fbm_seamless(P, octaves=5, base_freq=4, persistence=0.58)
trowel2 = fbm_seamless(P, octaves=4, base_freq=14, persistence=0.48)
plaster_f = 0.68 * trowel1 + 0.32 * trowel2
p_hi = np.array([0.962, 0.949, 0.924])
p_lo = np.array([0.910, 0.892, 0.860])
plaster_albedo = p_lo[None, None, :] + (p_hi - p_lo)[None, None, :] * plaster_f[:, :, None]
plaster_rough = 0.72 + 0.16 * (1.0 - plaster_f)
save_rgb(plaster_albedo, "milky_plaster_albedo.jpg", quality=92)
save_gray(plaster_rough, "milky_plaster_roughness.jpg")
Image.fromarray(height_to_normal(plaster_f, strength=1.5)).save(os.path.join(OUT_DIR, "milky_plaster_normal.png"))

# 5. 宝格丽卡拉卡塔紫金花奢石 (Calacatta Viola bold Italian breccia slabs with sweeping burgundy-gold veins)
M = 1024
m_warp1 = fbm_seamless(M, octaves=5, base_freq=1, persistence=0.56)
m_warp2 = fbm_seamless(M, octaves=5, base_freq=2, persistence=0.50)
vein_field = np.abs(np.sin((m_warp1 * 2.1 + m_warp2 * 0.95) * np.pi))
vein_mask = np.clip(1.0 - (vein_field / 0.19), 0, 1) ** 1.85
gold_mask = np.clip(1.0 - (np.abs(vein_field - 0.15) / 0.065), 0, 1) ** 2.1

cream_clast = np.array([0.955, 0.942, 0.918])
warm_clast = np.array([0.905, 0.882, 0.848])
viola_vein = np.array([0.255, 0.145, 0.155])   # Deep burgundy-espresso vein
gold_vein = np.array([0.620, 0.485, 0.335])    # Warm antique gold mineral accent

calacatta = warm_clast[None, None, :] + (cream_clast - warm_clast)[None, None, :] * m_warp2[:, :, None]
calacatta = calacatta * (1.0 - 0.45 * gold_mask[:, :, None]) + gold_vein[None, None, :] * (0.45 * gold_mask[:, :, None])
calacatta = calacatta * (1.0 - 0.88 * vein_mask[:, :, None]) + viola_vein[None, None, :] * (0.88 * vein_mask[:, :, None])
calacatta_rough = 0.20 + 0.10 * vein_mask
save_rgb(calacatta, "calacatta_viola_albedo.jpg", quality=93)
save_gray(calacatta_rough, "calacatta_viola_roughness.jpg")

# 6. 黑金花奢石 (Nero Marquina / Black & Gold veined luxury marble)
n_warp1 = fbm_seamless(M, octaves=5, base_freq=3, persistence=0.55)
n_warp2 = fbm_seamless(M, octaves=5, base_freq=8, persistence=0.50)
n_vein1 = np.clip(1.0 - np.abs(np.sin((n_warp1 * 3.1 + n_warp2 * 0.9) * np.pi)) / 0.075, 0, 1) ** 2.2
n_vein2 = np.clip(1.0 - np.abs(np.cos((n_warp2 * 2.7 - n_warp1 * 1.2) * np.pi)) / 0.055, 0, 1) ** 2.5

nero_base = np.array([0.095, 0.092, 0.088]) + 0.03 * n_warp1[:, :, None]
white_vein = np.array([0.86, 0.83, 0.78])
amber_vein = np.array([0.66, 0.51, 0.34])
nero = nero_base * (1.0 - 0.75 * n_vein1[:, :, None]) + white_vein[None, None, :] * (0.75 * n_vein1[:, :, None])
nero = nero * (1.0 - 0.55 * n_vein2[:, :, None]) + amber_vein[None, None, :] * (0.55 * n_vein2[:, :, None])
nero_rough = 0.24 + 0.08 * (1.0 - n_warp1)
save_rgb(nero, "nero_marquina_albedo.jpg", quality=92)
save_gray(nero_rough, "nero_marquina_roughness.jpg")

# 7. 意式羊羔绒布艺 & 手工羊毛地毯 & 干邑马鞍真皮
B = 512
b_n1 = fbm_seamless(B, octaves=4, base_freq=22, persistence=0.6)
b_n2 = fbm_seamless(B, octaves=3, base_freq=44, persistence=0.55)
boucle_f = 0.55 * b_n1 + 0.45 * b_n2
boucle_col = np.array([0.915, 0.892, 0.852])[None, None, :] * (0.90 + 0.13 * boucle_f[:, :, None])
save_rgb(boucle_col, "cream_boucle_albedo.jpg")
Image.fromarray(height_to_normal(boucle_f, strength=2.6)).save(os.path.join(OUT_DIR, "cream_boucle_normal.png"))

yy, xx = np.mgrid[0:B, 0:B]
weave = 0.5 + 0.25 * np.sin(xx * 2 * np.pi / 8.0) + 0.25 * np.sin(yy * 2 * np.pi / 6.0)
rug_f = 0.5 * weave + 0.5 * fbm_seamless(B, octaves=4, base_freq=16, persistence=0.5)
rug_col = np.array([0.895, 0.870, 0.825])[None, None, :] * (0.91 + 0.11 * rug_f[:, :, None])
save_rgb(rug_col, "wool_rug_albedo.jpg")
Image.fromarray(height_to_normal(rug_f, strength=2.2)).save(os.path.join(OUT_DIR, "wool_rug_normal.png"))

l_f = fbm_seamless(B, octaves=5, base_freq=10, persistence=0.52)
leather_col = (np.array([0.545, 0.278, 0.165])[None, None, :]) * (0.88 + 0.20 * l_f[:, :, None])
leather_rough = 0.36 + 0.14 * (1.0 - l_f)
save_rgb(leather_col, "cognac_leather_albedo.jpg")
save_gray(leather_rough, "cognac_leather_roughness.jpg")

print("ALL PBR TEXTURES READY!")
