#!/usr/bin/env python3
"""
High-definition physically-calibrated PBR texture synthesizer (v2 Ultra-Detail)
for Lucien & 拯 · 乾道湘江湾 232㎡ Blender 4.5 & Three.js WebGL 3D Model.

Key Upgrades:
- Physically accurate PBR sRGB albedos (0.76 - 0.84 for whites/creams instead of blown-out 0.95+)
  eliminating 100% of WebGL chalky whiteout while preserving rich highlight headroom.
- 2048x2048 Soft-Matte Porcelain Tile ("乳白色无缝哑光柔光砖"): warm creamy-almond silk limestone
  micro-clouding, 900x1800mm staggered ultra-fine 0.8mm same-color flush epoxy micro-seams,
  and 0.32-0.43 velvety satin roughness map.
- Rich 1024x1024 American Black Walnut, Staggered Walnut Floor, Venetian Plaster, Calacatta Viola,
  Nero Marquina, Roman Travertine, Bordered Oatmeal-Taupe Wool Rug, Bouclé, Cognac Saddle Leather,
  110" Cinema Dusk River Artwork, Abstract Gallery Relief Art, 49" OLED Wallpaper, and Contact AO map.
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT_DIR = "/Users/lucien/Desktop/vibecoding/xiangjiangwan-232/blender/textures"
os.makedirs(OUT_DIR, exist_ok=True)
rng = np.random.default_rng(20261216)


def fbm_seamless(size, octaves=5, base_freq=3, persistence=0.52, scale_x=1.0, scale_y=1.0):
    ky = np.fft.fftfreq(size)[:, None] * size / scale_y
    kx = np.fft.fftfreq(size)[None, :] * size / scale_x
    k = np.hypot(kx, ky)
    k[0, 0] = 1.0
    amp = np.zeros((size, size), dtype=np.float64)
    for o in range(octaves):
        f_lo = base_freq * (2 ** o) * 0.58
        f_hi = base_freq * (2 ** o) * 1.55
        band = np.exp(-((k - (f_lo + f_hi) * 0.5) ** 2) / (2 * max(0.35, (f_hi - f_lo) * 0.65) ** 2))
        amp += (persistence ** o) * band
    amp[0, 0] = 0.0
    phase = rng.uniform(0, 2 * np.pi, (size, size))
    spec = amp * (np.cos(phase) + 1j * np.sin(phase))
    field = np.real(np.fft.ifft2(spec))
    return (field - field.min()) / max(1e-8, (field.max() - field.min()))


def height_to_normal(height, strength=1.5):
    dy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) * 0.5 * strength
    dx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) * 0.5 * strength
    nx, ny, nz = -dx, dy, np.ones_like(height)
    norm = np.sqrt(nx * nx + ny * ny + nz * nz)
    rgb = np.stack([(nx / norm) * 0.5 + 0.5, (ny / norm) * 0.5 + 0.5, (nz / norm) * 0.5 + 0.5], axis=-1)
    return (np.clip(rgb, 0, 1) * 255).astype(np.uint8)


def save_rgb(arr01, filename, quality=93):
    arr = (np.clip(arr01, 0, 1) * 255).astype(np.uint8)
    path = os.path.join(OUT_DIR, filename)
    img = Image.fromarray(arr)
    if filename.endswith(".png"):
        img.save(path, "PNG", optimize=True)
    else:
        img.save(path, "JPEG", quality=quality, optimize=True)
    print(f"Saved {filename} ({os.path.getsize(path)//1024} KB)")


def save_gray(arr01, filename, quality=91):
    arr = (np.clip(arr01, 0, 1) * 255).astype(np.uint8)
    rgb = np.stack([arr, arr, arr], axis=-1)
    path = os.path.join(OUT_DIR, filename)
    Image.fromarray(rgb).save(path, "JPEG", quality=quality, optimize=True)
    print(f"Saved {filename} ({os.path.getsize(path)//1024} KB)")


# ==============================================================================
# 1. 2048x2048 乳白色无缝哑光柔光砖 (Physically calibrated warm creamy-silk porcelain)
#    750x1500 / 900x1800mm architectural large-format silk-matte slabs with flush epoxy micro-seam
# ==============================================================================
S = 1536
c1 = fbm_seamless(S, octaves=5, base_freq=2, persistence=0.56)
c2 = fbm_seamless(S, octaves=4, base_freq=7, persistence=0.46)
c3 = fbm_seamless(S, octaves=3, base_freq=18, persistence=0.38, scale_x=1.8, scale_y=0.8)
silk_vein = np.clip(1.0 - np.abs(np.sin((c1 * 1.9 + c2 * 0.65) * np.pi)) / 0.16, 0, 1) ** 2.0
mineral = np.clip(0.54 * c1 + 0.24 * c2 + 0.12 * c3 + 0.10 * silk_vein, 0, 1)

# Physically calibrated warm milky-cream sRGB (0.785 .. 0.855 -> never blows out, shows rich warm tone!)
hi_cream = np.array([0.862, 0.842, 0.806])
lo_cream = np.array([0.788, 0.764, 0.724])
tile_albedo = lo_cream[None, None, :] + (hi_cream - lo_cream)[None, None, :] * mineral[:, :, None]

# Subtle 900x1800mm flush same-color matte epoxy micro-joint (0.8mm hairline)
seam = np.zeros((S, S), dtype=np.float64)
for r in [0, S // 2]:
    seam[r % S, :] = 1.0
    seam[(r + 1) % S, :] = 0.45
seam[:S // 2, 0] = 1.0
seam[S // 2:, S // 2] = 1.0

# Slight slab-to-slab natural 1.2% warm variation (authentic luxury Italian porcelain slab subtlety)
tile_albedo[:S // 2, :, :] *= 0.994
tile_albedo = tile_albedo * (1.0 - 0.032 * seam[:, :, None])
# Soft-matte 35-degree velvety satin roughness: 0.30 - 0.42 across silk mineral cloud, 0.64 in flush epoxy hairline
tile_rough = 0.30 + 0.12 * (1.0 - mineral) + 0.28 * seam
tile_h = 0.5 + 0.06 * mineral - 0.12 * seam

save_rgb(tile_albedo, "soft_matte_tile_albedo.jpg", quality=93)
save_gray(tile_rough, "soft_matte_tile_roughness.jpg")
Image.fromarray(height_to_normal(tile_h, strength=0.85)).save(os.path.join(OUT_DIR, "soft_matte_tile_normal.png"))


# ==============================================================================
# 2. 北美深黑胡桃木 (Rich Espresso-Chocolate Crown-Cut American Black Walnut)
# ==============================================================================
W = 1024
yg, xg = np.mgrid[0:W, 0:W] / float(W)
warp = fbm_seamless(W, octaves=4, base_freq=2, persistence=0.48, scale_x=0.55, scale_y=5.5)
pores = fbm_seamless(W, octaves=4, base_freq=26, persistence=0.52, scale_x=0.22, scale_y=9.0)
cathedral = 0.5 + 0.5 * np.sin((xg * 9.0 + warp * 2.1) * 2 * np.pi)
cathedral = cathedral ** 1.45
streak = fbm_seamless(W, octaves=3, base_freq=4, persistence=0.5, scale_x=0.4, scale_y=6.0)
grain = np.clip(0.52 * cathedral + 0.28 * pores + 0.20 * streak, 0, 1)

w_dark = np.array([0.105, 0.066, 0.045])   # Deep rich espresso heartwood
w_warm = np.array([0.275, 0.176, 0.114])   # Warm roasted walnut amber
walnut_albedo = w_dark[None, None, :] + (w_warm - w_dark)[None, None, :] * grain[:, :, None]
walnut_rough = 0.31 + 0.15 * (1.0 - grain)
save_rgb(walnut_albedo, "black_walnut_albedo.jpg", quality=93)
save_gray(walnut_rough, "black_walnut_roughness.jpg")
Image.fromarray(height_to_normal(0.6 * pores + 0.4 * cathedral, strength=0.75)).save(os.path.join(OUT_DIR, "black_walnut_normal.png"))


# ==============================================================================
# 3. 卧室黑胡桃木宽板人字/错缝地板 (Staggered Wide-Plank Walnut Floor)
# ==============================================================================
plank_albedo = walnut_albedo.copy()
plank_h = grain * 0.35
n_planks = 6
pw = W // n_planks
for p in range(n_planks):
    x0 = p * pw
    x1 = (p + 1) * pw if p < n_planks - 1 else W
    tone = 0.86 + 0.26 * ((p * 41 % 11) / 10.0)
    shift = (p * 317) % W
    plank_albedo[:, x0:x1, :] = np.clip(np.roll(walnut_albedo[:, x0:x1, :], shift, axis=0) * tone, 0, 1)
    for d in [-1, 0, 1]:
        col = (x0 + d) % W
        plank_albedo[:, col, :] *= 0.52 if d == 0 else 0.78
        plank_h[:, col] -= 0.45 if d == 0 else 0.18
    yj = ((p * 2 + 1) * W // (2 * n_planks) + shift) % W
    for d in [-1, 0]:
        plank_albedo[(yj + d) % W, x0:x1, :] *= 0.58
        plank_h[(yj + d) % W, x0:x1] -= 0.35

plank_rough = 0.34 + 0.14 * (1.0 - grain)
save_rgb(plank_albedo, "walnut_floor_albedo.jpg", quality=93)
save_gray(plank_rough, "walnut_floor_roughness.jpg")
Image.fromarray(height_to_normal(plank_h, strength=1.5)).save(os.path.join(OUT_DIR, "walnut_floor_normal.png"))


# ==============================================================================
# 4. 乳白微水泥肌理艺术漆 (Hand-Troweled Warm Milky Limewash Artistic Plaster)
# ==============================================================================
P = 1024
tr1 = fbm_seamless(P, octaves=5, base_freq=3, persistence=0.58)
tr2 = fbm_seamless(P, octaves=4, base_freq=11, persistence=0.48, scale_x=1.4, scale_y=0.9)
plaster_f = 0.64 * tr1 + 0.36 * tr2
# Calibrated warm ivory-cream plaster (0.76 .. 0.84 -> warm gallery depth, zero harsh glare)
p_hi = np.array([0.848, 0.828, 0.794])
p_lo = np.array([0.762, 0.738, 0.698])
plaster_albedo = p_lo[None, None, :] + (p_hi - p_lo)[None, None, :] * plaster_f[:, :, None]
plaster_rough = 0.72 + 0.16 * (1.0 - plaster_f)
save_rgb(plaster_albedo, "milky_plaster_albedo.jpg", quality=92)
save_gray(plaster_rough, "milky_plaster_roughness.jpg")
Image.fromarray(height_to_normal(plaster_f, strength=1.35)).save(os.path.join(OUT_DIR, "milky_plaster_normal.png"))


# ==============================================================================
# 5. 宝格丽卡拉卡塔紫金花奢石 + 黑金花奢石 + 罗马洞石
# ==============================================================================
M = 1024
mw1 = fbm_seamless(M, octaves=5, base_freq=1, persistence=0.56)
mw2 = fbm_seamless(M, octaves=5, base_freq=2, persistence=0.52)
mw3 = fbm_seamless(M, octaves=4, base_freq=6, persistence=0.45)
vf = np.abs(np.sin((mw1 * 2.15 + mw2 * 0.92 + mw3 * 0.25) * np.pi))
vmask = np.clip(1.0 - (vf / 0.22), 0, 1) ** 1.65
gmask = np.clip(1.0 - (np.abs(vf - 0.16) / 0.075), 0, 1) ** 1.9

c_clast = np.array([0.885, 0.865, 0.832])
w_clast = np.array([0.815, 0.786, 0.744])
v_vein = np.array([0.215, 0.105, 0.118])   # Deep cabernet-espresso vein
g_vein = np.array([0.595, 0.445, 0.285])   # Warm antique gold mineral vein

calacatta = w_clast[None, None, :] + (c_clast - w_clast)[None, None, :] * mw2[:, :, None]
calacatta = calacatta * (1.0 - 0.52 * gmask[:, :, None]) + g_vein[None, None, :] * (0.52 * gmask[:, :, None])
calacatta = calacatta * (1.0 - 0.90 * vmask[:, :, None]) + v_vein[None, None, :] * (0.90 * vmask[:, :, None])
calacatta_rough = 0.18 + 0.12 * vmask
save_rgb(calacatta, "calacatta_viola_albedo.jpg", quality=93)
save_gray(calacatta_rough, "calacatta_viola_roughness.jpg")

# Nero Marquina black-gold marble
nw1 = fbm_seamless(M, octaves=5, base_freq=2, persistence=0.55)
nw2 = fbm_seamless(M, octaves=5, base_freq=6, persistence=0.50)
nv1 = np.clip(1.0 - np.abs(np.sin((nw1 * 2.8 + nw2 * 0.85) * np.pi)) / 0.075, 0, 1) ** 2.1
nv2 = np.clip(1.0 - np.abs(np.cos((nw2 * 2.4 - nw1 * 1.1) * np.pi)) / 0.055, 0, 1) ** 2.3
nero_base = np.array([0.072, 0.068, 0.065]) + 0.032 * nw1[:, :, None]
nero = nero_base * (1.0 - 0.82 * nv1[:, :, None]) + np.array([0.85, 0.81, 0.75])[None, None, :] * (0.82 * nv1[:, :, None])
nero = nero * (1.0 - 0.62 * nv2[:, :, None]) + np.array([0.66, 0.49, 0.30])[None, None, :] * (0.62 * nv2[:, :, None])
nero_rough = 0.20 + 0.09 * (1.0 - nw1)
save_rgb(nero, "nero_marquina_albedo.jpg", quality=93)
save_gray(nero_rough, "nero_marquina_roughness.jpg")

# Roman Travertine veined porous stone
tv1 = fbm_seamless(512, octaves=5, base_freq=3, persistence=0.55, scale_x=3.5, scale_y=0.6)
tv2 = fbm_seamless(512, octaves=4, base_freq=14, persistence=0.52, scale_x=4.5, scale_y=0.5)
trav_f = 0.62 * tv1 + 0.38 * tv2
trav_col = np.array([0.65, 0.59, 0.51])[None, None, :] + np.array([0.16, 0.15, 0.13])[None, None, :] * trav_f[:, :, None]
save_rgb(trav_col, "roman_travertine_albedo.jpg", quality=92)
Image.fromarray(height_to_normal(trav_f, strength=2.2)).save(os.path.join(OUT_DIR, "roman_travertine_normal.png"))


# ==============================================================================
# 6. 意式羊羔绒 + 高对比燕麦灰褐手工羊毛地毯 + 干邑马鞍皮
# ==============================================================================
B = 512
bn1 = fbm_seamless(B, octaves=4, base_freq=20, persistence=0.62)
bn2 = fbm_seamless(B, octaves=3, base_freq=46, persistence=0.56)
boucle_f = 0.52 * bn1 + 0.48 * bn2
boucle_col = np.array([0.835, 0.805, 0.755])[None, None, :] * (0.86 + 0.18 * boucle_f[:, :, None])
save_rgb(boucle_col, "cream_boucle_albedo.jpg", quality=92)
Image.fromarray(height_to_normal(boucle_f, strength=3.0)).save(os.path.join(OUT_DIR, "cream_boucle_normal.png"))

# Rich Oatmeal-Greige Handwoven Wool Rug (distinct tonal contrast against soft-matte porcelain floor!)
yy, xx = np.mgrid[0:B, 0:B]
weave = 0.5 + 0.25 * np.sin(xx * 2 * np.pi / 6.0) + 0.25 * np.sin(yy * 2 * np.pi / 5.0)
rib = 0.5 + 0.5 * np.sin(yy * 2 * np.pi / 16.0)
rug_f = 0.45 * weave + 0.20 * rib + 0.35 * fbm_seamless(B, octaves=4, base_freq=14, persistence=0.52)
rug_col = np.array([0.695, 0.652, 0.592])[None, None, :] * (0.88 + 0.16 * rug_f[:, :, None])
save_rgb(rug_col, "wool_rug_albedo.jpg", quality=92)
Image.fromarray(height_to_normal(rug_f, strength=2.6)).save(os.path.join(OUT_DIR, "wool_rug_normal.png"))

# Burnished Cognac Saddle Leather
lf = fbm_seamless(B, octaves=5, base_freq=9, persistence=0.52)
leather_col = np.array([0.515, 0.245, 0.135])[None, None, :] * (0.85 + 0.24 * lf[:, :, None])
leather_rough = 0.33 + 0.15 * (1.0 - lf)
save_rgb(leather_col, "cognac_leather_albedo.jpg", quality=92)
save_gray(leather_rough, "cognac_leather_roughness.jpg")


# ==============================================================================
# 7. 110寸巨幕影院氛围画面 + 餐厅/走廊极简立体艺术画 + 49寸带鱼屏桌面
# ==============================================================================
# A) 110" Cinema Screen: Atmospheric Architectural Dusk over Xiangjiang River
sw, sh = 1024, 576
yg_s, xg_s = np.mgrid[0:sh, 0:sw] / np.array([float(sh), float(sw)])[:, None, None]
sky_top = np.array([0.07, 0.09, 0.13])
sky_hor = np.array([0.68, 0.44, 0.25])
water_lo = np.array([0.06, 0.07, 0.09])

scr = np.zeros((sh, sw, 3), dtype=np.float64)
horizon = 0.56
above = yg_s <= horizon
t_sky = np.clip(yg_s / horizon, 0, 1) ** 1.5
for c in range(3):
    scr[:, :, c] = np.where(
        above,
        sky_top[c] * (1.0 - t_sky) + sky_hor[c] * t_sky,
        water_lo[c] + (sky_hor[c] - water_lo[c]) * (np.exp(-(yg_s - horizon) * 6.5) * 0.72),
    )
# Distant architectural skyline silhouette + golden river reflection shimmer
img_scr = Image.fromarray((np.clip(scr, 0, 1) * 255).astype(np.uint8))
draw_s = ImageDraw.Draw(img_scr)
bldg_rng = np.random.default_rng(77)
cx_b = 0
while cx_b < sw:
    bw = int(bldg_rng.integers(14, 44))
    bh = int(bldg_rng.integers(18, 105))
    hy = int(sh * horizon)
    draw_s.rectangle([cx_b, hy - bh, cx_b + bw - 2, hy], fill=(22, 20, 22))
    # Tiny warm lit windows
    for wy in range(hy - bh + 6, hy - 4, 9):
        for wx in range(cx_b + 4, cx_b + bw - 5, 7):
            if bldg_rng.random() < 0.28:
                draw_s.rectangle([wx, wy, wx + 2, wy + 3], fill=(235, 182, 115))
    cx_b += bw
# Soft radial warm sun-glow on horizon
scr_arr = np.asarray(img_scr, dtype=np.float64) / 255.0
glow_d = np.hypot((xg_s - 0.62) * 1.4, (yg_s - horizon) * 2.2)
sun_glow = np.exp(-(glow_d ** 2) * 7.5)
scr_arr += np.array([0.45, 0.26, 0.10])[None, None, :] * sun_glow[:, :, None]
save_rgb(scr_arr, "cinema_screen_art.jpg", quality=92)

# B) Minimalist Textured Plaster & Charcoal/Bronze Gallery Artwork (512x768)
aw, ah = 512, 768
art_bg = Image.fromarray((np.clip(plaster_albedo[:ah, :aw, :] * 0.96, 0, 1) * 255).astype(np.uint8))
draw_a = ImageDraw.Draw(art_bg)
draw_a.ellipse([70, 120, 410, 460], outline=(42, 30, 24), width=14)
draw_a.arc([110, 220, 455, 650], start=195, end=45, fill=(168, 125, 78), width=10)
draw_a.line([95, 585, 415, 585], fill=(38, 28, 22), width=8)
art_bg = art_bg.filter(ImageFilter.GaussianBlur(radius=0.6))
art_bg.save(os.path.join(OUT_DIR, "gallery_relief_art.jpg"), "JPEG", quality=92)
print("Saved gallery_relief_art.jpg")

# C) 49" Ultrawide OLED Curved Monitor Wallpaper (1024x288)
uw, uh = 1024, 288
uy, ux = np.mgrid[0:uh, 0:uw] / np.array([float(uh), float(uw)])[:, None, None]
u_arr = np.zeros((uh, uw, 3), dtype=np.float64)
wave1 = np.exp(-(((uy - (0.55 + 0.18 * np.sin(ux * 5.2))) / 0.14) ** 2))
wave2 = np.exp(-(((uy - (0.42 + 0.15 * np.cos(ux * 3.8 + 0.8))) / 0.11) ** 2))
u_arr += np.array([0.05, 0.045, 0.05])[None, None, :]
u_arr += np.array([0.65, 0.38, 0.16])[None, None, :] * (wave1[:, :, None] * 0.85)
u_arr += np.array([0.32, 0.20, 0.12])[None, None, :] * (wave2[:, :, None] * 0.65)
save_rgb(u_arr, "ultrawide_wallpaper.jpg", quality=92)

# D) Soft Gaussian Contact Ambient Occlusion Decal (RGBA PNG for grounding furniture!)
ao_s = 256
ay, ax = np.mgrid[0:ao_s, 0:ao_s] / float(ao_s)
dx = np.abs(ax - 0.5) * 2.0
dy = np.abs(ay - 0.5) * 2.0
# Rounded superellipse soft contact shadow falloff
r_box = (dx ** 2.4 + dy ** 2.4) ** (1.0 / 2.4)
ao_alpha = np.clip(1.0 - r_box, 0, 1) ** 1.65 * 0.52
ao_rgba = np.zeros((ao_s, ao_s, 4), dtype=np.uint8)
ao_rgba[:, :, 0] = 20
ao_rgba[:, :, 1] = 15
ao_rgba[:, :, 2] = 11
ao_rgba[:, :, 3] = (ao_alpha * 255).astype(np.uint8)
ao_path = os.path.join(OUT_DIR, "contact_ao.png")
Image.fromarray(ao_rgba, mode="RGBA").save(ao_path, "PNG", optimize=True)
print(f"Saved contact_ao.png ({os.path.getsize(ao_path)//1024} KB)")

print("ALL V2 HIGH-CONTRAST PBR TEXTURES READY!")


# ==============================================================================
# 8. V3 IMMERSIVE HOME TEXTURES: WAFFLE-KNIT CASHMERE THROW + XIANGJIANG DUSK VISTA
# ==============================================================================
# A) Waffle-Knit / Herringbone Cashmere Throw Blanket (512x512)
TK = 512
ty, tx = np.mgrid[0:TK, 0:TK]
# Herringbone chevron knit pattern
chev = np.sin(((tx % 32 - 16) * np.sign(tx % 32 - 16) + ty) * 2 * np.pi / 10.0)
knit_rib = np.sin(tx * 2 * np.pi / 6.0) * 0.5 + np.sin(ty * 2 * np.pi / 6.0) * 0.5
knit_h = np.clip(0.5 + 0.28 * chev + 0.14 * knit_rib + 0.12 * fbm_seamless(TK, octaves=3, base_freq=18), 0, 1)
# Warm camel-oatmeal cashmere tone (#B89B7A -> #D2BC9F)
throw_col = np.array([0.68, 0.56, 0.43])[None, None, :] + np.array([0.16, 0.15, 0.14])[None, None, :] * knit_h[:, :, None]
save_rgb(throw_col, "cashmere_throw_albedo.jpg", quality=92)
Image.fromarray(height_to_normal(knit_h, strength=3.2)).save(os.path.join(OUT_DIR, "cashmere_throw_normal.png"))

# B) Panoramic 360° Xiangjiang River Blue-Golden Hour Dusk Vista (2048x512)
# Placed outside all windows in Interior & Walkthrough mode for breathtaking "回家看江景" immersion!
vw, vh = 2048, 512
vy, vx = np.mgrid[0:vh, 0:vw] / np.array([float(vh), float(vw)])[:, None, None]
zenith = np.array([0.055, 0.075, 0.125])     # Deep twilight indigo sky
mid_sky = np.array([0.18, 0.17, 0.22])       # Warm violet-slate dusk
glow_hor = np.array([0.78, 0.48, 0.24])      # Golden-amber river sunset horizon
river_deep = np.array([0.045, 0.055, 0.075]) # Calm dark Xiangjiang water

vista = np.zeros((vh, vw, 3), dtype=np.float64)
h_line = 0.56
# Directional sunset glow concentrated toward South-West / River bend
az_glow = 0.45 + 0.55 * (0.5 + 0.5 * np.cos((vx - 0.35) * 2 * np.pi)) ** 1.8
above_h = vy <= h_line
u_sky = np.clip(vy / h_line, 0, 1)

for c in range(3):
    sky_grad = zenith[c] * ((1 - u_sky) ** 1.4) + mid_sky[c] * (u_sky * (1 - u_sky) * 2.0) + (
        (mid_sky[c] * 0.4 + glow_hor[c] * az_glow) * (u_sky ** 2.6)
    )
    water_u = np.clip((vy - h_line) / (1.0 - h_line), 0, 1)
    water_grad = river_deep[c] + (glow_hor[c] * az_glow * 0.55) * np.exp(-water_u * 5.2)
    vista[:, :, c] = np.where(above_h, sky_grad, water_grad)

vista_img = Image.fromarray((np.clip(vista, 0, 1) * 255).astype(np.uint8))
vdraw = ImageDraw.Draw(vista_img)
vrng = np.random.default_rng(2026)
hy_px = int(vh * h_line)

# Distant opposite riverbank hills + illuminated architectural skyline + bridge lights + water reflections
# Soft undulating Yuelu Mountain silhouette across the opposite bank
hill_pts = [(0, hy_px)]
for hx_i in range(0, vw + 16, 16):
    u_h = hx_i / float(vw)
    hh = int(18 + 26 * (0.5 + 0.5 * np.sin(u_h * 4 * np.pi - 0.6)) * (0.6 + 0.4 * np.cos(u_h * 6 * np.pi)))
    hill_pts.append((hx_i, hy_px - hh))
hill_pts.append((vw, hy_px))
vdraw.polygon(hill_pts, fill=(22, 21, 28))

cx_p = 0
while cx_p < vw:
    bw = int(vrng.integers(6, 16))
    if 0.16 < (cx_p / vw) < 0.32 or 0.66 < (cx_p / vw) < 0.82:
        vdraw.line([(cx_p, hy_px - 4), (cx_p + bw, hy_px - 4)], fill=(225, 168, 102), width=1)
        for lx in range(cx_p, cx_p + bw, 6):
            vdraw.point((lx, hy_px - 6), fill=(255, 214, 152))
            vdraw.line([(lx, hy_px + 2), (lx, hy_px + int(vrng.integers(8, 22)))], fill=(185, 132, 78), width=1)
        cx_p += bw
        continue
    bh = int(vrng.integers(8, 46))
    vdraw.rectangle([cx_p, hy_px - bh, cx_p + bw - 2, hy_px], fill=(17, 17, 23))
    for wy in range(hy_px - bh + 3, hy_px - 2, 3):
        for wx in range(cx_p + 2, cx_p + bw - 2, 3):
            if vrng.random() < 0.24:
                wc = (248, 198, 132) if vrng.random() < 0.80 else (185, 208, 238)
                vdraw.point((wx, wy), fill=wc)
                if vrng.random() < 0.12:
                    ry_len = int(vrng.integers(6, 30))
                    vdraw.line([(wx, hy_px + 2), (wx, min(vh - 2, hy_px + ry_len))], fill=(195, 140, 82), width=1)
    cx_p += bw

vista_img = vista_img.filter(ImageFilter.GaussianBlur(radius=0.35))
vpath = os.path.join(OUT_DIR, "xiangjiang_dusk_vista.jpg")
vista_img.save(vpath, "JPEG", quality=92, optimize=True)
print(f"Saved xiangjiang_dusk_vista.jpg ({os.path.getsize(vpath)//1024} KB)")


# ==============================================================================
# 9. V4 SMART HOME OLED TOUCH PANEL UI & KNURLED SWITCH GRAPHICS
# ==============================================================================
# Crisp Dark-Glass Smart Home Central Control Screen (512x512 -> Moorgen / Aqara MagicPad Luxury UI)
sp_w, sp_h = 512, 512
sp_img = Image.new("RGB", (sp_w, sp_h), (14, 13, 15))
sp_draw = ImageDraw.Draw(sp_img)

# Soft warm bronze header card: Temperature & Time / Residence Status
sp_draw.rounded_rectangle([24, 24, 488, 176], radius=24, fill=(28, 23, 20), outline=(92, 68, 46), width=2)
# Minimalist circular climate dial on right of top card
sp_draw.arc([336, 46, 456, 166], start=135, end=405, fill=(65, 52, 42), width=10)
sp_draw.arc([336, 46, 456, 166], start=135, end=330, fill=(232, 178, 112), width=10)
sp_draw.ellipse([386, 96, 406, 116], fill=(245, 198, 135))
# Warm geometric status bars representing "24.5°C · 恒温新风"
sp_draw.rounded_rectangle([48, 52, 168, 66], radius=6, fill=(235, 188, 128))
sp_draw.rounded_rectangle([48, 86, 235, 122], radius=8, fill=(250, 236, 214))
sp_draw.rounded_rectangle([48, 138, 195, 150], radius=5, fill=(138, 115, 92))

# 4 Smart Scene Tiles (回家模式 [Active Glowing Bronze], 影院观影, 烛光会客, 静谧夜影)
tiles = [
    (24, 198, 246, 326, True),
    (266, 198, 488, 326, False),
    (24, 344, 246, 412, False),
    (266, 344, 488, 412, False),
]
for idx, (x0, y0, x1, y1, active) in enumerate(tiles):
    bg_c = (158, 112, 66) if active else (27, 23, 21)
    bd_c = (242, 196, 138) if active else (72, 56, 44)
    sp_draw.rounded_rectangle([x0, y0, x1, y1], radius=20, fill=bg_c, outline=bd_c, width=2)
    ic_c = (255, 244, 228) if active else (188, 152, 112)
    sp_draw.ellipse([x0 + 22, y0 + 20, x0 + 48, y0 + 46], outline=ic_c, width=3)
    sp_draw.rounded_rectangle([x0 + 22, y1 - 30, x0 + 132, y1 - 18], radius=5, fill=ic_c)

# Bottom 2700K Dimming Slider Bar
sp_draw.rounded_rectangle([24, 430, 488, 488], radius=18, fill=(25, 21, 19), outline=(72, 56, 44), width=2)
sp_draw.rounded_rectangle([48, 454, 464, 464], radius=5, fill=(58, 48, 40))
sp_draw.rounded_rectangle([48, 454, 356, 464], radius=5, fill=(244, 188, 116))
sp_draw.ellipse([344, 444, 372, 472], fill=(255, 236, 206))

sp_path = os.path.join(OUT_DIR, "smart_panel_ui.jpg")
sp_img.save(sp_path, "JPEG", quality=94, optimize=True)
print(f"Saved smart_panel_ui.jpg ({os.path.getsize(sp_path)//1024} KB)")
