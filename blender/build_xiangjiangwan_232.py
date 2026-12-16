#!/usr/bin/env python3
"""
Lucien & 拯 · 乾道湘江湾 232㎡ 全屋 1:1 设计师级高精 Blender 4.5 建模脚本 (v2 Ultra-Detail Edition)
Built for native Blender 4.5 LTS (Cycles Apple Metal) & High-Contrast Three.js WebGL glTF 2.0.

v2 Architectural & Sculptural Highlights:
1. 校准级物理 PBR 反射率：乳白色无缝哑光柔光砖 (1536px 2K 级微肌理 + 0.32~0.42 丝绒漫反射 + 同色微缝)，彻底杜绝泛白。
2. 全屋极简内嵌黑古铜暗藏踢脚线 (45mm 阴影收口) + 蛇形褶落地亚麻纱帘 + 护墙分缝与立体浮雕艺术挂画。
3. 真三维曲面家具：
   - 意式 Camaleonda 高精度连续余弦曲面拉扣羊羔绒模块沙发（真实凹陷拉扣孔+古铜扣环绑带+羊绒搭毯+胡桃木边几台灯画册）
   - 东南圆弧窗休闲角：三段热弯胡桃木曲壳干邑真皮单椅 + 曲木脚踏 + 黑金花边几 + 黄铜钓鱼落地灯
   - 餐厨区：1.8m 紫金花反斜切薄边圆桌（完整西餐具/烟熏高脚杯/花器）+ 6 把蒸汽热弯弧形扶手胡桃木真皮餐椅；
     紫金花瀑布边岛台 + 3 把弧背高脚吧台椅 + 铸铁珐琅锅/黑金花水槽/意式咖啡机 + 阳台 B 茶色玻璃发光酒柜（内置红酒瓶与挂杯）
   - 西墙 110 寸巨幕背景墙：湘江暮色艺术画面 + 罗马洞石/艺术漆 360° 悬浮发光背板 + 3D 半圆胡桃木格栅塔 + 茶色玻璃藏品柜
   - 真实植物叶片建模（彻底取代球体树）：多曲率渐变橄榄树枝干 + 160+ 片独立三维柳叶橄榄叶簇 + 阔叶天堂鸟盆栽 + 洞石竖纹花器
   - 镂空薄边独立椭圆形人造石浴缸（带内腔水体与胡桃木浴缸架）+ 下沉式双台盆 + 步入式雨淋花洒与壁龛
   - 专业无主灯吊顶系统：预埋无边框黑色磁吸轨道灯 + 深防眩黑杯射灯 + 中央空调极简加长风口 + 2700K 弧形灯带 + 4K 投影仪 + Bose 950
   - 软阴影接触式 AO 贴花层 (Contact AO Pads)，令每件独立家具稳稳锚定在哑光柔光砖与胡桃木地面上。
"""

import os
import sys
import math
import random
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix

PROJECT_DIR = "/Users/lucien/Desktop/vibecoding/xiangjiangwan-232"
TEX_DIR = os.path.join(PROJECT_DIR, "blender", "textures")
BLEND_OUT = os.path.join(PROJECT_DIR, "blender", "乾道湘江湾_232平_全屋精细模型.blend")
GLB_OUT = os.path.join(PROJECT_DIR, "public", "assets", "xiangjiangwan_232.glb")
RENDER_DIR = os.path.join(PROJECT_DIR, "blender", "renders")
os.makedirs(RENDER_DIR, exist_ok=True)
os.makedirs(os.path.dirname(GLB_OUT), exist_ok=True)

WALL_H = 2.85


# ==============================================================================
# 1. SCENE RESET & COLLECTIONS
# ==============================================================================
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'
    sc.unit_settings.scale_length = 1.0
    return sc


scene = reset_scene()

COLLECTIONS = {}
for cname in [
    "01_Floors_Slabs",
    "02_Walls_Architecture",
    "03_Windows_Doors_Glass",
    "04_Millwork_Walnut_Stone",
    "05_Furniture_Soft_Decor",
    "06_Greenery_Plants",
    "07_Ceilings_LED_AV",
    "08_Cameras_Lights",
]:
    col = bpy.data.collections.new(cname)
    scene.collection.children.link(col)
    COLLECTIONS[cname] = col


def link_obj(obj, col_key):
    col = COLLECTIONS[col_key]
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    return obj


# ==============================================================================
# 2. PHYSICALLY-CALIBRATED PBR MATERIALS
# ==============================================================================
LOADED_IMAGES = {}


def load_tex(filename, non_color=False):
    key = (filename, non_color)
    if key in LOADED_IMAGES:
        return LOADED_IMAGES[key]
    path = os.path.join(TEX_DIR, filename)
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = 'Non-Color' if non_color else 'sRGB'
    LOADED_IMAGES[key] = img
    return img


def set_bsdf(bsdf, candidates, val):
    for name in candidates:
        if name in bsdf.inputs:
            bsdf.inputs[name].default_value = val
            return bsdf.inputs[name]
    return None


def make_pbr_mat(
    name,
    base_color=(0.82, 0.80, 0.76, 1.0),
    roughness=0.5,
    metallic=0.0,
    albedo_tex=None,
    rough_tex=None,
    normal_tex=None,
    normal_strength=1.0,
    coat_weight=0.0,
    coat_roughness=0.3,
    specular_level=0.5,
    alpha=1.0,
    alpha_tex=False,
    transmission=0.0,
    emission_color=None,
    emission_tex=None,
    emission_strength=0.0,
    double_sided=True,
):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = not double_sided

    if alpha < 0.999 or alpha_tex:
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = 'BLENDED'
        if hasattr(mat, "blend_method"):
            mat.blend_method = 'BLEND'
    else:
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = 'DITHERED'

    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (440, 0)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (90, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    set_bsdf(bsdf, ["Base Color"], base_color)
    set_bsdf(bsdf, ["Roughness"], roughness)
    set_bsdf(bsdf, ["Metallic"], metallic)
    set_bsdf(bsdf, ["Specular IOR Level", "Specular"], specular_level)
    set_bsdf(bsdf, ["Coat Weight", "Clearcoat"], coat_weight)
    set_bsdf(bsdf, ["Coat Roughness", "Clearcoat Roughness"], coat_roughness)
    set_bsdf(bsdf, ["Alpha"], alpha)
    if transmission > 0.0:
        set_bsdf(bsdf, ["Transmission Weight", "Transmission"], transmission)

    if emission_color is not None and emission_strength > 0.0:
        set_bsdf(bsdf, ["Emission Color", "Emission"], (*emission_color[:3], 1.0))
        set_bsdf(bsdf, ["Emission Strength"], emission_strength)

    if albedo_tex:
        tex_node = nt.nodes.new("ShaderNodeTexImage")
        tex_node.location = (-360, 220)
        tex_node.image = load_tex(albedo_tex, non_color=False)
        nt.links.new(tex_node.outputs["Color"], bsdf.inputs["Base Color"])
        if alpha_tex:
            nt.links.new(tex_node.outputs["Alpha"], bsdf.inputs["Alpha"])
        if emission_tex == albedo_tex and emission_strength > 0.0:
            em_in = bsdf.inputs.get("Emission Color") or bsdf.inputs.get("Emission")
            if em_in:
                nt.links.new(tex_node.outputs["Color"], em_in)
            set_bsdf(bsdf, ["Emission Strength"], emission_strength)

    if rough_tex:
        r_node = nt.nodes.new("ShaderNodeTexImage")
        r_node.location = (-360, -40)
        r_node.image = load_tex(rough_tex, non_color=True)
        nt.links.new(r_node.outputs["Color"], bsdf.inputs["Roughness"])

    if normal_tex:
        n_tex = nt.nodes.new("ShaderNodeTexImage")
        n_tex.location = (-560, -300)
        n_tex.image = load_tex(normal_tex, non_color=True)
        n_map = nt.nodes.new("ShaderNodeNormalMap")
        n_map.location = (-240, -300)
        n_map.inputs["Strength"].default_value = normal_strength
        nt.links.new(n_tex.outputs["Color"], n_map.inputs["Color"])
        nt.links.new(n_map.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


MATS = {
    # 1) 公区乳白色无缝哑光柔光砖（物理校准温润奶杏象牙色 + 0.34 丝绒微釉漫反射）
    "soft_matte_tile": make_pbr_mat(
        "Mat_SoftMattePorcelain_Tile",
        albedo_tex="soft_matte_tile_albedo.jpg",
        rough_tex="soft_matte_tile_roughness.jpg",
        normal_tex="soft_matte_tile_normal.png",
        normal_strength=0.26,
        roughness=0.35,
        specular_level=0.56,
        coat_weight=0.16,
        coat_roughness=0.32,
    ),
    # 2) 卧室北美深黑胡桃木错缝宽板木地板
    "walnut_floor": make_pbr_mat(
        "Mat_BlackWalnut_WidePlankFloor",
        albedo_tex="walnut_floor_albedo.jpg",
        rough_tex="walnut_floor_roughness.jpg",
        normal_tex="walnut_floor_normal.png",
        normal_strength=0.38,
        roughness=0.38,
        coat_weight=0.08,
        coat_roughness=0.36,
    ),
    # 3) 北美深黑胡桃木定制护墙/格栅/曲木家具
    "black_walnut": make_pbr_mat(
        "Mat_AmericanBlackWalnut",
        albedo_tex="black_walnut_albedo.jpg",
        rough_tex="black_walnut_roughness.jpg",
        normal_tex="black_walnut_normal.png",
        normal_strength=0.22,
        roughness=0.35,
        coat_weight=0.10,
        coat_roughness=0.34,
    ),
    # 4) 乳白色微水泥肌理艺术漆
    "milky_plaster": make_pbr_mat(
        "Mat_MilkyArtisticPlaster",
        albedo_tex="milky_plaster_albedo.jpg",
        rough_tex="milky_plaster_roughness.jpg",
        normal_tex="milky_plaster_normal.png",
        normal_strength=0.32,
        roughness=0.78,
        specular_level=0.26,
    ),
    # 5) 墙体顶截面深胡桃木建筑剖面封边 (开顶鸟瞰时如精装建筑模型般立体锐利!)
    "wall_cap": make_pbr_mat(
        "Mat_WallSectionCap",
        base_color=(0.15, 0.11, 0.09, 1.0),
        roughness=0.55,
    ),
    # 6) 三卫暖灰白微水泥防滑石材
    "bath_microcement": make_pbr_mat(
        "Mat_WarmMicrocement_Bath",
        base_color=(0.74, 0.71, 0.67, 1.0),
        normal_tex="milky_plaster_normal.png",
        normal_strength=0.40,
        roughness=0.54,
    ),
    # 7) 宝格丽卡拉卡塔紫金花奢石
    "calacatta_viola": make_pbr_mat(
        "Mat_CalacattaViola_Marble",
        albedo_tex="calacatta_viola_albedo.jpg",
        rough_tex="calacatta_viola_roughness.jpg",
        roughness=0.20,
        coat_weight=0.22,
        coat_roughness=0.16,
    ),
    # 8) 黑金花奢石
    "nero_marquina": make_pbr_mat(
        "Mat_NeroMarquina_Marble",
        albedo_tex="nero_marquina_albedo.jpg",
        rough_tex="nero_marquina_roughness.jpg",
        roughness=0.20,
        coat_weight=0.20,
        coat_roughness=0.18,
    ),
    # 9) 罗马银灰奶油洞石 (Roman Travertine)
    "travertine": make_pbr_mat(
        "Mat_RomanTravertine",
        albedo_tex="roman_travertine_albedo.jpg",
        normal_tex="roman_travertine_normal.png",
        normal_strength=0.75,
        roughness=0.66,
    ),
    # 10) 意式奶油羊羔绒 (Cream Bouclé)
    "cream_boucle": make_pbr_mat(
        "Mat_ItalianCreamBoucle",
        albedo_tex="cream_boucle_albedo.jpg",
        normal_tex="cream_boucle_normal.png",
        normal_strength=1.25,
        roughness=0.88,
        specular_level=0.16,
    ),
    # 11) 燕麦灰褐手工高密编织羊毛地毯（与柔光砖形成丰富层次对比！）
    "wool_rug": make_pbr_mat(
        "Mat_HandwovenWoolRug",
        albedo_tex="wool_rug_albedo.jpg",
        normal_tex="wool_rug_normal.png",
        normal_strength=1.15,
        roughness=0.92,
        specular_level=0.12,
    ),
    "rug_border": make_pbr_mat(
        "Mat_WoolRugDarkBorder",
        base_color=(0.38, 0.33, 0.28, 1.0),
        normal_tex="wool_rug_normal.png",
        normal_strength=0.9,
        roughness=0.90,
    ),
    # 12) 干邑色马鞍真皮
    "cognac_leather": make_pbr_mat(
        "Mat_CognacSaddleLeather",
        albedo_tex="cognac_leather_albedo.jpg",
        rough_tex="cognac_leather_roughness.jpg",
        roughness=0.34,
        coat_weight=0.06,
    ),
    # 13) 织物/床品/蛇形纱帘
    "ivory_linen": make_pbr_mat(
        "Mat_IvorySoftLinen",
        base_color=(0.84, 0.81, 0.76, 1.0),
        normal_tex="cream_boucle_normal.png",
        normal_strength=0.45,
        roughness=0.84,
    ),
    "taupe_cashmere": make_pbr_mat(
        "Mat_WarmTaupeCashmere",
        base_color=(0.44, 0.37, 0.32, 1.0),
        normal_tex="cream_boucle_normal.png",
        normal_strength=0.65,
        roughness=0.86,
    ),
    "sheer_curtain": make_pbr_mat(
        "Mat_SheerLinenCurtain",
        base_color=(0.88, 0.85, 0.80, 1.0),
        roughness=0.78,
        alpha=0.58,
    ),
    # 14) 哑光肤感暖白橱柜烤漆
    "matte_cream_lacquer": make_pbr_mat(
        "Mat_MatteCreamLacquer",
        base_color=(0.82, 0.79, 0.74, 1.0),
        roughness=0.32,
        specular_level=0.48,
    ),
    # 15) 拉丝古铜五金/灯具/嵌条 & 极窄黑古铜踢脚线/磁吸轨道
    "antique_bronze": make_pbr_mat(
        "Mat_BrushedAntiqueBronze",
        base_color=(0.66, 0.49, 0.31, 1.0),
        metallic=0.90,
        roughness=0.27,
    ),
    "dark_bronze_frame": make_pbr_mat(
        "Mat_SlimDarkBronzeFrame",
        base_color=(0.09, 0.075, 0.065, 1.0),
        metallic=0.82,
        roughness=0.32,
    ),
    # 16) 110寸抗光幕布（湘江暮色江景艺术画面）+ 极简浮雕挂画 + 49寸带鱼屏壁纸
    "alr_screen": make_pbr_mat(
        "Mat_110Inch_ALR_CinemaArt",
        albedo_tex="cinema_screen_art.jpg",
        emission_tex="cinema_screen_art.jpg",
        emission_strength=0.72,
        roughness=0.28,
    ),
    "gallery_art": make_pbr_mat(
        "Mat_GalleryReliefArt",
        albedo_tex="gallery_relief_art.jpg",
        normal_tex="milky_plaster_normal.png",
        normal_strength=0.65,
        roughness=0.68,
    ),
    "monitor_screen": make_pbr_mat(
        "Mat_49UltrawideOLED",
        albedo_tex="ultrawide_wallpaper.jpg",
        emission_tex="ultrawide_wallpaper.jpg",
        emission_strength=1.25,
        roughness=0.14,
    ),
    # 17) 建筑超白微蓝江景玻璃 & 茶色烟熏玻璃 & 浴缸温润水体 & 银镜
    "river_glass": make_pbr_mat(
        "Mat_ArchitecturalRiverGlass",
        base_color=(0.68, 0.78, 0.82, 1.0),
        metallic=0.08,
        roughness=0.05,
        alpha=0.18,
        transmission=0.85,
        specular_level=0.95,
    ),
    "smoked_glass": make_pbr_mat(
        "Mat_TintedSmokedGlass",
        base_color=(0.18, 0.13, 0.10, 1.0),
        metallic=0.15,
        roughness=0.07,
        alpha=0.38,
        transmission=0.62,
    ),
    "spa_water": make_pbr_mat(
        "Mat_SpaBathWater",
        base_color=(0.72, 0.85, 0.84, 1.0),
        roughness=0.04,
        alpha=0.45,
        transmission=0.80,
    ),
    "wine_bottle": make_pbr_mat(
        "Mat_DarkWineBottleGlass",
        base_color=(0.08, 0.16, 0.09, 1.0),
        roughness=0.08,
        specular_level=0.9,
    ),
    "mirror": make_pbr_mat(
        "Mat_SilverMirror",
        base_color=(0.94, 0.95, 0.96, 1.0),
        metallic=0.98,
        roughness=0.03,
    ),
    # 18) 哑光人造石洁具 & 黑色电器玻璃
    "matte_ceramic": make_pbr_mat(
        "Mat_MatteWhiteStoneware",
        base_color=(0.88, 0.86, 0.83, 1.0),
        roughness=0.24,
    ),
    "appliance_black_glass": make_pbr_mat(
        "Mat_ApplianceBlackGlass",
        base_color=(0.035, 0.035, 0.04, 1.0),
        metallic=0.25,
        roughness=0.10,
    ),
    # 19) 2700K 无主灯暖光灯带 / 雪花石膏发光灯体 / 3D 琥珀火焰
    "led_2700k": make_pbr_mat(
        "Mat_LED_Warm2700K",
        base_color=(1.0, 0.87, 0.68, 1.0),
        roughness=0.18,
        emission_color=(1.0, 0.80, 0.50),
        emission_strength=5.2,
    ),
    "alabaster_glow": make_pbr_mat(
        "Mat_AlabasterSconceGlow",
        base_color=(0.98, 0.90, 0.76, 1.0),
        roughness=0.32,
        emission_color=(1.0, 0.82, 0.54),
        emission_strength=3.6,
    ),
    "fireplace_flame": make_pbr_mat(
        "Mat_3DFireplaceFlame",
        base_color=(1.0, 0.48, 0.10, 1.0),
        roughness=0.15,
        alpha=0.86,
        emission_color=(1.0, 0.45, 0.08),
        emission_strength=8.5,
    ),
    # 20) 真实植物树皮与双色立体叶片
    "olive_trunk": make_pbr_mat(
        "Mat_OliveTreeTrunk",
        base_color=(0.22, 0.17, 0.13, 1.0),
        normal_tex="black_walnut_normal.png",
        normal_strength=0.85,
        roughness=0.84,
    ),
    "olive_leaf": make_pbr_mat(
        "Mat_OliveLeafDeep",
        base_color=(0.20, 0.29, 0.18, 1.0),
        roughness=0.48,
        coat_weight=0.08,
    ),
    "olive_leaf_sage": make_pbr_mat(
        "Mat_OliveLeafSage",
        base_color=(0.33, 0.42, 0.29, 1.0),
        roughness=0.52,
    ),
    "tropical_leaf": make_pbr_mat(
        "Mat_StrelitziaBroadLeaf",
        base_color=(0.14, 0.26, 0.15, 1.0),
        roughness=0.36,
        coat_weight=0.16,
    ),
    # 21) 软阴影接触式环境光遮蔽层 (Contact AO Grounding Pad)
    "contact_ao": make_pbr_mat(
        "Mat_ContactShadowAO",
        albedo_tex="contact_ao.png",
        alpha_tex=True,
        roughness=1.0,
        specular_level=0.0,
    ),
    # 22) V3 人字纹羊绒针织毛毯 + 窗外湘江暮色全景环幕 + 和纸灯笼 + 琥珀香薰瓶 + 烛火
    "cashmere_throw": make_pbr_mat(
        "Mat_HerringboneCashmereThrow",
        albedo_tex="cashmere_throw_albedo.jpg",
        normal_tex="cashmere_throw_normal.png",
        normal_strength=1.55,
        roughness=0.88,
        specular_level=0.14,
    ),
    "dusk_vista": make_pbr_mat(
        "Mat_XiangjiangDuskVista",
        albedo_tex="xiangjiang_dusk_vista.jpg",
        emission_tex="xiangjiang_dusk_vista.jpg",
        emission_strength=1.18,
        roughness=0.95,
        specular_level=0.0,
    ),
    "akari_paper": make_pbr_mat(
        "Mat_AkariWashiPaperGlow",
        base_color=(0.98, 0.89, 0.72, 1.0),
        normal_tex="cream_boucle_normal.png",
        normal_strength=0.35,
        roughness=0.74,
        emission_color=(1.0, 0.78, 0.44),
        emission_strength=2.9,
    ),
    "amber_glass": make_pbr_mat(
        "Mat_AmberApothecaryGlass",
        base_color=(0.48, 0.22, 0.07, 1.0),
        roughness=0.10,
        alpha=0.68,
        transmission=0.65,
    ),
    "warm_candle": make_pbr_mat(
        "Mat_CandleFlame2200K",
        base_color=(1.0, 0.72, 0.28, 1.0),
        roughness=0.1,
        emission_color=(1.0, 0.58, 0.16),
        emission_strength=10.5,
    ),
    "smart_screen": make_pbr_mat(
        "Mat_SmartHomeOLED_Panel",
        albedo_tex="smart_panel_ui.jpg",
        emission_tex="smart_panel_ui.jpg",
        emission_strength=1.50,
        roughness=0.10,
        coat_weight=0.35,
        coat_roughness=0.08,
    ),
}


# ==============================================================================
# 3. HIGH-PRECISION GEOMETRY & UV GENERATORS
# ==============================================================================
def apply_world_box_uv(obj, uv_scale=1.0):
    mesh = obj.data
    if not mesh.uv_layers:
        mesh.uv_layers.new(name="UVMap")
    uv_layer = mesh.uv_layers.active.data
    mw = obj.matrix_world
    n_mat = mw.to_3x3().inverted_safe().transposed()

    for poly in mesh.polygons:
        wn = (n_mat @ poly.normal).normalized()
        ax, ay, az = abs(wn.x), abs(wn.y), abs(wn.z)
        for loop_idx in poly.loop_indices:
            v = mw @ mesh.vertices[mesh.loops[loop_idx].vertex_index].co
            if az >= ax and az >= ay:
                u, w = v.x / uv_scale, v.y / uv_scale
            elif ax >= ay and ax >= az:
                u, w = v.y / uv_scale, v.z / uv_scale
            else:
                u, w = v.x / uv_scale, v.z / uv_scale
            uv_layer[loop_idx].uv = (u, w)


def assign_mat(obj, mat_key, uv_scale=1.5, skip_uv=False):
    mat = MATS[mat_key] if isinstance(mat_key, str) else mat_key
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
    if not skip_uv:
        apply_world_box_uv(obj, uv_scale=uv_scale)
    return obj


def make_planar_quad(name, x0, x1, y0, y1, z, mat_key, col_key):
    """Creates a 0..1 fitted UV planar quad (e.g. for Contact AO shadow decals!)."""
    bm = bmesh.new()
    v0 = bm.verts.new((x0, y0, z))
    v1 = bm.verts.new((x1, y0, z))
    v2 = bm.verts.new((x1, y1, z))
    v3 = bm.verts.new((x0, y1, z))
    f = bm.faces.new([v0, v1, v2, v3])
    uv_lay = bm.loops.layers.uv.new("UVMap")
    uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
    for loop, uv in zip(f.loops, uvs):
        loop[uv_lay].uv = uv
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col_key)
    assign_mat(obj, mat_key, skip_uv=True)
    return obj


def make_contact_ao(name, x0, x1, y0, y1, pad=0.14, z=0.0032):
    return make_planar_quad(f"AO_{name}", x0 - pad, x1 + pad, y0 - pad, y1 + pad, z, "contact_ao", "01_Floors_Slabs")


def make_fitted_vertical_panel(name, p1, p2, z0, z1, mat_key, col_key):
    """Creates a vertical quad from p1=(x1,y1) -> p2=(x2,y2), z0..z1 with exact 0..1 fitted UVs (for Screens & Artwork!)."""
    bm = bmesh.new()
    v0 = bm.verts.new((p1[0], p1[1], z0))
    v1 = bm.verts.new((p2[0], p2[1], z0))
    v2 = bm.verts.new((p2[0], p2[1], z1))
    v3 = bm.verts.new((p1[0], p1[1], z1))
    f = bm.faces.new([v0, v1, v2, v3])
    uv_lay = bm.loops.layers.uv.new("UVMap")
    for loop, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
        loop[uv_lay].uv = uv
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col_key)
    assign_mat(obj, mat_key, skip_uv=True)
    return obj


def make_box(name, x0, x1, y0, y1, z0, z1, mat_key, col_key, uv_scale=1.5, bevel=0.0, segs=3):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = (x1 - x0), (y1 - y0), (z1 - z0)
    cx, cy, cz = (x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=min(bevel, min(abs(sx), abs(sy), abs(sz)) * 0.34),
            segments=segs,
            affect='EDGES',
        )
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    if bevel > 0.0:
        for p in mesh.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (cx, cy, cz)
    link_obj(obj, col_key)
    bpy.context.view_layer.update()
    assign_mat(obj, mat_key, uv_scale=uv_scale)
    return obj


def make_extruded_poly(name, pts_2d, z0, z1, mat_key, col_key, uv_scale=1.8):
    bm = bmesh.new()
    b_verts = [bm.verts.new((x, y, z0)) for (x, y) in pts_2d]
    bottom_face = bm.faces.new(b_verts)
    bm.faces.ensure_lookup_table()
    res = bmesh.ops.extrude_face_region(bm, geom=[bottom_face])
    top_verts = [e for e in res["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, vec=(0.0, 0.0, z1 - z0), verts=top_verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col_key)
    bpy.context.view_layer.update()
    assign_mat(obj, mat_key, uv_scale=uv_scale)
    return obj


def make_cylinder(name, center, radius, height, mat_key, col_key, segments=40, uv_scale=1.2, bevel=0.006, rot_euler=(0, 0, 0), r2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius,
        radius2=radius if r2 is None else r2,
        depth=height,
    )
    if bevel > 0.0:
        cap_edges = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-4]
        bmesh.ops.bevel(bm, geom=cap_edges, offset=min(bevel, height * 0.3, radius * 0.25), segments=2, affect='EDGES')
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = center
    obj.rotation_euler = rot_euler
    link_obj(obj, col_key)
    bpy.context.view_layer.update()
    assign_mat(obj, mat_key, uv_scale=uv_scale)
    return obj


def make_curved_tube(name, points_r, mat_key, col_key, radial_segs=12, cap_ends=True, uv_scale=0.8):
    """
    Sweeps a smooth 3D tube through [(x, y, z, radius), ...] with parallel-transport frames!
    Used for organic olive tree trunks/branches, steam-bent curved walnut chair rails, brass arc floor lamps & faucets.
    """
    bm = bmesh.new()
    pts = [Vector((p[0], p[1], p[2])) for p in points_r]
    radii = [p[3] for p in points_r]
    n_pts = len(pts)
    rings = []

    prev_t = (pts[1] - pts[0]).normalized()
    up = Vector((0, 0, 1)) if abs(prev_t.z) < 0.92 else Vector((1, 0, 0))
    normal = prev_t.cross(up).normalized()

    for i in range(n_pts):
        if i == 0:
            tang = (pts[1] - pts[0]).normalized()
        elif i == n_pts - 1:
            tang = (pts[-1] - pts[-2]).normalized()
        else:
            tang = (pts[i + 1] - pts[i - 1]).normalized()

        rot_q = prev_t.rotation_difference(tang)
        normal = (rot_q @ normal).normalized()
        binorm = tang.cross(normal).normalized()
        prev_t = tang

        r = radii[i]
        ring = []
        for s in range(radial_segs):
            ang = (2.0 * math.pi * s) / radial_segs
            offset = (normal * math.cos(ang) + binorm * math.sin(ang)) * r
            ring.append(bm.verts.new(pts[i] + offset))
        rings.append(ring)

    for i in range(n_pts - 1):
        for s in range(radial_segs):
            s2 = (s + 1) % radial_segs
            bm.faces.new([rings[i][s], rings[i][s2], rings[i + 1][s2], rings[i + 1][s]])

    if cap_ends and radial_segs >= 3:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col_key)
    bpy.context.view_layer.update()
    assign_mat(obj, mat_key, uv_scale=uv_scale)
    return obj


def make_ring_annulus(name, cx, cy, z0, z1, r_outer, r_inner, mat_key, col_key, segments=8, rot_offset=0.0, uv_scale=1.6):
    bm = bmesh.new()
    outer_b, inner_b, outer_t, inner_t = [], [], [], []
    for i in range(segments):
        ang = rot_offset + (2.0 * math.pi * i) / segments
        ca, sa = math.cos(ang), math.sin(ang)
        outer_b.append(bm.verts.new((cx + r_outer * ca, cy + r_outer * sa, z0)))
        inner_b.append(bm.verts.new((cx + r_inner * ca, cy + r_inner * sa, z0)))
        outer_t.append(bm.verts.new((cx + r_outer * ca, cy + r_outer * sa, z1)))
        inner_t.append(bm.verts.new((cx + r_inner * ca, cy + r_inner * sa, z1)))
    for i in range(segments):
        j = (i + 1) % segments
        bm.faces.new([outer_t[i], outer_t[j], inner_t[j], inner_t[i]])
        bm.faces.new([inner_b[i], inner_b[j], outer_b[j], outer_b[i]])
        bm.faces.new([outer_b[i], outer_b[j], outer_t[j], outer_t[i]])
        bm.faces.new([inner_t[i], inner_t[j], inner_b[j], inner_b[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col_key)
    bpy.context.view_layer.update()
    assign_mat(obj, mat_key, uv_scale=uv_scale)
    return obj


def make_s_fold_curtain(name, p1, p2, z0, z1, waves=8, amp=0.042, mat_key="sheer_curtain"):
    """Builds a floor-to-ceiling sinusoidal S-fold architectural sheer curtain mesh!"""
    v1 = Vector((p1[0], p1[1]))
    v2 = Vector((p2[0], p2[1]))
    diff = v2 - v1
    L = diff.length
    t_dir = diff / max(1e-4, L)
    n_dir = Vector((-t_dir.y, t_dir.x))

    nx = max(18, waves * 5)
    nz = 6
    bm = bmesh.new()
    grid = []
    for iz in range(nz + 1):
        fz = iz / nz
        z = z0 + fz * (z1 - z0)
        # Subtle bottom flare for natural fabric drape
        flare = 1.0 + 0.14 * (1.0 - fz)
        row = []
        for ix in range(nx + 1):
            fx = ix / nx
            base_xy = v1 + t_dir * (fx * L)
            pleat = math.sin(fx * waves * 2.0 * math.pi) * amp * flare
            pt = base_xy + n_dir * pleat
            row.append(bm.verts.new((pt.x, pt.y, z)))
        grid.append(row)

    for iz in range(nz):
        for ix in range(nx):
            bm.faces.new([grid[iz][ix], grid[iz][ix + 1], grid[iz + 1][ix + 1], grid[iz + 1][ix]])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, "05_Furniture_Soft_Decor")
    bpy.context.view_layer.update()
    assign_mat(obj, mat_key, uv_scale=0.8)
    return obj


def make_framed_artwork(name, center_xy, normal_deg, width, height, z_center):
    """Builds a minimal brushed-bronze gallery frame + 3D relief canvas + overhead picture light bar."""
    rad = math.radians(normal_deg)
    nx, ny = math.cos(rad), math.sin(rad)
    tx, ty = -ny, nx
    cx, cy = center_xy

    # Slim bronze frame box
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(0.032, width, height), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.004, segments=2, affect='EDGES')
    mesh = bpy.data.meshes.new(f"{name}_Frame")
    bm.to_mesh(mesh)
    bm.free()
    fr = bpy.data.objects.new(f"{name}_Frame", mesh)
    fr.location = (cx + nx * 0.016, cy + ny * 0.016, z_center)
    fr.rotation_euler = (0.0, 0.0, rad)
    link_obj(fr, "05_Furniture_Soft_Decor")
    bpy.context.view_layer.update()
    assign_mat(fr, "dark_bronze_frame", uv_scale=1.0)

    # Fitted relief art canvas in front of frame
    hw = (width - 0.04) * 0.5
    hh = (height - 0.04) * 0.5
    p1 = (cx + nx * 0.034 - tx * hw, cy + ny * 0.034 - ty * hw)
    p2 = (cx + nx * 0.034 + tx * hw, cy + ny * 0.034 + ty * hw)
    make_fitted_vertical_panel(f"{name}_Canvas", p1, p2, z_center - hh, z_center + hh, "gallery_art", "05_Furniture_Soft_Decor")


def make_wall_with_openings(name, p1, p2, thickness, height, mat_key="milky_plaster", openings=None, cap_dark=True, baseboard=True):
    """
    Builds architectural wall segments + razor-sharp dark section cap + 45mm recessed dark-bronze shadow-line baseboard!
    """
    v1 = Vector((p1[0], p1[1]))
    v2 = Vector((p2[0], p2[1]))
    diff = v2 - v1
    L = diff.length
    if L < 1e-4:
        return []
    t_dir = diff / L
    n_dir = Vector((-t_dir.y, t_dir.x)) * (thickness * 0.5)
    n_skirt = Vector((-t_dir.y, t_dir.x)) * (thickness * 0.5 + 0.004)

    def quad_pts(s_a, s_b, n_vec):
        a = v1 + t_dir * s_a
        b = v1 + t_dir * s_b
        return [
            ((a + n_vec).x, (a + n_vec).y),
            ((a - n_vec).x, (a - n_vec).y),
            ((b - n_vec).x, (b - n_vec).y),
            ((b + n_vec).x, (b + n_vec).y),
        ]

    z_base = 0.044 if baseboard else 0.0
    objs = []

    def add_solid_span(tag, sa, sb):
        if baseboard:
            make_extruded_poly(f"{tag}_Skirt", quad_pts(sa, sb, n_skirt), 0.001, 0.044, "dark_bronze_frame", "02_Walls_Architecture", uv_scale=1.0)
        objs.append(make_extruded_poly(tag, quad_pts(sa, sb, n_dir), z_base, height, mat_key, "02_Walls_Architecture", uv_scale=2.0))

    if not openings:
        add_solid_span(name, 0.0, L)
    else:
        ops = sorted(openings, key=lambda o: o[0])
        cur = 0.0
        idx = 0
        for (s0, s1, oz0, oz1) in ops:
            s0 = max(cur, min(L, s0))
            s1 = max(s0, min(L, s1))
            if s0 - cur > 0.01:
                add_solid_span(f"{name}_seg{idx}", cur, s0)
                idx += 1
            if s1 - s0 > 0.01:
                if oz0 > 0.05:
                    if baseboard:
                        make_extruded_poly(f"{name}_sillSkirt{idx}", quad_pts(s0, s1, n_skirt), 0.001, 0.044, "dark_bronze_frame", "02_Walls_Architecture", uv_scale=1.0)
                    objs.append(make_extruded_poly(f"{name}_sill{idx}", quad_pts(s0, s1, n_dir), z_base, oz0, mat_key, "02_Walls_Architecture", uv_scale=2.0))
                if height - oz1 > 0.01:
                    objs.append(make_extruded_poly(f"{name}_hdr{idx}", quad_pts(s0, s1, n_dir), oz1, height, mat_key, "02_Walls_Architecture", uv_scale=2.0))
                idx += 1
            cur = s1
        if L - cur > 0.01:
            add_solid_span(f"{name}_end", cur, L)

    if cap_dark:
        make_extruded_poly(f"{name}_TopCap", quad_pts(0.0, L, n_dir), height - 0.005, height + 0.010, "wall_cap", "02_Walls_Architecture", uv_scale=1.0)
    return objs


# ==============================================================================
# 4. FLOORS & INTRICATE WATERJET CROSSROADS MEDALLION
# ==============================================================================
def build_floors():
    arc_pts = []
    cx_arc, cy_arc, r_arc = 15.25, 1.45, 1.45
    for i in range(25):
        ang = -0.5 * math.pi + (0.5 * math.pi * i) / 24.0
        arc_pts.append((cx_arc + r_arc * math.cos(ang), cy_arc + r_arc * math.sin(ang)))

    slab_poly = (
        [(0.00, 0.10), (9.80, 0.10), (9.80, 0.00)]
        + arc_pts
        + [
            (16.70, 14.75),
            (14.30, 14.75),
            (14.30, 13.95),
            (11.30, 13.95),
            (11.30, 14.75),
            (3.20, 14.75),
            (3.20, 6.95),
            (0.00, 6.95),
        ]
    )
    make_extruded_poly("Base_Architectural_Plinth", slab_poly, -0.16, -0.004, "wall_cap", "01_Floors_Slabs", uv_scale=2.0)

    # 1) 核心：公区无缝乳白色哑光柔光砖 (1.80m UV = 900x1800mm 大板无缝同色微缝丝绒柔光砖)
    C_BEV = 0.44
    public_tile_poly = (
        [(6.20, 4.45), (9.80, 4.45), (9.80, 0.00)]
        + arc_pts
        + [
            (16.70, 14.75),
            (14.30, 14.75),
            (14.30, 13.95),
            (11.30, 13.95),
            (11.30, 10.55),
            (8.00 + C_BEV, 10.55),
            (8.00, 10.55 + C_BEV),
            (8.00, 12.45),
            (6.20, 12.45),
            (6.20, 10.55 + C_BEV),
            (6.20 - C_BEV, 10.55),
            (3.20, 10.55),
            (3.20, 6.95),
            (6.20, 6.95),
        ]
    )
    make_extruded_poly("Floor_Public_SoftMattePorcelain", public_tile_poly, -0.003, 0.002, "soft_matte_tile", "01_Floors_Slabs", uv_scale=1.80)

    # 2) [Image #3] 1.80m × 1.80m 十字路口水刀奢石+拉丝古铜八角星罗盘地面拼花 (center = 7.10, 9.65)
    fx, fy = 7.10, 9.65
    make_ring_annulus("Inlay_BronzeHairlineOuter", fx, fy, 0.002, 0.0046, 0.75, 0.73, "antique_bronze", "01_Floors_Slabs", segments=8, rot_offset=math.pi / 8)
    make_ring_annulus("Inlay_NeroOctagonBand", fx, fy, 0.002, 0.0042, 0.73, 0.56, "nero_marquina", "01_Floors_Slabs", segments=8, rot_offset=math.pi / 8)
    make_ring_annulus("Inlay_BronzeMidRing", fx, fy, 0.002, 0.0048, 0.56, 0.538, "antique_bronze", "01_Floors_Slabs", segments=8, rot_offset=math.pi / 8)
    make_ring_annulus("Inlay_TravertineInnerOct", fx, fy, 0.002, 0.0040, 0.538, 0.42, "travertine", "01_Floors_Slabs", segments=8, rot_offset=math.pi / 8)
    make_ring_annulus("Inlay_BronzeDiamondFrame", fx, fy, 0.002, 0.0050, 0.46, 0.438, "antique_bronze", "01_Floors_Slabs", segments=4, rot_offset=0.0)
    make_ring_annulus("Inlay_ViolaDiamondCore", fx, fy, 0.002, 0.0045, 0.438, 0.13, "calacatta_viola", "01_Floors_Slabs", segments=4, rot_offset=0.0)
    make_ring_annulus("Inlay_NeroCenterRing", fx, fy, 0.002, 0.0048, 0.13, 0.065, "nero_marquina", "01_Floors_Slabs", segments=16)
    make_cylinder("Inlay_BronzeCenterCompass", (fx, fy, 0.0038), 0.065, 0.003, "antique_bronze", "01_Floors_Slabs", segments=16, bevel=0.0)

    # 3) 卧室区通铺北美黑胡桃木宽板地板 + 极简铜质收口压条
    master_poly = [(2.00, 0.10), (6.20, 0.10), (6.20, 6.95), (0.00, 6.95), (0.00, 4.95), (2.00, 4.95)]
    make_extruded_poly("Floor_MasterSuite_Walnut", master_poly, -0.003, 0.002, "walnut_floor", "01_Floors_Slabs", uv_scale=1.80)
    make_box("Floor_BedroomA_Walnut", 6.20, 9.80, 0.10, 4.45, -0.003, 0.002, "walnut_floor", "01_Floors_Slabs", uv_scale=1.80)
    esports_poly = [(3.20, 10.55), (6.20 - C_BEV, 10.55), (6.20, 10.55 + C_BEV), (6.20, 14.75), (3.20, 14.75)]
    make_extruded_poly("Floor_EsportsStudy_Walnut", esports_poly, -0.003, 0.002, "walnut_floor", "01_Floors_Slabs", uv_scale=1.80)
    bedb_poly = [(8.00 + C_BEV, 10.55), (11.30, 10.55), (11.30, 14.75), (8.00, 14.75), (8.00, 10.55 + C_BEV)]
    make_extruded_poly("Floor_BedroomB_Walnut", bedb_poly, -0.003, 0.002, "walnut_floor", "01_Floors_Slabs", uv_scale=1.80)

    # 4) 三卫微水泥防滑石材地面
    make_box("Floor_MasterBath_Stone", 0.00, 2.00, 0.10, 4.95, -0.003, 0.0026, "bath_microcement", "01_Floors_Slabs", uv_scale=1.5)
    make_box("Floor_BathA_Stone", 8.00, 9.80, 4.45, 7.35, -0.003, 0.0036, "bath_microcement", "01_Floors_Slabs", uv_scale=1.5)
    make_box("Floor_NorthBath_Stone", 6.20, 8.00, 12.45, 14.75, -0.003, 0.0026, "bath_microcement", "01_Floors_Slabs", uv_scale=1.5)


# ==============================================================================
# 5. TRUE BOTANICAL MULTI-LEAF GREENERY (彻底告别球体树！160+ 独立三维柳叶与阔叶！)
# ==============================================================================
def build_botanical_olive_tree(name, cx, cy, scale=1.0, seed=42):
    """
    Sculptural Mediterranean Black Olive Tree:
    - 32-fluted Roman Travertine artisan planter + charcoal soil + river pebbles
    - Multi-segment curved tapering organic trunk & 9 sweeping sub-branches
    - 160+ individual 3D lancet-shaped olive leaves fanning naturally around branch tips!
    """
    prng = random.Random(seed)
    ph = 0.46 * scale
    pr = 0.23 * scale
    make_contact_ao(f"{name}_Pot", cx - pr, cx + pr, cy - pr, cy + pr, pad=0.10)

    # Tapered fluted Roman Travertine planter
    make_cylinder(f"{name}_PlanterCore", (cx, cy, ph * 0.5), pr * 0.88, ph, "travertine", "06_Greenery_Plants", segments=32, r2=pr, bevel=0.012)
    for fi in range(24):
        fa = (2.0 * math.pi * fi) / 24.0
        fx = cx + math.cos(fa) * (pr * 0.96)
        fy = cy + math.sin(fa) * (pr * 0.96)
        make_cylinder(f"{name}_PotFlute_{fi}", (fx, fy, ph * 0.52), 0.016 * scale, ph * 0.90, "travertine", "06_Greenery_Plants", segments=8, bevel=0.0)
    make_cylinder(f"{name}_Soil", (cx, cy, ph - 0.025), pr * 0.88, 0.03, "wall_cap", "06_Greenery_Plants", segments=20, bevel=0.0)

    # Organic curved main trunk + secondary branches
    main_trunk = [
        (cx, cy, ph - 0.01, 0.044 * scale),
        (cx + 0.03 * scale, cy - 0.02 * scale, ph + 0.35 * scale, 0.036 * scale),
        (cx - 0.02 * scale, cy + 0.03 * scale, ph + 0.72 * scale, 0.030 * scale),
        (cx + 0.04 * scale, cy + 0.02 * scale, ph + 1.08 * scale, 0.022 * scale),
    ]
    make_curved_tube(f"{name}_MainTrunk", main_trunk, "olive_trunk", "06_Greenery_Plants", radial_segs=10)

    branch_specs = [
        [(0.02, 0.02, 0.88, 0.022), (-0.12, 0.10, 1.24, 0.015), (-0.26, 0.20, 1.58, 0.008)],
        [(0.03, 0.02, 0.96, 0.020), (0.16, -0.10, 1.34, 0.014), (0.30, -0.18, 1.70, 0.008)],
        [(0.00, 0.02, 0.74, 0.019), (0.12, 0.15, 1.12, 0.013), (0.24, 0.26, 1.42, 0.007)],
        [(-0.01, 0.01, 0.82, 0.018), (-0.14, -0.12, 1.18, 0.013), (-0.28, -0.20, 1.50, 0.007)],
        [(0.04, 0.02, 1.05, 0.018), (0.04, 0.05, 1.46, 0.012), (-0.04, 0.10, 1.86, 0.006)],
        [(0.03, 0.01, 1.02, 0.016), (0.14, 0.06, 1.44, 0.011), (0.20, 0.10, 1.80, 0.006)],
        [(-0.10, 0.09, 1.20, 0.013), (-0.20, 0.02, 1.48, 0.009), (-0.32, -0.02, 1.72, 0.005)],
    ]

    tip_centers = []
    for bi, bpts in enumerate(branch_specs):
        world_pts = [(cx + p[0] * scale, cy + p[1] * scale, ph + p[2] * scale, p[3] * scale) for p in bpts]
        make_curved_tube(f"{name}_SubBranch_{bi}", world_pts, "olive_trunk", "06_Greenery_Plants", radial_segs=8)
        tip_centers.append(world_pts[-1][:3])
        tip_centers.append(world_pts[-2][:3])

    # Build a single merged BMesh of 170+ individual 3D lancet olive leaves across all branch tips (fast & ultra-detailed!)
    for mat_tag, leaf_count in [("olive_leaf", 105), ("olive_leaf_sage", 70)]:
        bm = bmesh.new()
        for li in range(leaf_count):
            tc = tip_centers[li % len(tip_centers)]
            r_spread = 0.24 * scale * (0.35 + 0.65 * prng.random())
            theta = prng.uniform(0, 2 * math.pi)
            phi = prng.uniform(-0.42 * math.pi, 0.48 * math.pi)
            lx = tc[0] + r_spread * math.cos(phi) * math.cos(theta)
            ly = tc[1] + r_spread * math.cos(phi) * math.sin(theta)
            lz = tc[2] + r_spread * math.sin(phi) * 0.78

            # Lancet olive leaf blade (curved diamond quad + midrib fold: 11cm long x 2.6cm wide)
            L_leaf = prng.uniform(0.085, 0.135) * scale
            W_leaf = L_leaf * 0.24
            rot_e = Euler((prng.uniform(-0.9, 0.9), prng.uniform(-0.8, 0.8), theta + prng.uniform(-0.5, 0.5)), 'XYZ')
            rmat = rot_e.to_matrix()

            v_base = bm.verts.new(Vector((lx, ly, lz)))
            v_midL = bm.verts.new(Vector((lx, ly, lz)) + rmat @ Vector((L_leaf * 0.45, W_leaf, 0.010 * scale)))
            v_midR = bm.verts.new(Vector((lx, ly, lz)) + rmat @ Vector((L_leaf * 0.45, -W_leaf, 0.010 * scale)))
            v_tip = bm.verts.new(Vector((lx, ly, lz)) + rmat @ Vector((L_leaf, 0.0, -0.014 * scale)))
            bm.faces.new([v_base, v_midR, v_tip, v_midL])

        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        mesh = bpy.data.meshes.new(f"{name}_{mat_tag}_Foliage")
        bm.to_mesh(mesh)
        bm.free()
        for p in mesh.polygons:
            p.use_smooth = True
        fobj = bpy.data.objects.new(f"{name}_{mat_tag}_Foliage", mesh)
        link_obj(fobj, "06_Greenery_Plants")
        bpy.context.view_layer.update()
        assign_mat(fobj, mat_tag, uv_scale=0.4)


def build_strelitzia_plant(name, cx, cy, scale=1.0, seed=99):
    """Broad-leaf architectural Strelitzia Nicolai (天堂鸟/鹤望兰) in dark bronze-charcoal ceramic planter."""
    prng = random.Random(seed)
    ph = 0.40 * scale
    pr = 0.20 * scale
    make_contact_ao(f"{name}_Pot", cx - pr, cx + pr, cy - pr, cy + pr, pad=0.09)
    make_cylinder(f"{name}_Pot", (cx, cy, ph * 0.5), pr * 0.84, ph, "travertine", "06_Greenery_Plants", segments=28, r2=pr, bevel=0.012)
    make_cylinder(f"{name}_Soil", (cx, cy, ph - 0.02), pr * 0.88, 0.025, "wall_cap", "06_Greenery_Plants", segments=18, bevel=0.0)

    bm_leaves = bmesh.new()
    n_stems = 9
    for si in range(n_stems):
        az = (2.0 * math.pi * si) / n_stems + prng.uniform(-0.2, 0.2)
        h_stem = prng.uniform(0.55, 1.05) * scale
        out_r = prng.uniform(0.18, 0.38) * scale
        dx, dy = math.cos(az), math.sin(az)

        stem_pts = [
            (cx + dx * 0.02, cy + dy * 0.02, ph - 0.01, 0.014 * scale),
            (cx + dx * out_r * 0.45, cy + dy * out_r * 0.45, ph + h_stem * 0.55, 0.010 * scale),
            (cx + dx * out_r, cy + dy * out_r, ph + h_stem, 0.006 * scale),
        ]
        make_curved_tube(f"{name}_Stem_{si}", stem_pts, "olive_leaf", "06_Greenery_Plants", radial_segs=6)

        # Arching broad paddle leaf (5 longitudinal segments x 3 width verts for natural V-fold & droop!)
        L_b = prng.uniform(0.38, 0.56) * scale
        W_b = L_b * 0.34
        tx, ty, tz = stem_pts[-1][:3]
        perp_x, perp_y = -dy, dx
        rows = []
        for k in range(6):
            u = k / 5.0
            w_prof = math.sin(max(0.05, u) * math.pi) ** 0.72 * W_b
            arch_z = tz + L_b * (0.36 * u - 0.52 * (u ** 2.1))
            reach = L_b * u * 0.88
            px = tx + dx * reach
            py = ty + dy * reach
            v_l = bm_leaves.verts.new((px + perp_x * w_prof, py + perp_y * w_prof, arch_z + 0.022 * scale * (1.0 - abs(2 * u - 1))))
            v_c = bm_leaves.verts.new((px, py, arch_z))
            v_r = bm_leaves.verts.new((px - perp_x * w_prof, py - perp_y * w_prof, arch_z + 0.022 * scale * (1.0 - abs(2 * u - 1))))
            rows.append((v_l, v_c, v_r))
        for k in range(5):
            bm_leaves.faces.new([rows[k][0], rows[k][1], rows[k + 1][1], rows[k + 1][0]])
            bm_leaves.faces.new([rows[k][1], rows[k][2], rows[k + 1][2], rows[k + 1][1]])

    bmesh.ops.recalc_face_normals(bm_leaves, faces=bm_leaves.faces)
    lmesh = bpy.data.meshes.new(f"{name}_BroadLeaves")
    bm_leaves.to_mesh(lmesh)
    bm_leaves.free()
    for p in lmesh.polygons:
        p.use_smooth = True
    lobj = bpy.data.objects.new(f"{name}_BroadLeaves", lmesh)
    link_obj(lobj, "06_Greenery_Plants")
    bpy.context.view_layer.update()
    assign_mat(lobj, "tropical_leaf", uv_scale=0.5)


# ==============================================================================
# 6. WALLS, WINDOWS, DOORS, CURTAINS & [IMAGE #3] 1.8m FOUR-BEVEL CROSSROADS
# ==============================================================================
def build_window_assembly(name, p1, p2, z0, z1, mullions=2):
    v1 = Vector((p1[0], p1[1]))
    v2 = Vector((p2[0], p2[1]))
    diff = v2 - v1
    L = diff.length
    ang = math.atan2(diff.y, diff.x)

    def frame_part(sub, s_a, s_b, za, zb, depth=0.09, mat="dark_bronze_frame"):
        seg_mid = v1 + (diff / L) * ((s_a + s_b) * 0.5)
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(max(0.02, s_b - s_a), depth, max(0.02, zb - za)), verts=bm.verts)
        mesh = bpy.data.meshes.new(f"{name}_{sub}")
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(f"{name}_{sub}", mesh)
        obj.location = (seg_mid.x, seg_mid.y, (za + zb) * 0.5)
        obj.rotation_euler = (0.0, 0.0, ang)
        link_obj(obj, "03_Windows_Doors_Glass")
        bpy.context.view_layer.update()
        assign_mat(obj, mat, uv_scale=1.0)
        return obj

    t = 0.042
    frame_part("BotFrame", 0.0, L, z0, z0 + t)
    frame_part("TopFrame", 0.0, L, z1 - t, z1)
    frame_part("LFrame", 0.0, t, z0 + t, z1 - t)
    frame_part("RFrame", L - t, L, z0 + t, z1 - t)
    for m in range(1, mullions + 1):
        sm = (L * m) / (mullions + 1)
        frame_part(f"Mullion{m}", sm - 0.016, sm + 0.016, z0 + t, z1 - t, depth=0.075)
    frame_part("Glass", t, L - t, z0 + t, z1 - t, depth=0.016, mat="river_glass")


def build_door_assembly(name, hinge_xy, width, dir_angle_deg, open_angle_deg=18.0, door_h=2.38, glass_panel=False):
    rad_dir = math.radians(dir_angle_deg)
    rad_open = math.radians(dir_angle_deg + open_angle_deg)
    hx, hy = hinge_xy

    j_end = (hx + math.cos(rad_dir) * width, hy + math.sin(rad_dir) * width)
    make_cylinder(f"{name}_JambH", (hx, hy, door_h * 0.5), 0.030, door_h, "black_walnut", "03_Windows_Doors_Glass", segments=12)
    make_cylinder(f"{name}_JambL", (j_end[0], j_end[1], door_h * 0.5), 0.030, door_h, "black_walnut", "03_Windows_Doors_Glass", segments=12)

    cx = hx + math.cos(rad_open) * (width * 0.5)
    cy = hy + math.sin(rad_open) * (width * 0.5)

    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(width - 0.02, 0.048, door_h - 0.02), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.005, segments=2, affect='EDGES')
    mesh = bpy.data.meshes.new(f"{name}_Leaf")
    bm.to_mesh(mesh)
    bm.free()
    leaf = bpy.data.objects.new(f"{name}_Leaf", mesh)
    leaf.location = (cx, cy, door_h * 0.5)
    leaf.rotation_euler = (0.0, 0.0, rad_open)
    link_obj(leaf, "03_Windows_Doors_Glass")
    bpy.context.view_layer.update()
    assign_mat(leaf, "smoked_glass" if glass_panel else "black_walnut", uv_scale=1.2)

    if glass_panel:
        # Slim dark-bronze perimeter stile around smoked glass door!
        make_cylinder(f"{name}_PullBar", (hx + math.cos(rad_open) * (width - 0.10), hy + math.sin(rad_open) * (width - 0.10), 1.05), 0.012, 0.46, "antique_bronze", "03_Windows_Doors_Glass", segments=14)
    else:
        lx = hx + math.cos(rad_open) * (width - 0.11)
        ly = hy + math.sin(rad_open) * (width - 0.11)
        make_cylinder(f"{name}_Handle", (lx, ly, 1.02), 0.013, 0.14, "antique_bronze", "03_Windows_Doors_Glass", segments=16, rot_euler=(math.pi * 0.5, 0.0, rad_open))


def build_walls_windows_and_curtains():
    EXT_T = 0.22
    INT_T = 0.14
    C = 0.44  # 45° chamfer bevel leg on the 1.80m × 1.80m Crossroads!

    # Exterior walls
    make_wall_with_openings("Wall_Ext_West_Master", (0.00, 0.10), (0.00, 6.95), EXT_T, WALL_H)
    make_wall_with_openings("Wall_Ext_Step_ClosetNorth", (0.00, 6.95), (3.20, 6.95), EXT_T, WALL_H)
    make_wall_with_openings("Wall_Ext_West_FoyerStudy", (3.20, 6.95), (3.20, 14.75), EXT_T, WALL_H, openings=[(2.10, 3.30, 0.0, 2.42)])
    build_door_assembly("Door_MainEntry_L", (3.20, 9.08), 0.58, 90.0, open_angle_deg=10.0, door_h=2.40)
    build_door_assembly("Door_MainEntry_R", (3.20, 10.22), 0.58, -90.0, open_angle_deg=-14.0, door_h=2.40)

    make_wall_with_openings(
        "Wall_Ext_North_WestSpan",
        (3.20, 14.75),
        (11.30, 14.75),
        EXT_T,
        WALL_H,
        openings=[
            (0.45, 2.55, 0.72, 2.55),
            (3.40, 4.40, 0.95, 2.55),
            (5.30, 7.65, 0.65, 2.55),
        ],
    )
    build_window_assembly("Win_Esports_North", (3.65, 14.75), (5.75, 14.75), 0.72, 2.55, mullions=2)
    build_window_assembly("Win_PublicBath_North", (6.60, 14.75), (7.60, 14.75), 0.95, 2.55, mullions=1)
    build_window_assembly("Win_BedroomB_North", (8.50, 14.75), (10.85, 14.75), 0.65, 2.55, mullions=2)

    make_wall_with_openings("Wall_Ext_KitchenStepW", (11.30, 14.75), (11.30, 13.95), EXT_T, WALL_H)
    make_wall_with_openings("Wall_Ext_KitchenSinkN", (11.30, 13.95), (14.30, 13.95), EXT_T, WALL_H, openings=[(0.75, 2.55, 0.96, 2.48)])
    build_window_assembly("Win_KitchenSink_North", (12.05, 13.95), (13.85, 13.95), 0.96, 2.48, mullions=2)
    make_wall_with_openings("Wall_Ext_KitchenStepE", (14.30, 13.95), (14.30, 14.75), EXT_T, WALL_H)
    make_wall_with_openings("Wall_Ext_BalconyB_North", (14.30, 14.75), (16.70, 14.75), EXT_T, WALL_H)
    make_wall_with_openings("Wall_Ext_KitchenEast", (16.70, 14.75), (16.70, 10.55), EXT_T, WALL_H, openings=[(0.85, 3.35, 0.85, 2.55)])
    build_window_assembly("Win_Kitchen_East", (16.70, 13.90), (16.70, 11.40), 0.85, 2.55, mullions=2)

    # East Panoramic River-View Glass + S-Fold Sheer Curtain Stacks
    build_window_assembly("Win_RiverEast_Panoramic", (16.70, 2.55), (16.70, 10.55), 0.04, 2.74, mullions=5)
    make_box("Wall_Header_RiverEast", 16.58, 16.76, 2.55, 10.55, 2.74, WALL_H, "milky_plaster", "02_Walls_Architecture")
    make_s_fold_curtain("Curtain_EastRiver_NorthStack", (16.50, 10.42), (16.50, 9.48), 0.01, 2.72, waves=7)
    make_s_fold_curtain("Curtain_EastRiver_MidStack", (16.50, 6.95), (16.50, 6.22), 0.01, 2.72, waves=6)
    make_s_fold_curtain("Curtain_EastRiver_SouthStack", (16.50, 3.25), (16.50, 2.60), 0.01, 2.72, waves=5)

    # 东墙 1.1m 全包边无镂空雕塑感壁炉柱体 (y = 1.45 .. 2.55, SOLID floor-to-ceiling!)
    make_box("Fireplace_WalnutCheek_N", 16.16, 16.75, 2.46, 2.56, 0.0, WALL_H, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.1, bevel=0.005)
    make_box("Fireplace_WalnutCheek_S", 16.16, 16.75, 1.44, 1.54, 0.0, WALL_H, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.1, bevel=0.005)
    # Recessed bronze vertical shadow channels between walnut cheeks & central plaster slab
    make_box("Fireplace_ShadowChan_N", 16.18, 16.22, 2.43, 2.46, 0.72, WALL_H, "dark_bronze_frame", "04_Millwork_Walnut_Stone")
    make_box("Fireplace_ShadowChan_S", 16.18, 16.22, 1.54, 1.57, 0.72, WALL_H, "dark_bronze_frame", "04_Millwork_Walnut_Stone")
    # Solid upper plaster & travertine relief monolith (ZERO cutout hole!)
    make_box("Fireplace_SolidPlasterUpper", 16.15, 16.74, 1.57, 2.43, 0.74, WALL_H, "milky_plaster", "04_Millwork_Walnut_Stone", uv_scale=1.6, bevel=0.006)
    make_box("Fireplace_BronzeMantelBar", 16.13, 16.22, 1.54, 2.46, 0.71, 0.74, "antique_bronze", "04_Millwork_Walnut_Stone", bevel=0.003)
    # Lower Nero Marquina hearth plinth + firebox + glowing 3D amber vapor flames
    make_box("Fireplace_NeroPlinth", 16.04, 16.74, 1.42, 2.58, 0.0, 0.25, "nero_marquina", "04_Millwork_Walnut_Stone", uv_scale=1.4, bevel=0.006)
    make_box("Fireplace_NeroBack", 16.46, 16.74, 1.54, 2.46, 0.25, 0.71, "nero_marquina", "04_Millwork_Walnut_Stone", uv_scale=1.4)
    make_box("Fireplace_NeroSideN", 16.15, 16.46, 2.34, 2.46, 0.25, 0.71, "nero_marquina", "04_Millwork_Walnut_Stone", uv_scale=1.4)
    make_box("Fireplace_NeroSideS", 16.15, 16.46, 1.54, 1.66, 0.25, 0.71, "nero_marquina", "04_Millwork_Walnut_Stone", uv_scale=1.4)
    make_box("Fireplace_BurnerTray", 16.24, 16.39, 1.67, 2.33, 0.25, 0.28, "dark_bronze_frame", "04_Millwork_Walnut_Stone")
    make_box("Fireplace_EmberBed", 16.27, 16.36, 1.70, 2.30, 0.28, 0.295, "led_2700k", "04_Millwork_Walnut_Stone")
    for fi in range(11):
        fy0 = 1.71 + fi * 0.052
        fh = 0.12 + 0.06 * math.sin(fi * 1.9 + 0.4)
        make_curved_tube(
            f"Fireplace_FlameTongue_{fi}",
            [
                (16.315, fy0 + 0.02, 0.29, 0.018),
                (16.305 + 0.01 * math.sin(fi), fy0 + 0.025, 0.29 + fh * 0.55, 0.013),
                (16.320, fy0 + 0.02, 0.29 + fh, 0.003),
            ],
            "fireplace_flame",
            "04_Millwork_Walnut_Stone",
            radial_segs=8,
        )

    # 东南角 90° 连续大圆弧转角落地江景玻璃幕墙 (immediately south of fireplace!)
    cx_a, cy_a, r_a = 15.25, 1.45, 1.45
    n_arc = 28
    for i in range(n_arc):
        a0 = -0.5 * math.pi * (i / n_arc)
        a1 = -0.5 * math.pi * ((i + 1) / n_arc)
        p0 = (cx_a + r_a * math.cos(a0), cy_a + r_a * math.sin(a0))
        p1 = (cx_a + r_a * math.cos(a1), cy_a + r_a * math.sin(a1))
        seg_len = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        seg_ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
        mx, my = (p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5
        for (sub, za, zb, depth, mat_k) in [
            ("Bot", 0.00, 0.045, 0.09, "dark_bronze_frame"),
            ("Glass", 0.045, 2.74, 0.018, "river_glass"),
            ("Top", 2.74, 2.785, 0.09, "dark_bronze_frame"),
            ("Hdr", 2.785, WALL_H, 0.14, "milky_plaster"),
        ]:
            bm = bmesh.new()
            bmesh.ops.create_cube(bm, size=1.0)
            bmesh.ops.scale(bm, vec=(seg_len + 0.003, depth, zb - za), verts=bm.verts)
            mesh = bpy.data.meshes.new(f"CurvedSE_{sub}_{i}")
            bm.to_mesh(mesh)
            bm.free()
            obj = bpy.data.objects.new(f"CurvedSE_{sub}_{i}", mesh)
            obj.location = (mx, my, (za + zb) * 0.5)
            obj.rotation_euler = (0.0, 0.0, seg_ang)
            link_obj(obj, "03_Windows_Doors_Glass" if mat_k != "milky_plaster" else "02_Walls_Architecture")
            bpy.context.view_layer.update()
            assign_mat(obj, mat_k, uv_scale=1.0)
        if i in (0, 9, 18, 27):
            ux = p0[0] if i < 27 else p1[0]
            uy = p0[1] if i < 27 else p1[1]
            make_cylinder(f"CurvedSE_Mullion_{i}", (ux, uy, 1.39), 0.016, 2.70, "dark_bronze_frame", "03_Windows_Doors_Glass", segments=14)

    # South Panoramic River Window + Sheer Curtain Stack
    build_window_assembly("Win_RiverSouth_Panoramic", (9.80, 0.00), (15.25, 0.00), 0.04, 2.74, mullions=3)
    make_box("Wall_Header_RiverSouth", 9.80, 15.25, -0.07, 0.07, 2.74, WALL_H, "milky_plaster", "02_Walls_Architecture")
    make_s_fold_curtain("Curtain_SouthRiver_WestStack", (9.95, 0.16), (10.85, 0.16), 0.01, 2.72, waves=7)

    # South Bedroom & Master Bath Exterior Wall + Curtains
    make_wall_with_openings(
        "Wall_Ext_South_Bedrooms",
        (0.00, 0.10),
        (9.80, 0.10),
        EXT_T,
        WALL_H,
        openings=[
            (0.35, 1.65, 0.55, 2.55),
            (2.45, 5.75, 0.35, 2.60),
            (6.60, 9.40, 0.45, 2.58),
        ],
    )
    build_window_assembly("Win_MasterBath_South", (0.35, 0.10), (1.65, 0.10), 0.55, 2.55, mullions=1)
    build_window_assembly("Win_MasterBed_South", (2.45, 0.10), (5.75, 0.10), 0.35, 2.60, mullions=2)
    build_window_assembly("Win_BedroomA_South", (6.60, 0.10), (9.40, 0.10), 0.45, 2.58, mullions=2)
    make_s_fold_curtain("Curtain_MasterBed_L", (2.42, 0.26), (3.08, 0.26), 0.01, 2.68, waves=6)
    make_s_fold_curtain("Curtain_MasterBed_R", (5.12, 0.26), (5.78, 0.26), 0.01, 2.68, waves=6)
    make_s_fold_curtain("Curtain_BedA_L", (6.58, 0.26), (7.18, 0.26), 0.01, 2.68, waves=5)
    make_s_fold_curtain("Curtain_BedB_R", (10.22, 14.56), (10.88, 14.56), 0.01, 2.68, waves=5)

    # Interior Partitions
    make_wall_with_openings("Wall_MasterBath_East", (2.00, 0.10), (2.00, 4.95), INT_T, WALL_H, openings=[(3.82, 4.66, 0.0, 2.38)])
    build_door_assembly("Door_MasterBath", (2.00, 3.92), 0.84, 90.0, open_angle_deg=-16.0, glass_panel=True)
    make_wall_with_openings("Wall_MasterSuite_East", (6.20, 0.10), (6.20, 6.95), INT_T, WALL_H, openings=[(5.55, 6.50, 0.0, 2.40)])
    build_door_assembly("Door_MasterSuite", (6.20, 6.60), 0.95, -90.0, open_angle_deg=-22.0)

    make_wall_with_openings("Wall_800Ku_South", (3.20, 6.95), (6.20, 6.95), INT_T, WALL_H)
    make_wall_with_openings("Wall_800Ku_North", (3.20, 8.75), (6.20 - C, 8.75), INT_T, WALL_H)
    make_wall_with_openings("Wall_800Ku_East", (6.20, 6.95), (6.20, 8.75 - C), INT_T, WALL_H, openings=[(0.25, 1.10, 0.0, 2.38)])
    build_door_assembly("Door_800Ku", (6.20, 8.05), 0.85, -90.0, open_angle_deg=-20.0)

    make_wall_with_openings("Wall_Esports_South", (3.20, 10.55), (6.20 - C, 10.55), INT_T, WALL_H)
    make_wall_with_openings("Wall_Esports_East", (6.20, 10.55 + C), (6.20, 14.75), INT_T, WALL_H, openings=[(0.25, 1.15, 0.0, 2.38)])
    build_door_assembly("Door_Esports", (6.20, 10.55 + C + 0.25), 0.90, 90.0, open_angle_deg=20.0)

    make_wall_with_openings("Wall_PublicBath_South", (6.20, 12.45), (8.00, 12.45), INT_T, WALL_H, openings=[(0.50, 1.30, 0.0, 2.38)])
    build_door_assembly("Door_PublicBath", (7.50, 12.45), 0.80, 180.0, open_angle_deg=-16.0, glass_panel=True)

    make_wall_with_openings("Wall_BedroomB_West", (8.00, 10.55 + C), (8.00, 14.75), INT_T, WALL_H, openings=[(0.25, 1.15, 0.0, 2.38)])
    build_door_assembly("Door_BedroomB", (8.00, 10.55 + C + 0.25), 0.90, 90.0, open_angle_deg=-20.0)
    make_wall_with_openings("Wall_BedroomB_South", (8.00 + C, 10.55), (11.30, 10.55), INT_T, WALL_H)
    make_wall_with_openings("Wall_BedroomB_East", (11.30, 10.55), (11.30, 14.75), INT_T, WALL_H)

    make_wall_with_openings("Wall_BedroomA_EntryN", (6.20, 4.45), (8.00, 4.45), INT_T, WALL_H, openings=[(0.40, 1.30, 0.0, 2.38)])
    build_door_assembly("Door_BedroomA", (6.60, 4.45), 0.90, 0.0, open_angle_deg=-20.0)
    make_wall_with_openings("Wall_BathA_South", (8.00, 4.45), (9.80, 4.45), INT_T, WALL_H)
    make_wall_with_openings("Wall_BathA_West", (8.00, 4.45), (8.00, 7.35), INT_T, WALL_H, openings=[(0.20, 1.00, 0.0, 2.38)])
    build_door_assembly("Door_BathA", (8.00, 4.65), 0.80, 90.0, open_angle_deg=-16.0, glass_panel=True)
    make_wall_with_openings("Wall_BathA_StorageDiv", (8.00, 7.35), (9.80, 7.35), INT_T, WALL_H)

    # [Image #3] 卫生间 A 正北方新建封闭储物间 (北墙 y=8.75 与 800 库完全齐平!)
    make_wall_with_openings("Wall_NewStorage_West", (8.00, 7.35), (8.00, 8.75 - C), INT_T, WALL_H, openings=[(0.12, 0.88, 0.0, 2.38)])
    build_door_assembly("Door_NewStorage", (8.00, 7.47), 0.76, 90.0, open_angle_deg=-18.0)
    make_wall_with_openings("Wall_NewStorage_North", (8.00 + C, 8.75), (9.80, 8.75), INT_T, WALL_H)
    make_wall_with_openings("Wall_LivingWest_Extended", (9.80, 0.00), (9.80, 8.75), EXT_T, WALL_H)

    # [Image #3] 1.80m × 1.80m 十字路口 四面 45° 斜切墙面 + 黑胡桃木建筑立柱护角 + 双锥雪花石膏古铜设计师壁灯!
    bevels = [
        ("NW", (6.20 - C, 10.55), (6.20, 10.55 + C), -45.0),
        ("NE", (8.00, 10.55 + C), (8.00 + C, 10.55), -135.0),
        ("SW", (6.20, 8.75 - C), (6.20 - C, 8.75), 45.0),
        ("SE", (8.00 + C, 8.75), (8.00, 8.75 - C), 135.0),
    ]
    for (btag, bp1, bp2, nang_deg) in bevels:
        make_wall_with_openings(f"Wall_Crossroads_Bevel_{btag}", bp1, bp2, INT_T, WALL_H, mat_key="milky_plaster")
        make_cylinder(f"Trim_Bevel_{btag}_A", (bp1[0], bp1[1], WALL_H * 0.5), 0.028, WALL_H, "black_walnut", "04_Millwork_Walnut_Stone", segments=10)
        make_cylinder(f"Trim_Bevel_{btag}_B", (bp2[0], bp2[1], WALL_H * 0.5), 0.028, WALL_H, "black_walnut", "04_Millwork_Walnut_Stone", segments=10)

        n_rad = math.radians(nang_deg)
        mx = (bp1[0] + bp2[0]) * 0.5 + math.cos(n_rad) * (INT_T * 0.5 + 0.022)
        my = (bp1[1] + bp2[1]) * 0.5 + math.sin(n_rad) * (INT_T * 0.5 + 0.022)
        # Designer Double-Tapered Fluted Alabaster & Brushed Antique-Brass Sconce
        make_cylinder(f"Sconce_{btag}_BrassSpine", (mx, my, 1.66), 0.016, 0.56, "antique_bronze", "04_Millwork_Walnut_Stone", segments=16)
        gx = mx + math.cos(n_rad) * 0.026
        gy = my + math.sin(n_rad) * 0.026
        make_cylinder(f"Sconce_{btag}_BrassRing", (gx, gy, 1.66), 0.044, 0.036, "antique_bronze", "04_Millwork_Walnut_Stone", segments=24)
        make_cylinder(f"Sconce_{btag}_AlabasterTop", (gx, gy, 1.80), 0.038, 0.24, "alabaster_glow", "04_Millwork_Walnut_Stone", segments=24, r2=0.022)
        make_cylinder(f"Sconce_{btag}_AlabasterBot", (gx, gy, 1.52), 0.022, 0.24, "alabaster_glow", "04_Millwork_Walnut_Stone", segments=24, r2=0.038)


# ==============================================================================
# 7. TRUE SCULPTED CAMALEONDA SOFA, EAMES/MINOTTI LOUNGE CHAIR & 110" CINEMA WALL
# ==============================================================================
def make_tufted_camaleonda_cushion(name, x0, x1, y0, y1, z0, z1, nx_tufts=3, ny_tufts=3, mat_key="cream_boucle"):
    """
    Generates a continuous high-resolution sculpted capitonné pillow mesh!
    Smoothly rounded superellipsoid cushion sides + deep cosine-pinched tuft dimples + antique-bronze buttons!
    """
    rx = nx_tufts * 6
    ry = ny_tufts * 6
    rz = 5
    cx, cy, cz = (x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5
    hx, hy, hz = (x1 - x0) * 0.5, (y1 - y0) * 0.5, (z1 - z0) * 0.5

    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=2.0)
    bmesh.ops.subdivide_edges(bm, edges=list(bm.edges), cuts=max(rx, ry) - 1, use_grid_fill=True)

    for v in bm.verts:
        # Project subdivided cube onto smooth rounded pillow superellipsoid (p=3.6)
        ux, uy, uz = v.co.x, v.co.y, v.co.z
        # Soft pillow rounding near edges
        r_inf = max(1e-5, (abs(ux) ** 4.2 + abs(uy) ** 4.2 + abs(uz) ** 4.2) ** (1.0 / 4.2))
        s_blend = 0.72 + 0.28 / max(1.0, r_inf)
        px = ux * hx * s_blend
        py = uy * hy * s_blend
        pz = uz * hz * s_blend

        # Apply authentic Camaleonda capitonné cosine tuft pillows on upper & side surfaces!
        tuft_x = abs(math.sin((ux * 0.5 + 0.5) * nx_tufts * math.pi))
        tuft_y = abs(math.sin((uy * 0.5 + 0.5) * ny_tufts * math.pi))
        dome = (tuft_x * tuft_y) ** 0.52  # 0.0 deep in tuft dimple/seam -> 1.0 at plump pillow crown!

        if uz > 0.15:
            pz += (dome - 0.35) * 0.048 * ((uz - 0.15) / 0.85)
        # Side vertical channel cinching where carabiner straps pull inward
        cinch = 1.0 - 0.045 * (1.0 - max(tuft_x if abs(uy) > 0.9 else 1.0, tuft_y if abs(ux) > 0.9 else 1.0))
        v.co = Vector((cx + px * cinch, cy + py * cinch, cz + pz))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, "05_Furniture_Soft_Decor")
    bpy.context.view_layer.update()
    assign_mat(obj, mat_key, uv_scale=0.52)

    # Add tiny recessed antique-bronze tuft ring buttons inside the interior dimple intersections!
    for ix in range(1, nx_tufts):
        for iy in range(1, ny_tufts):
            bx = x0 + (ix / nx_tufts) * (x1 - x0)
            by = y0 + (iy / ny_tufts) * (y1 - y0)
            make_cylinder(f"{name}_Btn_{ix}_{iy}", (bx, by, z1 - 0.022), 0.012, 0.012, "antique_bronze", "05_Furniture_Soft_Decor", segments=12, bevel=0.0)
    return obj


def build_living_room_masterpiece():
    # 1) High-contrast Handwoven Oatmeal-Greige Wool Rug + Dark Woven Border Frame
    rx0, rx1, ry0, ry1 = 11.25, 15.65, 1.90, 5.80
    make_box("Living_Rug_Border", rx0, rx1, ry0, ry1, 0.002, 0.015, "rug_border", "05_Furniture_Soft_Decor", uv_scale=0.9, bevel=0.005)
    make_box("Living_Rug_Field", rx0 + 0.12, rx1 - 0.12, ry0 + 0.12, ry1 - 0.12, 0.003, 0.018, "wool_rug", "05_Furniture_Soft_Decor", uv_scale=0.85, bevel=0.005)

    # 2) Sculpted B&B Italia Camaleonda Sofa pushed back near East Window (ZERO center coffee table!)
    sx0, sx1 = 14.34, 15.40
    make_contact_ao("Camaleonda_Main", sx0, sx1 + 0.06, 2.18, 5.76, pad=0.18, z=0.019)
    module_ys = [(2.46, 3.41), (3.43, 4.38), (4.40, 5.35)]
    for mi, (my0, my1) in enumerate(module_ys):
        make_box(f"Camaleonda_BaseFeet_{mi}", sx0 + 0.08, sx1 - 0.08, my0 + 0.08, my1 - 0.08, 0.018, 0.065, "dark_bronze_frame", "05_Furniture_Soft_Decor")
        make_tufted_camaleonda_cushion(f"Camaleonda_Seat_{mi}", sx0, sx1, my0, my1, 0.065, 0.41, nx_tufts=3, ny_tufts=3)
        make_tufted_camaleonda_cushion(f"Camaleonda_Back_{mi}", 15.04, 15.44, my0 + 0.02, my1 - 0.02, 0.39, 0.77, nx_tufts=2, ny_tufts=3)
        # Signature Camaleonda antique-bronze carabiner tie-rings on front seam
        for ry in (my0 + 0.31, my1 - 0.31):
            make_cylinder(f"Camaleonda_TieRing_{mi}_{ry:.2f}", (sx0 - 0.005, ry, 0.22), 0.016, 0.008, "antique_bronze", "05_Furniture_Soft_Decor", segments=16, rot_euler=(0, math.pi * 0.5, 0))

    # South Bolster Armrest + Angled Throw Cushions
    make_tufted_camaleonda_cushion("Camaleonda_SouthArm", sx0 + 0.02, 15.42, 2.16, 2.46, 0.065, 0.63, nx_tufts=3, ny_tufts=2)
    make_tufted_camaleonda_cushion("Camaleonda_Pillow_Cognac", 14.72, 15.04, 2.52, 2.98, 0.40, 0.69, nx_tufts=1, ny_tufts=1, mat_key="cognac_leather")
    make_tufted_camaleonda_cushion("Camaleonda_Pillow_Cashmere", 14.74, 15.05, 4.78, 5.26, 0.40, 0.68, nx_tufts=1, ny_tufts=1, mat_key="taupe_cashmere")

    # Matching Detached Tufted Camaleonda Chaise Ottoman (draped with soft-pleated cashmere blanket in v3!)
    ox0, ox1, oy0, oy1 = 13.34, 14.24, 4.46, 5.35
    make_contact_ao("Camaleonda_Ottoman", ox0, ox1, oy0, oy1, pad=0.14, z=0.019)
    make_tufted_camaleonda_cushion("Camaleonda_Ottoman", ox0, ox1, oy0, oy1, 0.06, 0.40, nx_tufts=3, ny_tufts=3)

    # North Cantilevered American Black Walnut Architectural Tray + Art Books + Designer Oluce Mushroom Lamp
    make_box("Camaleonda_WalnutTray", sx0 + 0.02, 15.38, 5.35, 5.82, 0.23, 0.285, "black_walnut", "05_Furniture_Soft_Decor", uv_scale=1.0, bevel=0.01)
    make_box("Camaleonda_WalnutPlinth", 14.52, 15.22, 5.40, 5.74, 0.018, 0.23, "black_walnut", "05_Furniture_Soft_Decor", uv_scale=1.0)
    make_box("Camaleonda_ArtBook1", 14.50, 14.84, 5.44, 5.72, 0.285, 0.315, "ivory_linen", "05_Furniture_Soft_Decor", bevel=0.004)
    make_box("Camaleonda_ArtBook2", 14.53, 14.81, 5.47, 5.69, 0.315, 0.338, "cognac_leather", "05_Furniture_Soft_Decor", bevel=0.004)
    # Glowing Antique-Brass Mushroom Lamp on side tray
    make_cylinder("Living_MushroomLamp_Base", (15.10, 5.58, 0.38), 0.055, 0.19, "antique_bronze", "05_Furniture_Soft_Decor", segments=24, r2=0.025)
    make_cylinder("Living_MushroomLamp_Glow", (15.10, 5.58, 0.48), 0.125, 0.03, "alabaster_glow", "05_Furniture_Soft_Decor", segments=28)
    make_cylinder("Living_MushroomLamp_Dome", (15.10, 5.58, 0.51), 0.135, 0.075, "antique_bronze", "05_Furniture_Soft_Decor", segments=28, r2=0.04, bevel=0.015)

    # 3) SE Curved Glass Designer Lounge Corner: Curved Molded Walnut & Cognac Leather Chair + Ottoman + Brass Arc Floor Lamp + Botanical Olive Tree
    lcx, lcy = 14.28, 1.15
    lang = math.radians(138.0)
    make_contact_ao("SE_LoungeChair", lcx - 0.42, lcx + 0.42, lcy - 0.42, lcy + 0.42, pad=0.14)
    # 5-star bronze swivel base
    for si in range(5):
        sa = lang + si * (2.0 * math.pi / 5.0)
        make_curved_tube(
            f"Lounge_StarLeg_{si}",
            [(lcx, lcy, 0.11, 0.020), (lcx + math.cos(sa) * 0.30, lcy + math.sin(sa) * 0.30, 0.02, 0.012)],
            "antique_bronze",
            "05_Furniture_Soft_Decor",
            radial_segs=8,
        )
    make_cylinder("Lounge_Stem", (lcx, lcy, 0.18), 0.024, 0.18, "dark_bronze_frame", "05_Furniture_Soft_Decor", segments=14)
    # Curved U-cradle molded walnut shell + plush cognac saddle-leather cushions
    for (tag, lx, lz, sx, sy, sz, mat_k, pitch) in [
        ("SeatWalnut", 0.03, 0.28, 0.62, 0.74, 0.06, "black_walnut", -0.14),
        ("SeatLeather", 0.04, 0.35, 0.58, 0.68, 0.12, "cognac_leather", -0.14),
        ("BackWalnut", -0.24, 0.54, 0.07, 0.72, 0.42, "black_walnut", -0.26),
        ("BackLeather", -0.19, 0.55, 0.11, 0.64, 0.36, "cognac_leather", -0.26),
        ("HeadWalnut", -0.32, 0.84, 0.06, 0.56, 0.22, "black_walnut", -0.20),
        ("HeadLeather", -0.27, 0.84, 0.09, 0.50, 0.19, "cognac_leather", -0.20),
    ]:
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(sx, sy, sz) * 0.32, segments=3, affect='EDGES')
        mesh = bpy.data.meshes.new(f"ELounge_{tag}")
        bm.to_mesh(mesh)
        bm.free()
        for p in mesh.polygons:
            p.use_smooth = True
        obj = bpy.data.objects.new(f"ELounge_{tag}", mesh)
        obj.location = (lcx + lx * math.cos(lang), lcy + lx * math.sin(lang), lz)
        obj.rotation_euler = Euler((0.0, pitch, lang), 'XYZ')
        link_obj(obj, "05_Furniture_Soft_Decor")
        bpy.context.view_layer.update()
        assign_mat(obj, mat_k, uv_scale=0.6)

    # Round Nero Marquina drink side table + Overarching Brushed-Brass Arc Floor Lamp
    make_cylinder("Lounge_NeroSideTable_Base", (14.92, 0.72, 0.22), 0.13, 0.44, "nero_marquina", "04_Millwork_Walnut_Stone", segments=28, r2=0.09)
    make_cylinder("Lounge_NeroSideTable_Top", (14.92, 0.72, 0.45), 0.22, 0.028, "nero_marquina", "04_Millwork_Walnut_Stone", segments=36, bevel=0.008)
    make_cylinder("Lounge_ArcLamp_MarbleFoot", (14.95, 1.58, 0.14), 0.14, 0.28, "nero_marquina", "04_Millwork_Walnut_Stone", segments=28)
    make_curved_tube(
        "Lounge_ArcLamp_Stem",
        [
            (14.95, 1.58, 0.28, 0.015),
            (14.92, 1.54, 1.45, 0.013),
            (14.68, 1.38, 1.98, 0.010),
            (14.36, 1.18, 1.88, 0.008),
        ],
        "antique_bronze",
        "05_Furniture_Soft_Decor",
        radial_segs=10,
    )
    make_cylinder("Lounge_ArcLamp_Shade", (14.36, 1.18, 1.83), 0.14, 0.09, "antique_bronze", "05_Furniture_Soft_Decor", segments=28, r2=0.05)
    make_cylinder("Lounge_ArcLamp_Bulb", (14.36, 1.18, 1.80), 0.10, 0.03, "alabaster_glow", "05_Furniture_Soft_Decor", segments=24)

    # True Multi-Branch Botanical Black Olive Tree inside Curved SE Glass Corner!
    build_botanical_olive_tree("Tree_Living_CurvedSE", 15.52, 0.96, scale=1.08, seed=101)

    # 4) Museum-Grade West 110-Inch Cinema Feature Wall (x = 9.91 .. 10.48, y = 1.05 .. 6.62)
    # 360° 2700K indirect halo wash + Roman Travertine sub-frame + beveled Milky Plaster monolith
    make_box("TVWall_HaloLED", 9.91, 9.95, 2.08, 5.62, 0.68, 2.50, "led_2700k", "04_Millwork_Walnut_Stone")
    make_box("TVWall_TravertineBacking", 9.95, 10.02, 2.02, 5.68, 0.62, 2.56, "travertine", "04_Millwork_Walnut_Stone", uv_scale=1.6, bevel=0.015)
    make_box("TVWall_PlasterMonolith", 10.02, 10.09, 2.16, 5.54, 0.68, 2.50, "milky_plaster", "04_Millwork_Walnut_Stone", uv_scale=1.8, bevel=0.02)

    # True 110-Inch Black-Velvet Bezel ALR Projection Screen + Fitted Atmospheric River Dusk Artwork!
    sy0, sy1, sz0, sz1 = 2.63, 5.07, 0.90, 2.27
    make_box("TVWall_110Screen_Bezel", 10.09, 10.125, sy0 - 0.028, sy1 + 0.028, sz0 - 0.028, sz1 + 0.028, "dark_bronze_frame", "04_Millwork_Walnut_Stone", bevel=0.005)
    make_fitted_vertical_panel("TVWall_110Screen_Canvas", (10.128, sy0), (10.128, sy1), sz0, sz1, "alr_screen", "04_Millwork_Walnut_Stone")

    # South 3D Curved-Fluted American Black Walnut Architectural Tower + Razor Bronze LED Channel
    make_box("TVWall_SouthTower_Core", 9.91, 10.10, 1.08, 2.02, 0.0, 2.74, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.1)
    for fi in range(16):
        fy = 1.11 + fi * 0.056
        if fi == 8:
            make_box("TVWall_SouthTower_RazorLED", 10.07, 10.11, fy - 0.015, fy + 0.015, 0.52, 2.66, "led_2700k", "04_Millwork_Walnut_Stone")
        else:
            make_cylinder(f"TVWall_SouthFlute_{fi}", (10.10, fy, 1.37), 0.024, 2.74, "black_walnut", "04_Millwork_Walnut_Stone", segments=12, bevel=0.0)

    # North Smoked-Glass & Brushed-Bronze Illuminated Collector Vitrine + Fluted Walnut Pier
    make_box("TVWall_NorthVitrine_Case", 9.91, 10.30, 5.68, 6.56, 0.46, 2.74, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.1)
    make_box("TVWall_NorthVitrine_BackViola", 9.93, 9.96, 5.73, 6.51, 0.50, 2.68, "calacatta_viola", "04_Millwork_Walnut_Stone", uv_scale=1.4)
    for vs in range(4):
        vz = 0.88 + vs * 0.44
        make_box(f"TVWall_VitrineShelf_{vs}", 9.96, 10.27, 5.73, 6.51, vz, vz + 0.022, "black_walnut", "04_Millwork_Walnut_Stone")
        make_box(f"TVWall_VitrineLED_{vs}", 9.97, 10.01, 5.76, 6.48, vz + 0.022, vz + 0.036, "led_2700k", "04_Millwork_Walnut_Stone")
        make_cylinder(f"TVWall_VitrineArt_{vs}", (10.12, 6.02 + (vs % 2) * 0.22, vz + 0.13), 0.065, 0.21, "travertine" if vs % 2 == 0 else "antique_bronze", "05_Furniture_Soft_Decor", segments=20, r2=0.04)
    make_box("TVWall_Vitrine_SmokedGlass", 10.285, 10.308, 5.71, 6.53, 0.49, 2.70, "smoked_glass", "03_Windows_Doors_Glass")

    # Two-Tier Mitered Nero Marquina Marble & Slatted Black Walnut Cantilevered AV Console
    make_contact_ao("TVWall_Console", 9.92, 10.50, 1.25, 6.45, pad=0.14)
    make_box("TVWall_Console_NeroPlinth", 9.92, 10.50, 1.25, 5.20, 0.13, 0.23, "nero_marquina", "04_Millwork_Walnut_Stone", uv_scale=1.5, bevel=0.008)
    make_box("TVWall_Console_UnderLED_S", 9.94, 10.34, 1.32, 5.14, 0.112, 0.13, "led_2700k", "04_Millwork_Walnut_Stone")
    make_box("TVWall_Console_UnderLED_N", 9.94, 10.32, 5.20, 6.46, 0.215, 0.23, "led_2700k", "04_Millwork_Walnut_Stone")
    make_box("TVWall_Console_WalnutBox", 9.92, 10.46, 2.38, 6.54, 0.23, 0.46, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.1, bevel=0.008)
    make_box("TVWall_Console_BronzeReveal", 10.46, 10.472, 2.40, 6.52, 0.34, 0.354, "antique_bronze", "04_Millwork_Walnut_Stone")


# ==============================================================================
# 8. STEAM-BENT SCULPTED DINING ROOM & BARISTA/WINE OPEN KITCHEN
# ==============================================================================
def build_sculpted_dining_chair(name, cx, cy, face_ang):
    """Builds a Minotti/Poliform-inspired steam-bent curved walnut horseshoe armchair + saddle cognac leather & bouclé seat!"""
    ca, sa = math.cos(face_ang), math.sin(face_ang)

    def wpt(lx, ly, lz):
        return (cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, lz)

    # Continuous curved steam-bent walnut horseshoe arm & backrest rail!
    rail_pts = []
    for k in range(13):
        ang = -0.78 * math.pi + (1.56 * math.pi * k) / 12.0
        # Sweeps from front-left arm (+0.16, +0.24) around curved back (-0.23, 0) to front-right arm (+0.16, -0.24)
        lx = -0.04 - 0.20 * math.cos(ang * 0.65) if abs(ang) < 1.2 else 0.14
        lx = 0.15 * math.cos(ang + math.pi) - 0.06
        ly = 0.255 * math.sin(ang + math.pi)
        lz = 0.75 - 0.08 * (abs(k - 6) / 6.0) ** 1.6
        rail_pts.append((*wpt(lx, ly, lz), 0.021))
    make_curved_tube(f"{name}_BentWalnutRail", rail_pts, "black_walnut", "05_Furniture_Soft_Decor", radial_segs=10)

    # Curved cognac saddle-leather backrest band inside the walnut horseshoe
    back_pts = []
    for k in range(9):
        ang = -0.52 * math.pi + (1.04 * math.pi * k) / 8.0
        lx = -0.18 * math.cos(ang * 0.7) - 0.02
        ly = 0.23 * math.sin(ang)
        back_pts.append((*wpt(lx, ly, 0.66), 0.042))
    make_curved_tube(f"{name}_CognacSling", back_pts, "cognac_leather", "05_Furniture_Soft_Decor", radial_segs=8)

    # Contoured bouclé seat cushion + walnut seat frame
    for (sub, sz0, sz1, r_s, mat_k) in [("SeatFrame", 0.41, 0.44, 0.235, "black_walnut"), ("SeatBoucle", 0.44, 0.495, 0.228, "cream_boucle")]:
        make_cylinder(f"{name}_{sub}", wpt(0.01, 0.0, (sz0 + sz1) * 0.5), r_s, sz1 - sz0, mat_k, "05_Furniture_Soft_Decor", segments=28, bevel=0.018)

    # 4 splayed tapered walnut legs + antique-bronze sabots
    for li, (lx, ly, splay_x, splay_y) in enumerate([
        (0.16, 0.18, 0.19, 0.20),
        (0.16, -0.18, 0.19, -0.20),
        (-0.16, 0.18, -0.21, 0.21),
        (-0.16, -0.18, -0.21, -0.21),
    ]):
        p_top = wpt(lx, ly, 0.42)
        p_mid = wpt(splay_x, splay_y, 0.07)
        p_bot = wpt(splay_x * 1.02, splay_y * 1.02, 0.002)
        make_curved_tube(f"{name}_Leg_{li}", [(*p_top, 0.020), (*p_mid, 0.013)], "black_walnut", "05_Furniture_Soft_Decor", radial_segs=10)
        make_curved_tube(f"{name}_Sabot_{li}", [(*p_mid, 0.013), (*p_bot, 0.011)], "antique_bronze", "05_Furniture_Soft_Decor", radial_segs=10)


def build_dining_and_open_kitchen():
    tx, ty = 13.15, 8.55
    make_contact_ao("Dining_Set", tx - 1.25, tx + 1.25, ty - 1.25, ty + 1.25, pad=0.20)

    # 1) 1.80m Reverse-Knife-Edge Calacatta Viola Round Dining Table + Sculptural Interlocking Walnut & Brass Base
    make_cylinder("Dining_ViolaTop", (tx, ty, 0.752), 0.90, 0.028, "calacatta_viola", "04_Millwork_Walnut_Stone", segments=64, r2=0.91, uv_scale=1.8, bevel=0.010)
    make_cylinder("Dining_WalnutSubTop", (tx, ty, 0.722), 0.84, 0.032, "black_walnut", "04_Millwork_Walnut_Stone", segments=56, r2=0.89)
    make_cylinder("Dining_LazySusan", (tx, ty, 0.778), 0.43, 0.022, "calacatta_viola", "04_Millwork_Walnut_Stone", segments=48, uv_scale=1.5, bevel=0.008)
    # Sculpted travertine centerpiece vessel + olive branches + full 6-place tableware setting!
    make_cylinder("Dining_CenterVase", (tx, ty, 0.86), 0.10, 0.15, "travertine", "05_Furniture_Soft_Decor", segments=28, r2=0.065, bevel=0.01)
    make_cylinder("Dining_PedestalFoot", (tx, ty, 0.018), 0.45, 0.032, "antique_bronze", "04_Millwork_Walnut_Stone", segments=48)
    for fi in range(3):
        fang = fi * (2.0 * math.pi / 3.0) + 0.35
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(0.72, 0.085, 0.68), verts=bm.verts)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.035, segments=3, affect='EDGES')
        mesh = bpy.data.meshes.new(f"Dining_BaseFin_{fi}")
        bm.to_mesh(mesh)
        bm.free()
        for p in mesh.polygons:
            p.use_smooth = True
        fin = bpy.data.objects.new(f"Dining_BaseFin_{fi}", mesh)
        fin.location = (tx + math.cos(fang) * 0.09, ty + math.sin(fang) * 0.09, 0.37)
        fin.rotation_euler = (0.0, 0.0, fang)
        link_obj(fin, "04_Millwork_Walnut_Stone")
        bpy.context.view_layer.update()
        assign_mat(fin, "black_walnut", uv_scale=1.0)

    for ci in range(6):
        cang = ci * (math.pi / 3.0) + math.pi / 6.0
        build_sculpted_dining_chair(f"DiningChair_{ci}", tx + math.cos(cang) * 1.18, ty + math.sin(cang) * 1.18, cang + math.pi)
        # Stoneware charger plate + smoked-glass wine goblet at each seat!
        px, py = tx + math.cos(cang) * 0.68, ty + math.sin(cang) * 0.68
        make_cylinder(f"Dining_Plate_{ci}", (px, py, 0.772), 0.135, 0.012, "matte_ceramic", "05_Furniture_Soft_Decor", segments=28, bevel=0.004)
        gx, gy = px + math.cos(cang + 0.45) * 0.17, py + math.sin(cang + 0.45) * 0.17
        make_cylinder(f"Dining_GobletStem_{ci}", (gx, gy, 0.81), 0.005, 0.08, "smoked_glass", "03_Windows_Doors_Glass", segments=10, bevel=0.0)
        make_cylinder(f"Dining_GobletBowl_{ci}", (gx, gy, 0.87), 0.028, 0.065, "smoked_glass", "03_Windows_Doors_Glass", segments=16, r2=0.036, bevel=0.0)

    # 2) West Dining Architectural Feature Wall & Buffet Credenza (backed against New Storage Room x=9.80!)
    make_box("Dining_WestWalnutCladding", 9.91, 9.96, 6.82, 8.72, 0.045, 2.74, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.1)
    make_framed_artwork("Art_Dining_West", (9.96, 7.92), 0.0, 0.92, 1.18, 1.66)
    make_contact_ao("Dining_Sideboard", 9.92, 10.42, 6.95, 8.70, pad=0.12)
    make_box("Dining_Sideboard_Cab", 9.94, 10.40, 6.98, 8.68, 0.20, 0.83, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.1, bevel=0.008)
    make_box("Dining_Sideboard_Viola", 9.94, 10.42, 6.97, 8.69, 0.83, 0.87, "calacatta_viola", "04_Millwork_Walnut_Stone", uv_scale=1.5, bevel=0.006)
    make_box("Dining_Sideboard_LED", 9.95, 10.28, 7.04, 8.62, 0.17, 0.20, "led_2700k", "04_Millwork_Walnut_Stone")
    build_botanical_olive_tree("Tree_Dining_East", 16.02, 9.78, scale=0.96, seed=202)

    # 3) 5.4m Open Kitchen: Calacatta Viola Waterfall Island + Sculpted Bar Stools + Barista & Smoked-Glass Wine Wall
    ix0, ix1, iy0, iy1 = 12.42, 15.38, 11.45, 12.40
    make_contact_ao("Kitchen_Island", ix0, ix1, iy0 - 0.35, iy1, pad=0.18)
    make_box("Kitchen_Island_Core", ix0 + 0.07, ix1 - 0.07, iy0 + 0.16, iy1 - 0.04, 0.045, 0.86, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.1)
    make_box("Kitchen_Island_ToeLED", ix0 + 0.12, ix1 - 0.12, iy0 + 0.14, iy1 - 0.06, 0.015, 0.045, "led_2700k", "04_Millwork_Walnut_Stone")
    make_box("Kitchen_Island_BronzeReveal", ix0 + 0.065, ix1 - 0.065, iy0 + 0.155, iy1 - 0.035, 0.84, 0.86, "antique_bronze", "04_Millwork_Walnut_Stone")
    make_box("Kitchen_Island_ViolaTop", ix0, ix1, iy0 + 0.11, iy1, 0.86, 0.92, "calacatta_viola", "04_Millwork_Walnut_Stone", uv_scale=1.8, bevel=0.008)
    make_box("Kitchen_Island_ViolaFallW", ix0, ix0 + 0.065, iy0 + 0.11, iy1, 0.002, 0.86, "calacatta_viola", "04_Millwork_Walnut_Stone", uv_scale=1.8, bevel=0.006)
    make_box("Kitchen_Island_ViolaFallE", ix1 - 0.065, ix1, iy0 + 0.11, iy1, 0.002, 0.86, "calacatta_viola", "04_Millwork_Walnut_Stone", uv_scale=1.8, bevel=0.006)
    make_box("Kitchen_Island_WalnutBar", ix0 + 0.22, ix1 - 0.16, iy0 - 0.18, iy0 + 0.22, 0.74, 0.80, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.1, bevel=0.010)
    # Fruit bowl on island
    make_cylinder("Kitchen_Island_Bowl", (14.45, 11.95, 0.96), 0.16, 0.08, "travertine", "05_Furniture_Soft_Decor", segments=28, r2=0.10, bevel=0.01)

    for si in range(3):
        sx = 12.95 + si * 0.84
        sy = iy0 - 0.30
        make_cylinder(f"BarStool_Seat_{si}", (sx, sy, 0.64), 0.19, 0.065, "cognac_leather", "05_Furniture_Soft_Decor", segments=24, bevel=0.02)
        make_curved_tube(
            f"BarStool_CurvedBack_{si}",
            [(sx - 0.18, sy + 0.04, 0.72, 0.024), (sx, sy - 0.17, 0.78, 0.032), (sx + 0.18, sy + 0.04, 0.72, 0.024)],
            "black_walnut",
            "05_Furniture_Soft_Decor",
            radial_segs=8,
        )
        make_cylinder(f"BarStool_FootRing_{si}", (sx, sy, 0.22), 0.16, 0.014, "antique_bronze", "05_Furniture_Soft_Decor", segments=24)
        for (dx, dy) in [(-0.14, -0.14), (0.14, -0.14), (-0.14, 0.14), (0.14, 0.14)]:
            make_curved_tube(f"BarStool_Leg_{si}_{dx:.2f}_{dy:.2f}", [(sx + dx * 0.85, sy + dy * 0.85, 0.61, 0.015), (sx + dx * 1.15, sy + dy * 1.15, 0.002, 0.011)], "black_walnut", "05_Furniture_Soft_Decor", radial_segs=8)

    # West Cooktop + North Workstation Sink L-Counter
    make_box("Kitchen_WestBaseCab", 11.38, 12.02, 10.65, 13.84, 0.045, 0.86, "matte_cream_lacquer", "04_Millwork_Walnut_Stone", bevel=0.005)
    make_box("Kitchen_WestToeKick", 11.38, 11.96, 10.65, 13.84, 0.0, 0.045, "dark_bronze_frame", "04_Millwork_Walnut_Stone")
    make_box("Kitchen_WestViolaCounter", 11.38, 12.05, 10.65, 13.84, 0.86, 0.90, "calacatta_viola", "04_Millwork_Walnut_Stone", uv_scale=1.6, bevel=0.005)
    make_box("Kitchen_WestUpperCab", 11.38, 11.76, 10.65, 13.84, 1.58, 2.75, "matte_cream_lacquer", "04_Millwork_Walnut_Stone", bevel=0.005)
    make_box("Kitchen_WestBacksplash", 11.38, 11.42, 10.65, 13.84, 0.90, 1.58, "calacatta_viola", "04_Millwork_Walnut_Stone", uv_scale=1.6)
    make_box("Kitchen_WestUnderLED", 11.68, 11.74, 10.70, 13.78, 1.56, 1.58, "led_2700k", "04_Millwork_Walnut_Stone")
    make_box("Kitchen_InductionHob", 11.50, 11.95, 11.75, 12.55, 0.90, 0.908, "appliance_black_glass", "04_Millwork_Walnut_Stone")
    # Staub-style matte-black cast-iron Dutch oven + brass knob on induction hob!
    make_cylinder("Kitchen_DutchOven", (11.72, 12.15, 0.97), 0.125, 0.12, "dark_bronze_frame", "05_Furniture_Soft_Decor", segments=24, bevel=0.01)
    make_cylinder("Kitchen_DutchKnob", (11.72, 12.15, 1.04), 0.022, 0.02, "antique_bronze", "05_Furniture_Soft_Decor", segments=16)

    # North Sink Run + Curved High-Arc Gooseneck Faucet
    make_box("Kitchen_NorthSinkCab", 12.02, 14.30, 13.22, 13.84, 0.045, 0.86, "matte_cream_lacquer", "04_Millwork_Walnut_Stone", bevel=0.005)
    make_box("Kitchen_NorthSinkCounter", 12.02, 14.30, 13.20, 13.84, 0.86, 0.90, "calacatta_viola", "04_Millwork_Walnut_Stone", uv_scale=1.6)
    make_box("Kitchen_SinkBasin", 12.58, 13.38, 13.32, 13.72, 0.86, 0.903, "nero_marquina", "04_Millwork_Walnut_Stone")
    make_curved_tube(
        "Kitchen_GooseneckFaucet",
        [(12.98, 13.76, 0.90, 0.016), (12.98, 13.76, 1.18, 0.014), (12.98, 13.62, 1.24, 0.012), (12.98, 13.52, 1.10, 0.013)],
        "antique_bronze",
        "04_Millwork_Walnut_Stone",
        radial_segs=10,
    )

    # Balcony B Recessed Full-Height Black Walnut Appliance, Fridge & Stocked Smoked-Glass Wine Wall
    make_box("Kitchen_TallWalnutBank", 14.32, 15.82, 14.02, 14.64, 0.0, 2.76, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.1, bevel=0.006)
    make_box("Kitchen_Oven_Top", 14.44, 15.04, 14.00, 14.035, 1.32, 1.78, "appliance_black_glass", "04_Millwork_Walnut_Stone")
    make_box("Kitchen_Oven_Bot", 14.44, 15.04, 14.00, 14.035, 0.78, 1.26, "appliance_black_glass", "04_Millwork_Walnut_Stone")
    make_box("Kitchen_OvenHandle_T", 14.50, 14.98, 13.975, 13.995, 1.72, 1.74, "antique_bronze", "04_Millwork_Walnut_Stone")
    make_box("Kitchen_OvenHandle_B", 14.50, 14.98, 13.975, 13.995, 1.20, 1.22, "antique_bronze", "04_Millwork_Walnut_Stone")
    make_cylinder("Kitchen_FridgePull_L", (15.40, 13.99, 1.35), 0.010, 0.95, "antique_bronze", "04_Millwork_Walnut_Stone", segments=12)
    make_cylinder("Kitchen_FridgePull_R", (15.48, 13.99, 1.35), 0.010, 0.95, "antique_bronze", "04_Millwork_Walnut_Stone", segments=12)

    make_box("Kitchen_WineCab_Case", 15.84, 16.56, 14.06, 14.64, 0.0, 2.76, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.1)
    for ws in range(4):
        wz = 0.65 + ws * 0.48
        make_box(f"Kitchen_WineShelf_{ws}", 15.88, 16.52, 14.10, 14.58, wz, wz + 0.024, "black_walnut", "04_Millwork_Walnut_Stone")
        make_box(f"Kitchen_WineLED_{ws}", 15.90, 16.50, 14.52, 14.57, wz + 0.024, wz + 0.04, "led_2700k", "04_Millwork_Walnut_Stone")
        # Stocked wine bottles on shelves!
        for bi in range(4):
            bx = 15.97 + bi * 0.14
            make_cylinder(f"WineBottle_{ws}_{bi}", (bx, 14.32, wz + 0.14), 0.036, 0.23, "wine_bottle", "05_Furniture_Soft_Decor", segments=14, r2=0.016)
    make_box("Kitchen_WineGlassDoor", 15.85, 16.55, 14.02, 14.05, 0.08, 2.70, "smoked_glass", "03_Windows_Doors_Glass")


# ==============================================================================
# 9. BOUTIQUE FOYER, DUAL STORAGE ROOMS, ESPORTS SANCTUARY & MASTER SUITE
# ==============================================================================
def build_foyer_and_storage_rooms():
    # Boutique Foyer: Floating backlit walnut coat/shoe wall + Roman Travertine catch-all niche + round halo mirror + sculpted bench
    make_box("Foyer_FloatingShoeCab", 3.44, 5.62, 8.83, 9.24, 0.20, 2.52, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.1, bevel=0.006)
    make_box("Foyer_TravertineNiche", 3.92, 5.26, 8.86, 9.25, 0.94, 1.40, "travertine", "04_Millwork_Walnut_Stone", uv_scale=1.2)
    make_box("Foyer_NicheLED", 3.95, 5.23, 9.15, 9.22, 1.37, 1.40, "led_2700k", "04_Millwork_Walnut_Stone")
    make_box("Foyer_BotLED", 3.48, 5.58, 8.88, 9.18, 0.17, 0.20, "led_2700k", "04_Millwork_Walnut_Stone")
    make_cylinder("Foyer_NicheTray", (4.55, 9.08, 0.96), 0.13, 0.025, "antique_bronze", "05_Furniture_Soft_Decor", segments=24)

    # North Foyer Wall: Round Halo-Lit Dressing Mirror + Sculpted Walnut & Bouclé Bench + Gallery Art
    make_cylinder("Foyer_MirrorHalo", (4.50, 10.46, 1.54), 0.42, 0.018, "led_2700k", "04_Millwork_Walnut_Stone", segments=40, rot_euler=(math.pi * 0.5, 0, 0))
    make_cylinder("Foyer_MirrorGlass", (4.50, 10.44, 1.54), 0.40, 0.020, "mirror", "04_Millwork_Walnut_Stone", segments=40, rot_euler=(math.pi * 0.5, 0, 0))
    make_contact_ao("Foyer_Bench", 3.85, 5.15, 10.04, 10.44, pad=0.10)
    make_box("Foyer_Bench_Walnut", 3.85, 5.15, 10.06, 10.44, 0.26, 0.33, "black_walnut", "05_Furniture_Soft_Decor", bevel=0.012)
    make_cylinder("Foyer_Bench_LegL", (4.02, 10.25, 0.13), 0.032, 0.26, "black_walnut", "05_Furniture_Soft_Decor", segments=16)
    make_cylinder("Foyer_Bench_LegR", (4.98, 10.25, 0.13), 0.032, 0.26, "black_walnut", "05_Furniture_Soft_Decor", segments=16)
    make_tufted_camaleonda_cushion("Foyer_Bench_Cushion", 3.87, 5.13, 10.08, 10.42, 0.33, 0.44, nx_tufts=3, ny_tufts=1)

    # 800 库 & 新建储物间 interior backlit walnut storage shelves + storage boxes
    for tier in range(4):
        tz = 0.45 + tier * 0.52
        make_box(f"Storage800_NShelf_{tier}", 3.32, 5.72, 8.28, 8.66, tz, tz + 0.03, "black_walnut", "04_Millwork_Walnut_Stone")
        make_box(f"Storage800_SShelf_{tier}", 3.32, 5.72, 7.04, 7.42, tz, tz + 0.03, "black_walnut", "04_Millwork_Walnut_Stone")
        make_box(f"NewStorage_EShelf_{tier}", 9.24, 9.68, 7.44, 8.66, tz, tz + 0.03, "black_walnut", "04_Millwork_Walnut_Stone")
        make_box(f"NewStorage_NShelf_{tier}", 8.42, 9.24, 8.28, 8.66, tz, tz + 0.03, "black_walnut", "04_Millwork_Walnut_Stone")
        if tier in (1, 2):
            make_box(f"Storage800_Box_{tier}", 3.85, 4.45, 8.32, 8.62, tz + 0.03, tz + 0.26, "ivory_linen", "05_Furniture_Soft_Decor", bevel=0.01)
            make_box(f"NewStorage_Box_{tier}", 9.28, 9.64, 7.75, 8.25, tz + 0.03, tz + 0.26, "ivory_linen", "05_Furniture_Soft_Decor", bevel=0.01)
    make_box("Storage800_LED", 3.40, 5.65, 8.30, 8.36, 2.02, 2.05, "led_2700k", "04_Millwork_Walnut_Stone")
    make_box("NewStorage_LED", 9.25, 9.31, 7.50, 8.60, 2.02, 2.05, "led_2700k", "04_Millwork_Walnut_Stone")


def build_esports_study_room():
    # 1) West 3D Fluted Black Walnut Acoustic Wall + Dual 2700K Razor Light Blades + Pegboard
    make_box("Esports_WestBack", 3.30, 3.33, 10.72, 14.58, 0.045, 2.75, "wall_cap", "04_Millwork_Walnut_Stone")
    n_slats = 26
    sy_step = (14.56 - 10.74) / n_slats
    for si in range(n_slats):
        sy = 10.74 + si * sy_step
        if si in (6, 18):
            make_box(f"Esports_RazorLED_{si}", 3.32, 3.36, sy + 0.01, sy + sy_step - 0.025, 0.78, 2.68, "led_2700k", "04_Millwork_Walnut_Stone")
        else:
            make_box(f"Esports_WalnutSlat_{si}", 3.33, 3.385, sy + 0.01, sy + sy_step - 0.035, 0.045, 2.74, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.1)

    make_box("Esports_Pegboard", 3.385, 3.415, 11.40, 12.42, 1.24, 1.96, "black_walnut", "04_Millwork_Walnut_Stone", bevel=0.006)
    make_box("Esports_DispKB1", 3.415, 3.445, 11.55, 11.92, 1.64, 1.78, "ivory_linen", "05_Furniture_Soft_Decor", bevel=0.005)
    make_box("Esports_DispKB2", 3.415, 3.445, 11.96, 12.33, 1.40, 1.54, "cognac_leather", "05_Furniture_Soft_Decor", bevel=0.005)

    # 2) L-Shaped Cantilevered Floating Black Walnut Desk + Rear Wall-Wash LED
    make_box("Esports_LDesk_West", 3.36, 4.10, 11.12, 14.60, 0.72, 0.77, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.1, bevel=0.010)
    make_box("Esports_LDesk_North", 4.10, 5.56, 13.90, 14.60, 0.72, 0.77, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.1, bevel=0.010)
    make_box("Esports_LDesk_Drawers", 3.40, 4.06, 11.15, 11.68, 0.14, 0.72, "black_walnut", "04_Millwork_Walnut_Stone", bevel=0.008)
    make_box("Esports_DeskLED_W", 3.36, 3.40, 11.18, 14.55, 0.77, 0.79, "led_2700k", "04_Millwork_Walnut_Stone")
    make_box("Esports_DeskLED_N", 4.10, 5.52, 14.56, 14.60, 0.77, 0.79, "led_2700k", "04_Millwork_Walnut_Stone")

    # 3) 49-Inch 32:9 Curved OLED Ultrawide Monitor (with fitted wallpaper!) + Studio Speakers + Water-Cooled Glass PC
    mc_x, mc_y, r_mon = 4.36, 12.82, 0.86
    bm_m = bmesh.new()
    uv_m = bm_m.loops.layers.uv.new("UVMap")
    n_mseg = 14
    cols_b, cols_t = [], []
    for mi in range(n_mseg + 1):
        u = mi / n_mseg
        ang = math.pi - 0.62 + 1.24 * u
        px = mc_x + r_mon * math.cos(ang)
        py = mc_y + r_mon * math.sin(ang)
        cols_b.append(bm_m.verts.new((px, py, 0.94)))
        cols_t.append(bm_m.verts.new((px, py, 1.31)))
    for mi in range(n_mseg):
        f = bm_m.faces.new([cols_b[mi], cols_b[mi + 1], cols_t[mi + 1], cols_t[mi]])
        u0, u1 = mi / n_mseg, (mi + 1) / n_mseg
        for loop, uv in zip(f.loops, [(u0, 0), (u1, 0), (u1, 1), (u0, 1)]):
            loop[uv_m].uv = uv
    mmesh = bpy.data.meshes.new("Esports_49OLED_Screen")
    bm_m.to_mesh(mmesh)
    bm_m.free()
    for p in mmesh.polygons:
        p.use_smooth = True
    mobj = bpy.data.objects.new("Esports_49OLED_Screen", mmesh)
    link_obj(mobj, "05_Furniture_Soft_Decor")
    assign_mat(mobj, "monitor_screen", skip_uv=True)

    make_cylinder("Esports_MonitorArm", (3.46, 12.82, 0.92), 0.022, 0.34, "dark_bronze_frame", "05_Furniture_Soft_Decor", segments=14)
    # Dual Genelec-style desktop studio monitor speakers
    for sy_spk in (12.12, 13.52):
        make_box(f"Esports_StudioSpk_{sy_spk:.2f}", 3.52, 3.68, sy_spk - 0.08, sy_spk + 0.08, 0.80, 1.04, "dark_bronze_frame", "05_Furniture_Soft_Decor", bevel=0.025)
    make_box("Esports_LeatherDeskPad", 3.60, 4.04, 12.30, 13.34, 0.77, 0.776, "cognac_leather", "05_Furniture_Soft_Decor")
    make_box("Esports_CustomKB", 3.72, 3.88, 12.56, 12.96, 0.776, 0.798, "ivory_linen", "05_Furniture_Soft_Decor", bevel=0.005)
    make_cylinder("Esports_Mouse", (3.80, 13.12, 0.788), 0.032, 0.026, "matte_ceramic", "05_Furniture_Soft_Decor", segments=16)

    # Detailed Panoramic White Tempered-Glass Water-Cooled PC ("海景房水冷主机")
    make_box("Esports_PC_RearFrame", 4.16, 4.24, 14.06, 14.52, 0.77, 1.25, "matte_ceramic", "05_Furniture_Soft_Decor", bevel=0.005)
    make_box("Esports_PC_TopRad", 4.16, 4.46, 14.06, 14.52, 1.20, 1.25, "matte_ceramic", "05_Furniture_Soft_Decor", bevel=0.005)
    make_box("Esports_PC_BotPSU", 4.16, 4.46, 14.06, 14.52, 0.77, 0.84, "matte_ceramic", "05_Furniture_Soft_Decor", bevel=0.005)
    make_box("Esports_PC_GPU", 4.26, 4.38, 14.14, 14.44, 0.86, 0.98, "dark_bronze_frame", "05_Furniture_Soft_Decor", bevel=0.006)
    make_cylinder("Esports_PC_AIOGlow", (4.26, 14.32, 1.08), 0.045, 0.035, "led_2700k", "05_Furniture_Soft_Decor", segments=24, rot_euler=(0, math.pi * 0.5, 0))
    for rf in range(3):
        make_cylinder(f"Esports_PC_FanGlow_{rf}", (4.22, 14.15 + rf * 0.14, 1.04), 0.052, 0.015, "alabaster_glow", "05_Furniture_Soft_Decor", segments=20, rot_euler=(0, math.pi * 0.5, 0))
    make_box("Esports_PC_GlassFront", 4.445, 4.465, 14.07, 14.51, 0.84, 1.20, "river_glass", "03_Windows_Doors_Glass")
    make_box("Esports_PC_GlassSide", 4.24, 4.45, 14.055, 14.072, 0.84, 1.20, "river_glass", "03_Windows_Doors_Glass")

    # Sculpted Walnut-Back Cream Leather Ergonomic Chair
    make_contact_ao("Esports_Chair", 4.14, 4.74, 12.52, 13.12, pad=0.10)
    for si in range(5):
        sa = si * (2.0 * math.pi / 5.0)
        make_curved_tube(f"Esports_ChairLeg_{si}", [(4.42, 12.82, 0.09, 0.018), (4.42 + math.cos(sa) * 0.28, 12.82 + math.sin(sa) * 0.28, 0.02, 0.012)], "antique_bronze", "05_Furniture_Soft_Decor", radial_segs=8)
    make_cylinder("Esports_ChairGas", (4.42, 12.82, 0.24), 0.024, 0.30, "dark_bronze_frame", "05_Furniture_Soft_Decor", segments=14)
    make_box("Esports_ChairSeat", 4.16, 4.66, 12.56, 13.08, 0.42, 0.50, "ivory_linen", "05_Furniture_Soft_Decor", bevel=0.038)
    make_box("Esports_ChairBack", 4.58, 4.70, 12.58, 13.06, 0.48, 1.20, "ivory_linen", "05_Furniture_Soft_Decor", bevel=0.04)
    make_box("Esports_ChairWalnutBack", 4.66, 4.73, 12.60, 13.04, 0.50, 1.15, "black_walnut", "05_Furniture_Soft_Decor", bevel=0.03)

    # East Tall Smoked-Glass Bookcase + Curved Bouclé Reading Chair + Strelitzia Plant
    make_box("Esports_EastBookcase", 5.68, 6.10, 12.35, 14.60, 0.0, 2.74, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.1)
    for bs in range(4):
        bz = 0.62 + bs * 0.48
        make_box(f"Esports_BookShelf_{bs}", 5.71, 6.06, 12.40, 14.55, bz, bz + 0.025, "black_walnut", "04_Millwork_Walnut_Stone")
        make_box(f"Esports_BookLED_{bs}", 5.73, 5.78, 12.45, 14.50, bz + 0.025, bz + 0.04, "led_2700k", "04_Millwork_Walnut_Stone")
    make_box("Esports_BookGlass", 5.66, 5.685, 12.37, 14.58, 0.08, 2.68, "smoked_glass", "03_Windows_Doors_Glass")
    make_tufted_camaleonda_cushion("Esports_ReadChairSeat", 5.15, 5.78, 11.68, 12.28, 0.10, 0.40, nx_tufts=2, ny_tufts=2)
    make_tufted_camaleonda_cushion("Esports_ReadChairBack", 5.58, 5.84, 11.68, 12.28, 0.38, 0.78, nx_tufts=1, ny_tufts=2)
    build_strelitzia_plant("Plant_Esports_Strelitzia", 5.26, 13.52, scale=0.78, seed=303)


def make_hollow_oval_tub(name, cx, cy):
    """Builds a true thin-rim hollowed ergonomic oval freestanding stone bathtub + warm spa water + walnut bath caddy!"""
    bm = bmesh.new()
    segs = 48
    rings_def = [
        # (z, rx, ry) from outer base -> outer rim -> inner rim -> inner basin floor!
        (0.00, 0.70, 0.36),
        (0.18, 0.77, 0.40),
        (0.56, 0.84, 0.44),
        (0.58, 0.83, 0.435),
        (0.57, 0.78, 0.39),
        (0.24, 0.68, 0.33),
        (0.12, 0.58, 0.27),
    ]
    ring_verts = []
    for (z, rx, ry) in rings_def:
        rv = []
        for i in range(segs):
            ang = (2.0 * math.pi * i) / segs
            rv.append(bm.verts.new((cx + rx * math.cos(ang), cy + ry * math.sin(ang), z)))
        ring_verts.append(rv)

    for r in range(len(ring_verts) - 1):
        for i in range(segs):
            j = (i + 1) % segs
            bm.faces.new([ring_verts[r][i], ring_verts[r][j], ring_verts[r + 1][j], ring_verts[r + 1][i]])
    bm.faces.new(list(reversed(ring_verts[0])))
    bm.faces.new(ring_verts[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    tub = bpy.data.objects.new(name, mesh)
    link_obj(tub, "04_Millwork_Walnut_Stone")
    bpy.context.view_layer.update()
    assign_mat(tub, "matte_ceramic", uv_scale=1.0)

    # Translucent spa water surface inside the hollow cavity + walnut bath caddy tray!
    bm_w = bmesh.new()
    w_verts = [bm_w.verts.new((cx + 0.74 * math.cos(2 * math.pi * i / segs), cy + 0.36 * math.sin(2 * math.pi * i / segs), 0.44)) for i in range(segs)]
    bm_w.faces.new(w_verts)
    wmesh = bpy.data.meshes.new(f"{name}_SpaWater")
    bm_w.to_mesh(wmesh)
    bm_w.free()
    wobj = bpy.data.objects.new(f"{name}_SpaWater", wmesh)
    link_obj(wobj, "03_Windows_Doors_Glass")
    bpy.context.view_layer.update()
    assign_mat(wobj, "spa_water", uv_scale=1.0)

    make_box(f"{name}_WalnutCaddy", cx - 0.12, cx + 0.12, cy - 0.44, cy + 0.44, 0.575, 0.60, "black_walnut", "05_Furniture_Soft_Decor", bevel=0.008)
    make_contact_ao("MasterBath_Tub", cx - 0.75, cx + 0.75, cy - 0.38, cy + 0.38, pad=0.14)


def build_master_suite_and_bedrooms():
    # 1) 24.2㎡ Master Bedroom
    make_box("Master_Rug_Border", 2.42, 5.96, 0.98, 3.96, 0.002, 0.015, "rug_border", "05_Furniture_Soft_Decor", uv_scale=0.9, bevel=0.005)
    make_box("Master_Rug_Field", 2.52, 5.86, 1.08, 3.86, 0.003, 0.018, "wool_rug", "05_Furniture_Soft_Decor", uv_scale=0.85, bevel=0.005)

    # Asymmetric Luxury Hotel Headboard Wall: Fluted Black Walnut + Roman Travertine + Backlit Plaster + Bronze Reading Sconces
    make_box("Master_HB_WalnutS", 6.03, 6.12, 0.30, 1.38, 0.045, 2.74, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.1)
    make_box("Master_HB_WalnutN", 6.03, 6.12, 3.58, 4.68, 0.045, 2.74, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.1)
    for side_y in [0.40, 0.52, 0.64, 0.76, 0.88, 1.00, 1.12, 1.24, 3.68, 3.80, 3.92, 4.04, 4.16, 4.28, 4.40, 4.52]:
        make_cylinder(f"Master_HBFlute_{side_y:.2f}", (6.02, side_y, 1.39), 0.028, 2.70, "black_walnut", "04_Millwork_Walnut_Stone", segments=10, bevel=0.0)
    make_box("Master_HB_LED", 6.04, 6.10, 1.36, 3.60, 1.10, 2.56, "led_2700k", "04_Millwork_Walnut_Stone")
    make_box("Master_HB_Travertine", 5.98, 6.05, 1.32, 3.64, 1.06, 2.60, "travertine", "04_Millwork_Walnut_Stone", uv_scale=1.5, bevel=0.015)
    make_tufted_camaleonda_cushion("Master_HB_BouclePad", 5.86, 6.02, 1.44, 3.52, 0.50, 1.18, nx_tufts=1, ny_tufts=4)

    # Floating King Bed + Bring-Over Mattress + Sculpted Soft Duvet + Alabaster Nightstand Lamps
    make_contact_ao("Master_Bed", 3.82, 6.02, 1.40, 3.56, pad=0.18, z=0.019)
    make_box("Master_Bed_Plinth", 4.12, 5.95, 1.62, 3.34, 0.018, 0.16, "dark_bronze_frame", "05_Furniture_Soft_Decor")
    make_box("Master_Bed_UnderLED", 4.00, 5.96, 1.54, 3.42, 0.14, 0.165, "led_2700k", "05_Furniture_Soft_Decor")
    make_box("Master_Bed_WalnutFrame", 3.82, 6.02, 1.40, 3.56, 0.165, 0.30, "black_walnut", "05_Furniture_Soft_Decor", uv_scale=1.1, bevel=0.022)
    make_box("Master_BringOverMattress", 3.90, 5.90, 1.48, 3.48, 0.30, 0.53, "ivory_linen", "05_Furniture_Soft_Decor", uv_scale=0.8, bevel=0.05)
    make_tufted_camaleonda_cushion("Master_SculptedDuvet", 3.85, 5.36, 1.44, 3.52, 0.45, 0.60, nx_tufts=2, ny_tufts=2, mat_key="ivory_linen")
    for py in (1.96, 3.00):
        make_tufted_camaleonda_cushion(f"Master_PillowB_{py:.1f}", 5.54, 5.86, py - 0.38, py + 0.38, 0.53, 0.74, nx_tufts=1, ny_tufts=1, mat_key="ivory_linen")
        make_tufted_camaleonda_cushion(f"Master_PillowF_{py:.1f}", 5.30, 5.58, py - 0.30, py + 0.30, 0.53, 0.70, nx_tufts=1, ny_tufts=1, mat_key="cognac_leather")

    for tag, ny0, ny1 in [("S", 0.76, 1.34), ("N", 3.62, 4.20)]:
        make_box(f"Master_Nightstand_{tag}", 5.54, 6.02, ny0, ny1, 0.33, 0.47, "black_walnut", "04_Millwork_Walnut_Stone", bevel=0.008)
        ny_mid = (ny0 + ny1) * 0.5
        make_cylinder(f"Master_TableLamp_Base_{tag}", (5.78, ny_mid, 0.52), 0.045, 0.10, "antique_bronze", "05_Furniture_Soft_Decor", segments=20)
        make_cylinder(f"Master_TableLamp_Glow_{tag}", (5.78, ny_mid, 0.63), 0.085, 0.14, "alabaster_glow", "05_Furniture_Soft_Decor", segments=24, bevel=0.02)

    make_tufted_camaleonda_cushion("Master_WindowDaybed", 3.22, 4.98, 0.32, 0.78, 0.16, 0.43, nx_tufts=4, ny_tufts=1)
    make_box("Master_DaybedBase", 3.30, 4.90, 0.36, 0.74, 0.02, 0.16, "black_walnut", "05_Furniture_Soft_Decor", bevel=0.008)
    build_strelitzia_plant("Plant_Master_South", 2.46, 0.66, scale=0.92, seed=404)

    # 2) Boutique Open L-Shaped Walk-in Closet (Poliform-style bronze-framed smoked glass + hanging coats + illuminated jewelry vanity)
    make_box("Closet_NorthCarcass", 0.10, 4.55, 6.26, 6.84, 0.0, 2.75, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.1)
    for wi in range(5):
        wx0 = 0.16 + wi * 0.87
        wx1 = wx0 + 0.83
        make_box(f"Closet_LED_{wi}", wx0 + 0.02, wx0 + 0.045, 6.32, 6.37, 0.14, 2.64, "led_2700k", "04_Millwork_Walnut_Stone")
        make_cylinder(f"Closet_Rail_{wi}", ((wx0 + wx1) * 0.5, 6.55, 2.12), 0.013, 0.80, "antique_bronze", "04_Millwork_Walnut_Stone", segments=12, rot_euler=(0, math.pi * 0.5, 0))
        # Individual hanging garments on hangers (instead of one solid block!)
        for gi in range(6):
            gx = wx0 + 0.12 + gi * 0.11
            gmat = ["ivory_linen", "taupe_cashmere", "cognac_leather"][(wi + gi) % 3]
            make_box(f"Closet_Coat_{wi}_{gi}", gx, gx + 0.075, 6.36, 6.72, 1.24 + (gi % 2) * 0.10, 2.06, gmat, "05_Furniture_Soft_Decor", bevel=0.018)
        make_box(f"Closet_MidShelf_{wi}", wx0, wx1, 6.28, 6.82, 0.96, 0.99, "black_walnut", "04_Millwork_Walnut_Stone")
        make_box(f"Closet_ShoeShelf_{wi}", wx0, wx1, 6.28, 6.82, 0.46, 0.49, "black_walnut", "04_Millwork_Walnut_Stone")
        # Slim dark-bronze stile frame + smoked glass door
        make_box(f"Closet_DoorStileL_{wi}", wx0, wx0 + 0.022, 6.225, 6.255, 0.05, 2.70, "dark_bronze_frame", "03_Windows_Doors_Glass")
        make_box(f"Closet_DoorStileR_{wi}", wx1 - 0.022, wx1, 6.225, 6.255, 0.05, 2.70, "dark_bronze_frame", "03_Windows_Doors_Glass")
        make_box(f"Closet_SmokedGlass_{wi}", wx0 + 0.022, wx1 - 0.022, 6.23, 6.25, 0.06, 2.69, "smoked_glass", "03_Windows_Doors_Glass")

    make_box("Closet_WestVanityTop", 0.12, 0.66, 5.02, 6.22, 0.73, 0.78, "calacatta_viola", "04_Millwork_Walnut_Stone", uv_scale=1.4, bevel=0.008)
    make_box("Closet_WestVanityDrawer", 0.12, 0.64, 5.02, 6.22, 0.61, 0.73, "black_walnut", "04_Millwork_Walnut_Stone", bevel=0.006)
    make_cylinder("Closet_MirrorHalo", (0.14, 5.62, 1.38), 0.39, 0.018, "led_2700k", "04_Millwork_Walnut_Stone", segments=36, rot_euler=(0, math.pi * 0.5, 0))
    make_cylinder("Closet_Mirror", (0.16, 5.62, 1.38), 0.37, 0.020, "mirror", "04_Millwork_Walnut_Stone", segments=36, rot_euler=(0, math.pi * 0.5, 0))
    make_tufted_camaleonda_cushion("Closet_PoufStool", 0.68, 1.08, 5.42, 5.82, 0.04, 0.45, nx_tufts=2, ny_tufts=2)

    # 3) 8.5㎡ Luxury Master Bathroom (Hollow Thin-Rim Oval Tub + Sunken Double Vanity + Walk-in Rain Shower)
    make_hollow_oval_tub("MasterBath_HollowOvalTub", 1.02, 0.84)
    make_curved_tube(
        "MasterBath_FloorTubFiller",
        [(1.82, 0.84, 0.0, 0.020), (1.82, 0.84, 0.74, 0.016), (1.72, 0.84, 0.80, 0.014), (1.65, 0.84, 0.70, 0.014)],
        "antique_bronze",
        "04_Millwork_Walnut_Stone",
        radial_segs=10,
    )
    make_box("MasterBath_VanityCab", 0.12, 0.66, 1.74, 3.66, 0.32, 0.78, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.1, bevel=0.008)
    make_box("MasterBath_VanityViola", 0.12, 0.68, 1.73, 3.67, 0.78, 0.85, "calacatta_viola", "04_Millwork_Walnut_Stone", uv_scale=1.5, bevel=0.006)
    for by in (2.22, 3.18):
        make_box(f"MasterBath_BasinRecess_{by:.2f}", 0.24, 0.56, by - 0.24, by + 0.24, 0.82, 0.854, "matte_ceramic", "04_Millwork_Walnut_Stone", bevel=0.01)
        make_curved_tube(f"MasterBath_Spout_{by:.2f}", [(0.13, by, 1.00, 0.013), (0.31, by, 1.00, 0.012), (0.34, by, 0.95, 0.011)], "antique_bronze", "04_Millwork_Walnut_Stone", radial_segs=8)
    make_box("MasterBath_VanityLED", 0.14, 0.56, 1.80, 3.60, 0.29, 0.32, "led_2700k", "04_Millwork_Walnut_Stone")
    make_box("MasterBath_MirrorHalo", 0.12, 0.14, 1.85, 3.55, 1.06, 2.08, "led_2700k", "04_Millwork_Walnut_Stone")
    make_box("MasterBath_MirrorGlass", 0.14, 0.16, 1.89, 3.51, 1.10, 2.04, "mirror", "04_Millwork_Walnut_Stone")

    make_box("MasterBath_ShowerFrameT", 1.18, 1.21, 2.55, 3.78, 2.43, 2.46, "dark_bronze_frame", "03_Windows_Doors_Glass")
    make_box("MasterBath_ShowerGlass", 1.185, 1.205, 2.55, 3.78, 0.0, 2.43, "smoked_glass", "03_Windows_Doors_Glass")
    make_cylinder("MasterBath_RainHead", (1.60, 3.25, 2.42), 0.16, 0.018, "antique_bronze", "04_Millwork_Walnut_Stone", segments=28)
    make_cylinder("MasterBath_RainRiser", (1.88, 3.25, 1.72), 0.012, 1.40, "antique_bronze", "04_Millwork_Walnut_Stone", segments=12)
    make_box("MasterBath_LinearDrain", 1.78, 1.86, 2.65, 3.68, 0.002, 0.006, "antique_bronze", "04_Millwork_Walnut_Stone")
    make_box("MasterBath_WallToilet", 1.38, 1.90, 1.76, 2.14, 0.15, 0.43, "matte_ceramic", "04_Millwork_Walnut_Stone", bevel=0.05)

    # 4) Secondary Bedroom A (14.4㎡) & Guest Bedroom B (11.5㎡) & Bath A / Public Bath
    # Bedroom A
    make_box("BedA_RugBorder", 6.52, 9.38, 0.82, 3.28, 0.002, 0.014, "rug_border", "05_Furniture_Soft_Decor")
    make_box("BedA_Rug", 6.60, 9.30, 0.90, 3.20, 0.003, 0.017, "wool_rug", "05_Furniture_Soft_Decor", uv_scale=0.85)
    make_box("BedA_HBWall", 9.60, 9.70, 0.65, 3.45, 0.045, 2.74, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.1)
    make_tufted_camaleonda_cushion("BedA_HBPad", 9.46, 9.60, 1.15, 2.95, 0.48, 1.14, nx_tufts=1, ny_tufts=3)
    make_contact_ao("BedA_Bed", 7.48, 9.60, 1.15, 2.95, pad=0.15, z=0.018)
    make_box("BedA_UnderLED", 7.62, 9.56, 1.24, 2.86, 0.14, 0.17, "led_2700k", "05_Furniture_Soft_Decor")
    make_box("BedA_Frame", 7.48, 9.60, 1.15, 2.95, 0.17, 0.30, "black_walnut", "05_Furniture_Soft_Decor", bevel=0.02)
    make_tufted_camaleonda_cushion("BedA_Duvet", 7.52, 9.10, 1.18, 2.92, 0.30, 0.56, nx_tufts=2, ny_tufts=2, mat_key="ivory_linen")
    make_tufted_camaleonda_cushion("BedA_Pillow1", 9.18, 9.46, 1.35, 1.98, 0.50, 0.68, nx_tufts=1, ny_tufts=1, mat_key="ivory_linen")
    make_tufted_camaleonda_cushion("BedA_Pillow2", 9.18, 9.46, 2.12, 2.75, 0.50, 0.68, nx_tufts=1, ny_tufts=1, mat_key="ivory_linen")
    make_box("BedA_Wardrobe", 6.28, 6.86, 0.45, 3.25, 0.0, 2.74, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.1)
    make_cylinder("BedA_WardPull", (6.88, 1.85, 1.30), 0.010, 1.10, "antique_bronze", "04_Millwork_Walnut_Stone", segments=12)

    # Bedroom B
    make_box("BedB_RugBorder", 8.42, 10.98, 11.32, 13.78, 0.002, 0.014, "rug_border", "05_Furniture_Soft_Decor")
    make_box("BedB_Rug", 8.50, 10.90, 11.40, 13.70, 0.003, 0.017, "wool_rug", "05_Furniture_Soft_Decor", uv_scale=0.85)
    make_box("BedB_HBWall", 11.12, 11.22, 11.20, 13.95, 0.045, 2.74, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.1)
    make_tufted_camaleonda_cushion("BedB_HBPad", 10.98, 11.12, 11.72, 13.48, 0.48, 1.14, nx_tufts=1, ny_tufts=3)
    make_contact_ao("BedB_Bed", 9.08, 11.12, 11.72, 13.48, pad=0.15, z=0.018)
    make_box("BedB_UnderLED", 9.22, 11.08, 11.80, 13.40, 0.14, 0.17, "led_2700k", "05_Furniture_Soft_Decor")
    make_box("BedB_Frame", 9.08, 11.12, 11.72, 13.48, 0.17, 0.30, "black_walnut", "05_Furniture_Soft_Decor", bevel=0.02)
    make_tufted_camaleonda_cushion("BedB_Duvet", 9.12, 10.62, 11.75, 13.45, 0.30, 0.56, nx_tufts=2, ny_tufts=2, mat_key="ivory_linen")
    make_tufted_camaleonda_cushion("BedB_Pillow1", 10.70, 10.98, 11.90, 12.52, 0.50, 0.68, nx_tufts=1, ny_tufts=1, mat_key="ivory_linen")
    make_tufted_camaleonda_cushion("BedB_Pillow2", 10.70, 10.98, 12.68, 13.30, 0.50, 0.68, nx_tufts=1, ny_tufts=1, mat_key="ivory_linen")
    make_box("BedB_Wardrobe", 8.85, 11.18, 10.63, 11.18, 0.0, 2.74, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.1)

    # Bathroom A & Public Bath
    make_box("BathA_VanityCab", 9.18, 9.70, 4.65, 5.75, 0.32, 0.78, "black_walnut", "04_Millwork_Walnut_Stone", bevel=0.008)
    make_box("BathA_VanityTop", 9.16, 9.70, 4.64, 5.76, 0.78, 0.84, "calacatta_viola", "04_Millwork_Walnut_Stone", uv_scale=1.4)
    make_box("BathA_MirrorHalo", 9.66, 9.68, 4.70, 5.70, 1.06, 2.00, "led_2700k", "04_Millwork_Walnut_Stone")
    make_box("BathA_Mirror", 9.64, 9.66, 4.73, 5.67, 1.09, 1.97, "mirror", "04_Millwork_Walnut_Stone")
    make_box("BathA_ShowerGlass", 8.08, 9.70, 6.38, 6.405, 0.0, 2.40, "smoked_glass", "03_Windows_Doors_Glass")
    make_cylinder("BathA_RainHead", (8.90, 6.88, 2.40), 0.14, 0.018, "antique_bronze", "04_Millwork_Walnut_Stone", segments=24)
    make_box("BathA_Toilet", 9.18, 9.70, 5.88, 6.26, 0.15, 0.43, "matte_ceramic", "04_Millwork_Walnut_Stone", bevel=0.045)

    make_box("PubBath_VanityCab", 6.28, 6.78, 12.68, 13.55, 0.32, 0.78, "black_walnut", "04_Millwork_Walnut_Stone", bevel=0.008)
    make_box("PubBath_VanityTop", 6.28, 6.80, 12.67, 13.56, 0.78, 0.84, "calacatta_viola", "04_Millwork_Walnut_Stone", uv_scale=1.4)
    make_box("PubBath_ShowerGlass", 6.28, 7.92, 13.95, 13.975, 0.0, 2.40, "smoked_glass", "03_Windows_Doors_Glass")
    make_cylinder("PubBath_RainHead", (7.10, 14.35, 2.40), 0.14, 0.018, "antique_bronze", "04_Millwork_Walnut_Stone", segments=24)
    make_box("PubBath_Toilet", 7.40, 7.92, 13.15, 13.52, 0.15, 0.43, "matte_ceramic", "04_Millwork_Walnut_Stone", bevel=0.045)


# ==============================================================================
# 10. V4 SCULPTED CURVED BULLNOSE CEILINGS, PRECISION NO-MAIN-LIGHT & AV
# ==============================================================================
def sample_rounded_rect_loop(x0, x1, y0, y1, radius, per_corner=12):
    """Returns closed list of ((px, py), (inward_nx, inward_ny)) around a smooth rounded rectangle."""
    r = min(radius, (x1 - x0) * 0.46, (y1 - y0) * 0.46)
    corners = [
        (x1 - r, y1 - r, 0.0, 0.5 * math.pi),
        (x0 + r, y1 - r, 0.5 * math.pi, math.pi),
        (x0 + r, y0 + r, math.pi, 1.5 * math.pi),
        (x1 - r, y0 + r, 1.5 * math.pi, 2.0 * math.pi),
    ]
    pts = []
    for (ccx, ccy, a0, a1) in corners:
        for k in range(per_corner):
            u = k / float(per_corner)
            ang = a0 + u * (a1 - a0)
            ca, sa = math.cos(ang), math.sin(ang)
            pts.append(((ccx + r * ca, ccy + r * sa), (-ca, -sa)))
    return pts


def make_sculpted_curved_cove_ceiling(tag, x0, x1, y0, y1, margin=0.48, corner_r=0.56):
    """
    Builds a true architectural rounded-corner bullnose curved plaster floating cove ceiling!
    - Smooth R560 rounded inner corners (48 radial slices)
    - Rolled 3D bullnose gooseneck plaster lip (z=2.695 -> 2.765 -> recessed 2.84 cove pocket)
    - Continuous curved 2700K indirect COB light ribbon tucked inside the curved recess!
    """
    make_box(f"Ceiling_Deck_{tag}", x0, x1, y0, y1, 2.84, 2.91, "milky_plaster", "07_Ceilings_LED_AV", uv_scale=2.0)

    ix0, ix1 = x0 + margin, x1 - margin
    iy0, iy1 = y0 + margin, y1 - margin
    if ix1 - ix0 < 0.35 or iy1 - iy0 < 0.35:
        return

    cx, cy = (x0 + x1) * 0.5, (y0 + y1) * 0.5
    hx, hy = (x1 - x0) * 0.5, (y1 - y0) * 0.5
    loop = sample_rounded_rect_loop(ix0, ix1, iy0, iy1, corner_r, per_corner=12)
    N = len(loop)

    bm = bmesh.new()
    # 7 profile rings from outer wall junction -> flat soffit -> 4-point rolled bullnose arc -> recessed cove back
    prof = [
        # (use_outer, normal_offset, z)
        (True, 0.0, 2.84),
        (True, 0.0, 2.695),
        (False, -0.060, 2.695),
        (False, -0.022, 2.704),
        (False, 0.000, 2.726),
        (False, -0.020, 2.752),
        (False, -0.080, 2.760),
        (False, -0.080, 2.84),
    ]

    rings = [[] for _ in prof]
    led_pts = []

    for ((px, py), (nx, ny)) in loop:
        dx, dy = px - cx, py - cy
        tx = hx / max(1e-5, abs(dx))
        ty = hy / max(1e-5, abs(dy))
        t_hit = min(tx, ty)
        ox, oy = cx + dx * t_hit, cy + dy * t_hit

        for ri, (is_out, n_off, zz) in enumerate(prof):
            if is_out:
                rings[ri].append(bm.verts.new((ox, oy, zz)))
            else:
                rings[ri].append(bm.verts.new((px + nx * n_off, py + ny * n_off, zz)))

        led_pts.append((px - nx * 0.046, py - ny * 0.046, 2.768, 0.015))

    for ri in range(len(prof) - 1):
        for i in range(N):
            j = (i + 1) % N
            bm.faces.new([rings[ri][i], rings[ri][j], rings[ri + 1][j], rings[ri + 1][i]])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"Ceiling_CurvedSoffit_{tag}")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    sobj = bpy.data.objects.new(f"Ceiling_CurvedSoffit_{tag}", mesh)
    link_obj(sobj, "07_Ceilings_LED_AV")
    bpy.context.view_layer.update()
    assign_mat(sobj, "milky_plaster", uv_scale=1.9)

    # Close the continuous curved 2700K indirect COB LED loop inside the curved bullnose pocket!
    led_pts.append(led_pts[0])
    make_curved_tube(f"Ceiling_CurvedLED_{tag}", led_pts, "led_2700k", "07_Ceilings_LED_AV", radial_segs=8, cap_ends=False)


def build_magnetic_track_system(tname, x0, x1, y0, y1, spots=None, grilles=None):
    """
    Precision Recessed Trimless Matte-Black Magnetic Track:
    - Recessed U-channel housing + internal copper conductor rails
    - Multi-cell Dark-Light Honeycomb Grille Modules (individual anti-glare cells + brass micro-cups + 2700K COB)
    - Articulated Fold-Out Gimbal Accent Spotlights aimed at art/tables/textures!
    """
    along_y = (y1 - y0) > (x1 - x0)
    # Recessed black magnetic track channel + subtle dual brass power busbars
    make_box(f"Ceiling_MagChannel_{tname}", x0, x1, y0, y1, 2.834, 2.852, "dark_bronze_frame", "07_Ceilings_LED_AV")

    for gi, (g0, g1, n_cells) in enumerate(grilles or []):
        if along_y:
            make_box(f"Ceiling_MagGrilleBody_{tname}_{gi}", x0 + 0.005, x1 - 0.005, g0, g1, 2.826, 2.840, "dark_bronze_frame", "07_Ceilings_LED_AV", bevel=0.002)
            step = (g1 - g0) / n_cells
            cx_m = (x0 + x1) * 0.5
            for ci in range(n_cells):
                cy_c = g0 + (ci + 0.5) * step
                make_cylinder(f"Ceiling_MagCellCup_{tname}_{gi}_{ci}", (cx_m, cy_c, 2.828), 0.011, 0.008, "antique_bronze", "07_Ceilings_LED_AV", segments=12, bevel=0.0)
                make_cylinder(f"Ceiling_MagCellCOB_{tname}_{gi}_{ci}", (cx_m, cy_c, 2.825), 0.007, 0.004, "led_2700k", "07_Ceilings_LED_AV", segments=10, bevel=0.0)
        else:
            make_box(f"Ceiling_MagGrilleBody_{tname}_{gi}", g0, g1, y0 + 0.005, y1 - 0.005, 2.826, 2.840, "dark_bronze_frame", "07_Ceilings_LED_AV", bevel=0.002)
            step = (g1 - g0) / n_cells
            cy_m = (y0 + y1) * 0.5
            for ci in range(n_cells):
                cx_c = g0 + (ci + 0.5) * step
                make_cylinder(f"Ceiling_MagCellCup_{tname}_{gi}_{ci}", (cx_c, cy_m, 2.828), 0.011, 0.008, "antique_bronze", "07_Ceilings_LED_AV", segments=12, bevel=0.0)
                make_cylinder(f"Ceiling_MagCellCOB_{tname}_{gi}_{ci}", (cx_c, cy_m, 2.825), 0.007, 0.004, "led_2700k", "07_Ceilings_LED_AV", segments=10, bevel=0.0)

    # Fold-out gimbal accent spotlights angled toward walls/art/tables!
    for si, (s_pos, tilt_x_deg, tilt_y_deg) in enumerate(spots or []):
        sx = (x0 + x1) * 0.5 if along_y else s_pos
        sy = s_pos if along_y else (y0 + y1) * 0.5
        rot = (math.radians(tilt_x_deg), math.radians(tilt_y_deg), 0.0)
        make_cylinder(f"Ceiling_MagSpotStem_{tname}_{si}", (sx, sy, 2.815), 0.008, 0.05, "dark_bronze_frame", "07_Ceilings_LED_AV", segments=12)
        make_cylinder(f"Ceiling_MagSpotHead_{tname}_{si}", (sx, sy, 2.775), 0.024, 0.088, "dark_bronze_frame", "07_Ceilings_LED_AV", segments=20, bevel=0.003, rot_euler=rot)
        make_cylinder(f"Ceiling_MagSpotRing_{tname}_{si}", (sx, sy, 2.735), 0.0245, 0.012, "antique_bronze", "07_Ceilings_LED_AV", segments=20, bevel=0.0, rot_euler=rot)
        make_cylinder(f"Ceiling_MagSpotLens_{tname}_{si}", (sx, sy, 2.733), 0.018, 0.006, "led_2700k", "07_Ceilings_LED_AV", segments=16, bevel=0.0, rot_euler=rot)


def build_ceilings_and_av():
    # 1) 全屋流线大圆弧内角 + 鹅颈圆弧海棠角跌级悬浮灯槽顶!
    make_sculpted_curved_cove_ceiling("Living", 9.85, 16.65, 0.05, 6.68, margin=0.56, corner_r=0.68)

    # SE 90° Curved River Window Concentric Curved Ceiling Pelmet Sweep (呼应东南大圆弧落地玻璃!)
    cx_a, cy_a = 15.25, 1.45
    arc_led_pts = []
    for i in range(17):
        ang = -0.5 * math.pi * (i / 16.0)
        arc_led_pts.append((cx_a + 1.28 * math.cos(ang), cy_a + 1.28 * math.sin(ang), 2.725, 0.014))
    make_curved_tube("Ceiling_SECurvedPelmet_LED", arc_led_pts, "led_2700k", "07_Ceilings_LED_AV", radial_segs=8)

    # 客餐厅过渡带（y = 6.74）：极简内嵌黑金蜂窝防眩磁吸横梁轨道，彻底避免与客厅圆弧顶及餐厅圆弧穹顶重叠！
    build_magnetic_track_system(
        "Living_Dining_Bridge",
        11.25, 15.15, 6.72, 6.77,
        grilles=[(12.65, 13.75, 8)],
        spots=[(11.65, -22.0, 0.0), (14.75, 22.0, 0.0)],
    )

    # 餐厅：双层同心大圆弧鹅颈叠级穹顶灯槽 (True Rolled-Bullnose Double-Tiered Concentric Dome over 1.8m Round Table!)
    make_box("Ceiling_Deck_Dining", 9.85, 16.65, 6.68, 10.55, 2.84, 2.91, "milky_plaster", "07_Ceilings_LED_AV", uv_scale=2.0)
    dcx, dcy = 13.15, 8.58
    for tier_name, r_out, r_lip, z_drop in [
        ("Outer", 1.72, 1.40, 2.705),
        ("Inner", 1.40, 1.04, 2.755),
    ]:
        bm_d = bmesh.new()
        segs_d = 72
        # Rolled bullnose circular cove profile: outer step -> flat soffit -> 3-point bullnose curve -> recessed pocket
        d_prof = [
            (r_out, 2.84),
            (r_out, z_drop),
            (r_lip + 0.045, z_drop),
            (r_lip + 0.014, z_drop + 0.010),
            (r_lip, z_drop + 0.026),
            (r_lip + 0.016, z_drop + 0.045),
            (r_lip + 0.065, z_drop + 0.052),
            (r_lip + 0.065, 2.84),
        ]
        d_rings = [[] for _ in d_prof]
        d_led = []
        for si in range(segs_d):
            ang = (2.0 * math.pi * si) / segs_d
            ca, sa = math.cos(ang), math.sin(ang)
            for ri, (rr, zz) in enumerate(d_prof):
                d_rings[ri].append(bm_d.verts.new((dcx + rr * ca, dcy + rr * sa, zz)))
            d_led.append((dcx + (r_lip + 0.036) * ca, dcy + (r_lip + 0.036) * sa, z_drop + 0.058, 0.013))
        for ri in range(len(d_prof) - 1):
            for si in range(segs_d):
                sj = (si + 1) % segs_d
                bm_d.faces.new([d_rings[ri][si], d_rings[ri][sj], d_rings[ri + 1][sj], d_rings[ri + 1][si]])
        bmesh.ops.recalc_face_normals(bm_d, faces=bm_d.faces)
        d_mesh = bpy.data.meshes.new(f"Ceiling_Dining_{tier_name}Bullnose")
        bm_d.to_mesh(d_mesh)
        bm_d.free()
        for p in d_mesh.polygons:
            p.use_smooth = True
        d_obj = bpy.data.objects.new(f"Ceiling_Dining_{tier_name}Bullnose", d_mesh)
        link_obj(d_obj, "07_Ceilings_LED_AV")
        bpy.context.view_layer.update()
        assign_mat(d_obj, "milky_plaster", uv_scale=1.9)
        d_led.append(d_led[0])
        make_curved_tube(f"Ceiling_Dining_{tier_name}LED", d_led, "led_2700k", "07_Ceilings_LED_AV", radial_segs=8, cap_ends=False)

    # 1.8m 四斜角十字路口 & 玄关走廊：圆弧倒角八角穹顶灯槽 + 玄关圆弧悬浮顶
    make_box("Ceiling_Deck_FoyerCorridor", 3.22, 9.85, 4.45, 12.45, 2.84, 2.91, "milky_plaster", "07_Ceilings_LED_AV", uv_scale=2.0)
    make_ring_annulus("Ceiling_Crossroads_OuterVault", 7.10, 9.65, 2.71, 2.84, 0.86, 0.66, "milky_plaster", "07_Ceilings_LED_AV", segments=16, rot_offset=math.pi / 16)
    make_ring_annulus("Ceiling_Crossroads_OctagonLED", 7.10, 9.65, 2.745, 2.80, 0.66, 0.61, "led_2700k", "07_Ceilings_LED_AV", segments=16, rot_offset=math.pi / 16)
    make_sculpted_curved_cove_ceiling("FoyerEntry", 3.28, 5.85, 8.80, 10.50, margin=0.28, corner_r=0.35)

    # 西厨、主卧、衣帽间、电竞书房、次卧 A/B 全部升级为大圆弧内角鹅颈灯槽吊顶!
    make_sculpted_curved_cove_ceiling("Kitchen", 11.35, 16.62, 10.58, 14.68, margin=0.42, corner_r=0.48)
    make_sculpted_curved_cove_ceiling("MasterBed", 2.04, 6.16, 0.14, 4.94, margin=0.46, corner_r=0.56)
    make_sculpted_curved_cove_ceiling("MasterCloset", 0.06, 4.62, 4.96, 6.90, margin=0.30, corner_r=0.36)
    make_box("Ceiling_Deck_MasterBath", 0.02, 2.02, 0.12, 4.95, 2.76, 2.90, "milky_plaster", "07_Ceilings_LED_AV", uv_scale=2.0)
    make_ring_annulus("Ceiling_MasterBath_OvalCove", 1.02, 0.92, 2.73, 2.76, 0.62, 0.58, "led_2700k", "07_Ceilings_LED_AV", segments=40)
    make_sculpted_curved_cove_ceiling("Esports", 3.24, 5.74, 11.02, 14.70, margin=0.34, corner_r=0.42)
    make_sculpted_curved_cove_ceiling("BedroomA", 6.24, 9.78, 0.14, 4.43, margin=0.40, corner_r=0.48)
    make_sculpted_curved_cove_ceiling("BedroomB", 8.46, 11.28, 11.02, 14.70, margin=0.36, corner_r=0.44)
    make_box("Ceiling_Deck_NorthBath", 6.20, 8.02, 12.45, 14.72, 2.76, 2.90, "milky_plaster", "07_Ceilings_LED_AV", uv_scale=2.0)

    # 2) 专业无主灯磁吸轨道矩阵（6格/8格黑金蜂窝防眩格栅灯 + 可调偏光折叠射灯!）
    build_magnetic_track_system(
        "Living_West",
        11.35, 11.40, 1.55, 5.95,
        grilles=[(2.30, 3.15, 8), (4.35, 5.20, 8)],
        spots=[(1.85, 0.0, -28.0), (3.75, 0.0, -24.0), (5.65, 0.0, -28.0)],
    )
    build_magnetic_track_system(
        "Living_East",
        14.88, 14.93, 1.75, 5.85,
        grilles=[(2.55, 3.35, 6), (4.35, 5.15, 6)],
        spots=[(2.05, 0.0, 26.0), (5.55, 0.0, 22.0)],
    )
    build_magnetic_track_system(
        "Kitchen_Island",
        12.50, 15.30, 11.88, 11.93,
        grilles=[(13.35, 14.45, 8)],
        spots=[(12.80, -18.0, 0.0), (14.95, 22.0, 0.0)],
    )
    build_magnetic_track_system(
        "Corridor_Gallery",
        7.08, 7.13, 4.95, 8.55,
        grilles=[(6.25, 7.15, 6)],
        spots=[(5.25, -28.0, 0.0), (8.15, 0.0, 24.0)],
    )
    build_magnetic_track_system(
        "Master_Suite",
        3.55, 3.60, 1.15, 4.05,
        grilles=[(2.05, 2.95, 6)],
        spots=[(1.45, 0.0, -26.0), (3.65, 0.0, 24.0)],
    )

    # 3) 无边框深防眩黑金双头/单头小山丘射灯 (Trimless Deep-Baffle Anti-Glare Downlights)
    downlight_coords = [
        # Living & Dining wall-wash pairs
        (10.55, 1.55), (10.55, 6.10), (10.65, 7.55), (10.65, 8.28),
        (13.15, 8.55),  # Center starlight pinpoint over Dining Lazy Susan!
        (7.10, 9.65),   # Center starlight pinpoint over 1.8m Crossroads Medallion!
        # Foyer, Kitchen, Esports, Master & Baths
        (4.50, 9.18), (4.50, 10.15),
        (12.25, 11.35), (12.25, 12.95), (15.40, 13.55),
        (4.25, 12.15), (4.25, 13.45),
        (5.25, 1.05), (5.25, 3.92), (2.45, 2.48),
        (1.05, 5.85), (2.45, 5.85), (3.85, 5.85),
        (0.95, 2.20), (0.95, 3.18),
    ]
    for di, (dx, dy) in enumerate(downlight_coords):
        # Plaster-in trimless outer bevel + deep anti-glare antique-bronze inner cone + recessed 2700K COB
        make_cylinder(f"Ceiling_TrimlessFlare_{di}", (dx, dy, 2.838), 0.044, 0.008, "milky_plaster", "07_Ceilings_LED_AV", segments=20, r2=0.035, bevel=0.0)
        make_cylinder(f"Ceiling_AntiGlareCup_{di}", (dx, dy, 2.845), 0.034, 0.022, "dark_bronze_frame", "07_Ceilings_LED_AV", segments=20, r2=0.018, bevel=0.0)
        make_cylinder(f"Ceiling_GoldReflector_{di}", (dx, dy, 2.852), 0.020, 0.010, "antique_bronze", "07_Ceilings_LED_AV", segments=16, bevel=0.0)
        make_cylinder(f"Ceiling_DownlightCOB_{di}", (dx, dy, 2.856), 0.013, 0.005, "led_2700k", "07_Ceilings_LED_AV", segments=14, bevel=0.0)

    # 4) 全屋中央空调极简加长黑古铜线型出风口与回风口
    make_box("Ceiling_ACSlot_Living", 10.02, 10.10, 1.95, 5.65, 2.692, 2.702, "dark_bronze_frame", "07_Ceilings_LED_AV")
    make_box("Ceiling_ACSlot_Dining", 10.02, 10.10, 7.15, 9.75, 2.832, 2.842, "dark_bronze_frame", "07_Ceilings_LED_AV")
    make_box("Ceiling_ACSlot_Master", 5.82, 5.89, 1.45, 3.65, 2.692, 2.702, "dark_bronze_frame", "07_Ceilings_LED_AV")

    # 5) 自带设备：客厅顶部 4K 投影仪 + 4 只嵌入式 Bose 950 吸顶音箱
    px, py, pz = 14.55, 3.85, 2.66
    make_cylinder("Ceiling_Projector_Mount", (px, py, 2.77), 0.030, 0.14, "matte_ceramic", "07_Ceilings_LED_AV", segments=16)
    make_box("Ceiling_Projector_Body", px - 0.21, px + 0.21, py - 0.19, py + 0.19, pz - 0.068, pz + 0.068, "matte_ceramic", "07_Ceilings_LED_AV", bevel=0.025)
    make_cylinder("Ceiling_Projector_LensRing", (px - 0.212, py, pz), 0.050, 0.022, "antique_bronze", "07_Ceilings_LED_AV", segments=24, rot_euler=(0, math.pi * 0.5, 0))
    make_cylinder("Ceiling_Projector_Lens", (px - 0.218, py, pz), 0.042, 0.022, "appliance_black_glass", "07_Ceilings_LED_AV", segments=24, rot_euler=(0, math.pi * 0.5, 0))

    for idx, (bx, by) in enumerate([(11.15, 2.35), (11.15, 5.35), (15.10, 2.35), (15.10, 5.35)], start=1):
        make_cylinder(f"Ceiling_Bose950_Rim_{idx}", (bx, by, 2.835), 0.115, 0.014, "matte_ceramic", "07_Ceilings_LED_AV", segments=28)
        make_cylinder(f"Ceiling_Bose950_Grille_{idx}", (bx, by, 2.828), 0.095, 0.012, "dark_bronze_frame", "07_Ceilings_LED_AV", segments=28)


# ==============================================================================
# 10B. V3 IMMERSIVE HOME SOUL: DRAPED BLANKETS, DESIGNER LAMPS, RIVER VISTA & DECOR
# ==============================================================================
def make_draped_blanket(
    name,
    x0,
    x1,
    y0,
    y1,
    z_top,
    drop_axis="x-",
    drop_len=0.28,
    both_sides=False,
    mat_key="cashmere_throw",
    thickness=0.015,
):
    """
    Generates an organic multi-pleat draped cashmere/bouclé blanket mesh!
    Smoothly hugs the top cushion/mattress with soft fabric ripples, curves naturally
    over one or both edges, and hangs vertically with multi-frequency gravity folds.
    """
    nu, nv = 28, 18
    bm = bmesh.new()

    def eval_pt(u, v):
        # u runs along the draping direction (0..1), v across the blanket width (0..1)
        ripple = 0.008 * math.sin(v * 4.5 * math.pi + u * 2.0) + 0.004 * math.cos(v * 9.0 * math.pi)
        fold_wave = 0.018 * math.sin(v * 7.0 * math.pi) + 0.008 * math.cos(v * 13.0 * math.pi + 0.6)

        if both_sides:
            # e.g. Bed runner overhanging BOTH y0 (u=0) and y1 (u=1) edges!
            span = y1 - y0 if "y" in drop_axis else x1 - x0
            edge_frac = 0.19
            if u < edge_frac:
                t = (edge_frac - u) / edge_frac  # 0 at corner -> 1 at bottom hem
                coord = (y0 if "y" in drop_axis else x0) - 0.025 * math.sin(t * math.pi * 0.5) - fold_wave * (t ** 0.8)
                z = z_top - drop_len * (t ** 1.15)
            elif u > 1.0 - edge_frac:
                t = (u - (1.0 - edge_frac)) / edge_frac
                coord = (y1 if "y" in drop_axis else x1) + 0.025 * math.sin(t * math.pi * 0.5) + fold_wave * (t ** 0.8)
                z = z_top - drop_len * (t ** 1.15)
            else:
                tu = (u - edge_frac) / (1.0 - 2.0 * edge_frac)
                c0, c1 = (y0, y1) if "y" in drop_axis else (x0, x1)
                coord = c0 + tu * (c1 - c0)
                # Gentle pillow crown across mattress center
                z = z_top + 0.014 * math.sin(tu * math.pi) + ripple

            if "y" in drop_axis:
                x = x0 + v * (x1 - x0) + 0.012 * math.sin(u * 3.1 * math.pi)
                return Vector((x, coord, z))
            else:
                y = y0 + v * (y1 - y0) + 0.012 * math.sin(u * 3.1 * math.pi)
                return Vector((coord, y, z))
        else:
            # Single-edge cascade drape (x-, x+, y-, or y+)
            edge_frac = 0.36
            if u < edge_frac:
                t = (edge_frac - u) / edge_frac  # 0 at furniture edge -> 1 at hanging hem
                out = 0.032 * math.sin(t * math.pi * 0.55) + fold_wave * (t ** 0.75)
                z = z_top - drop_len * (t ** 1.12) + 0.006 * math.cos(v * 8.0 * math.pi) * t
                if drop_axis == "x-":
                    return Vector((x0 - out, y0 + v * (y1 - y0), z))
                elif drop_axis == "x+":
                    return Vector((x1 + out, y0 + v * (y1 - y0), z))
                elif drop_axis == "y-":
                    return Vector((x0 + v * (x1 - x0), y0 - out, z))
                else:
                    return Vector((x0 + v * (x1 - x0), y1 + out, z))
            else:
                tu = (u - edge_frac) / (1.0 - edge_frac)
                z = z_top + ripple * (1.0 - 0.3 * tu) + 0.008 * math.sin(tu * math.pi)
                # Diagonal organic taper on furniture top so it looks casually tossed by a stylist!
                skew = 0.06 * (tu ** 1.3) * math.sin((v - 0.5) * math.pi)
                if drop_axis == "x-":
                    return Vector((x0 + tu * (x1 - x0), y0 + v * (y1 - y0) + skew, z))
                elif drop_axis == "x+":
                    return Vector((x1 - tu * (x1 - x0), y0 + v * (y1 - y0) + skew, z))
                elif drop_axis == "y-":
                    return Vector((x0 + v * (x1 - x0) + skew, y0 + tu * (y1 - y0), z))
                else:
                    return Vector((x0 + v * (x1 - x0) + skew, y1 - tu * (y1 - y0), z))

    top_grid = []
    for iu in range(nu + 1):
        row = []
        for iv in range(nv + 1):
            row.append(bm.verts.new(eval_pt(iu / nu, iv / nv)))
        top_grid.append(row)

    top_faces = []
    for iu in range(nu):
        for iv in range(nv):
            top_faces.append(bm.faces.new([top_grid[iu][iv], top_grid[iu + 1][iv], top_grid[iu + 1][iv + 1], top_grid[iu][iv + 1]]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    res = bmesh.ops.solidify(bm, geom=list(bm.faces) + list(bm.edges) + list(bm.verts), thickness=thickness)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, "05_Furniture_Soft_Decor")
    bpy.context.view_layer.update()
    assign_mat(obj, mat_key, uv_scale=0.55)
    return obj


def build_panthella_lamp(name, cx, cy, z_base, scale=1.0):
    """Iconic Louis Poulsen Panthella sculptural trumpet-base & hemispherical glowing dome lamp."""
    make_cylinder(f"{name}_Foot", (cx, cy, z_base + 0.012 * scale), 0.10 * scale, 0.024 * scale, "antique_bronze", "05_Furniture_Soft_Decor", segments=28, r2=0.035 * scale)
    make_cylinder(f"{name}_Stem", (cx, cy, z_base + 0.15 * scale), 0.014 * scale, 0.26 * scale, "antique_bronze", "05_Furniture_Soft_Decor", segments=16)
    make_cylinder(f"{name}_InnerGlow", (cx, cy, z_base + 0.24 * scale), 0.11 * scale, 0.07 * scale, "alabaster_glow", "05_Furniture_Soft_Decor", segments=28, r2=0.04 * scale)
    # Smooth hemispherical brass/opal dome
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=28, v_segments=14, radius=0.155 * scale)
    del_v = [v for v in bm.verts if v.co.z < -0.01 * scale]
    bmesh.ops.delete(bm, geom=del_v, context='VERTS')
    bmesh.ops.scale(bm, vec=(1.0, 1.0, 0.78), verts=bm.verts)
    mesh = bpy.data.meshes.new(f"{name}_Dome")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    dome = bpy.data.objects.new(f"{name}_Dome", mesh)
    dome.location = (cx, cy, z_base + 0.245 * scale)
    link_obj(dome, "05_Furniture_Soft_Decor")
    bpy.context.view_layer.update()
    assign_mat(dome, "alabaster_glow", uv_scale=0.5)


def build_akari_floor_lantern(name, cx, cy):
    """Iconic Isamu Noguchi Akari ribbed ovoid Japanese washi-paper sculptural floor lantern!"""
    make_contact_ao(name, cx - 0.22, cx + 0.22, cy - 0.22, cy + 0.22, pad=0.10)
    # 3 slender splayed black-bronze wire tripod legs
    for li in range(3):
        la = li * (2.0 * math.pi / 3.0) + 0.4
        make_curved_tube(
            f"{name}_Leg_{li}",
            [(cx + math.cos(la) * 0.08, cy + math.sin(la) * 0.08, 0.34, 0.007), (cx + math.cos(la) * 0.18, cy + math.sin(la) * 0.18, 0.002, 0.005)],
            "dark_bronze_frame",
            "05_Furniture_Soft_Decor",
            radial_segs=8,
        )
    # Organic glowing washi paper ovoid body + delicate horizontal bamboo rib rings
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=20, radius=0.25)
    bmesh.ops.scale(bm, vec=(1.0, 1.0, 1.88), verts=bm.verts)
    mesh = bpy.data.meshes.new(f"{name}_WashiBody")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    body = bpy.data.objects.new(f"{name}_WashiBody", mesh)
    body.location = (cx, cy, 0.78)
    link_obj(body, "05_Furniture_Soft_Decor")
    bpy.context.view_layer.update()
    assign_mat(body, "akari_paper", uv_scale=0.6)

    for ri in range(-3, 4):
        zf = ri / 4.2
        rr = 0.252 * math.sqrt(max(0.05, 1.0 - zf * zf))
        make_ring_annulus(f"{name}_Rib_{ri+3}", cx, cy, 0.78 + zf * 0.46 - 0.003, 0.78 + zf * 0.46 + 0.003, rr + 0.003, rr - 0.002, "black_walnut", "05_Furniture_Soft_Decor", segments=32)


def build_reed_diffuser_and_candle(prefix, cx, cy, z0):
    """Artisanal amber-glass reed diffuser with 5 rattan sticks + glowing 2200K votive candle."""
    make_cylinder(f"{prefix}_DiffuserBottle", (cx, cy, z0 + 0.055), 0.034, 0.11, "amber_glass", "03_Windows_Doors_Glass", segments=20, r2=0.022)
    make_cylinder(f"{prefix}_DiffuserNeck", (cx, cy, z0 + 0.118), 0.015, 0.022, "antique_bronze", "05_Furniture_Soft_Decor", segments=16)
    for si in range(5):
        ang = si * (2.0 * math.pi / 5.0) + 0.25
        make_curved_tube(
            f"{prefix}_Reed_{si}",
            [(cx, cy, z0 + 0.10, 0.0022), (cx + math.cos(ang) * 0.045, cy + math.sin(ang) * 0.045, z0 + 0.25, 0.0018)],
            "black_walnut",
            "05_Furniture_Soft_Decor",
            radial_segs=5,
        )
    # Smoked glass scented candle + glowing 2200K flame teardrop
    make_cylinder(f"{prefix}_CandleJar", (cx + 0.095, cy - 0.03, z0 + 0.042), 0.036, 0.084, "amber_glass", "03_Windows_Doors_Glass", segments=20)
    make_cylinder(f"{prefix}_CandleWax", (cx + 0.095, cy - 0.03, z0 + 0.032), 0.032, 0.060, "ivory_linen", "05_Furniture_Soft_Decor", segments=18)
    make_cylinder(f"{prefix}_CandleFlame", (cx + 0.095, cy - 0.03, z0 + 0.072), 0.007, 0.022, "warm_candle", "05_Furniture_Soft_Decor", segments=12, r2=0.001, bevel=0.0)


def build_open_book(name, cx, cy, z0, rot_deg=12.0):
    """Builds an open hardcover architecture art monograph with two curved arched page spreads!"""
    rad = math.radians(rot_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    bm = bmesh.new()
    for side in (-1, 1):
        prev_row = None
        for k in range(7):
            u = k / 6.0
            lx = side * u * 0.145
            lz = z0 + 0.012 + 0.018 * math.sin(u * math.pi)
            p_front = Vector((cx + lx * ca - (-0.105) * sa, cy + lx * sa + (-0.105) * ca, lz))
            p_back = Vector((cx + lx * ca - (0.105) * sa, cy + lx * sa + (0.105) * ca, lz))
            row = (bm.verts.new(p_front), bm.verts.new(p_back))
            if prev_row is not None:
                if side == 1:
                    bm.faces.new([prev_row[0], row[0], row[1], prev_row[1]])
                else:
                    bm.faces.new([row[0], prev_row[0], prev_row[1], row[1]])
            prev_row = row
    bmesh.ops.solidify(bm, geom=list(bm.faces) + list(bm.edges) + list(bm.verts), thickness=0.010)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, "05_Furniture_Soft_Decor")
    bpy.context.view_layer.update()
    assign_mat(obj, "ivory_linen", uv_scale=0.4)


def build_picture_light(name, cx, cy, z_top, normal_deg, width=0.52):
    """Slim brushed-antique-bronze gallery picture light bar with downward 2700K wash."""
    rad = math.radians(normal_deg)
    nx, ny = math.cos(rad), math.sin(rad)
    tx, ty = -ny, nx
    hx = cx + nx * 0.11
    hy = cy + ny * 0.11
    make_curved_tube(
        f"{name}_Arm",
        [(cx, cy, z_top, 0.010), (cx + nx * 0.06, cy + ny * 0.06, z_top + 0.02, 0.008), (hx, hy, z_top, 0.008)],
        "antique_bronze",
        "05_Furniture_Soft_Decor",
        radial_segs=8,
    )
    make_curved_tube(
        f"{name}_Hood",
        [(hx - tx * width * 0.5, hy - ty * width * 0.5, z_top, 0.015), (hx + tx * width * 0.5, hy + ty * width * 0.5, z_top, 0.015)],
        "antique_bronze",
        "05_Furniture_Soft_Decor",
        radial_segs=12,
    )
    make_curved_tube(
        f"{name}_Glow",
        [(hx - tx * width * 0.46, hy - ty * width * 0.46, z_top - 0.012, 0.008), (hx + tx * width * 0.46, hy + ty * width * 0.46, z_top - 0.012, 0.008)],
        "led_2700k",
        "05_Furniture_Soft_Decor",
        radial_segs=8,
    )


def build_immersive_home_soul_and_lamps():
    # --------------------------------------------------------------------------
    # 1) 窗外 360° 湘江暮色江景与灯火全景环幕 (Ceiling_Vista_* -> 室内与沉浸漫步自动亮起!)
    # --------------------------------------------------------------------------
    vcx, vcy, vr = 8.35, 7.35, 24.0
    n_vseg = 48
    bm_v = bmesh.new()
    uv_v = bm_v.loops.layers.uv.new("UVMap")
    vb, vt = [], []
    for i in range(n_vseg + 1):
        ang = (2.0 * math.pi * i) / n_vseg
        px = vcx + vr * math.cos(ang)
        py = vcy + vr * math.sin(ang)
        vb.append(bm_v.verts.new((px, py, -3.2)))
        vt.append(bm_v.verts.new((px, py, 8.8)))
    for i in range(n_vseg):
        # Inward-facing quad normals toward the residence!
        f = bm_v.faces.new([vb[i + 1], vb[i], vt[i], vt[i + 1]])
        u0, u1 = i / n_vseg, (i + 1) / n_vseg
        for loop, uv in zip(f.loops, [(u1, 0.02), (u0, 0.02), (u0, 0.98), (u1, 0.98)]):
            loop[uv_v].uv = uv
    vmesh = bpy.data.meshes.new("Ceiling_Vista_XiangjiangDusk")
    bm_v.to_mesh(vmesh)
    bm_v.free()
    for p in vmesh.polygons:
        p.use_smooth = True
    vobj = bpy.data.objects.new("Ceiling_Vista_XiangjiangDusk", vmesh)
    link_obj(vobj, "07_Ceilings_LED_AV")
    assign_mat(vobj, "dusk_vista", skip_uv=True)

    # Recessed 2700K Curtain-Pelmet Wash Lights (柔和洗亮每一幅落地蛇形纱帘!)
    make_box("Ceiling_PelmetLED_EastRiver", 16.46, 16.52, 2.58, 10.45, 2.71, 2.74, "led_2700k", "07_Ceilings_LED_AV")
    make_box("Ceiling_PelmetLED_SouthRiver", 9.90, 15.10, 0.14, 0.19, 2.71, 2.74, "led_2700k", "07_Ceilings_LED_AV")
    make_box("Ceiling_PelmetLED_MasterS", 2.40, 5.80, 0.24, 0.29, 2.68, 2.71, "led_2700k", "07_Ceilings_LED_AV")

    # --------------------------------------------------------------------------
    # 2) 全屋自然褶皱垂坠人字纹羊绒毛毯与床尾搭毯 (make_draped_blanket — 精确贴合凸起软包表面!)
    # --------------------------------------------------------------------------
    # Camaleonda Ottoman cascading cashmere throw
    make_draped_blanket("Throw_Camaleonda_Ottoman", 13.34, 13.96, 4.54, 5.26, 0.436, drop_axis="x-", drop_len=0.30, mat_key="cashmere_throw")
    # Camaleonda South Sofa Arm cozy folded cream-bouclé shawl
    make_draped_blanket("Throw_Camaleonda_SouthArm", 14.48, 15.18, 2.16, 2.66, 0.666, drop_axis="y-", drop_len=0.26, mat_key="cream_boucle")
    # Master King Bed full-width draped cashmere runner overhanging North & South edges!
    make_draped_blanket("Throw_MasterBed_Runner", 3.88, 4.56, 1.41, 3.55, 0.634, drop_axis="y", drop_len=0.29, both_sides=True, mat_key="cashmere_throw")
    # Master Window Daybed cozy throw + open book + pillows
    make_draped_blanket("Throw_Master_Daybed", 3.24, 3.88, 0.31, 0.79, 0.465, drop_axis="x-", drop_len=0.23, mat_key="cashmere_throw")
    make_tufted_camaleonda_cushion("Master_DaybedPillow1", 4.58, 4.92, 0.36, 0.72, 0.45, 0.64, nx_tufts=1, ny_tufts=1, mat_key="cognac_leather")
    build_open_book("Master_Daybed_OpenBook", 4.18, 0.55, 0.464, rot_deg=-18.0)
    # Bedroom A & Bedroom B draped bed runners
    make_draped_blanket("Throw_BedA_Runner", 7.54, 8.18, 1.15, 2.95, 0.595, drop_axis="y", drop_len=0.26, both_sides=True, mat_key="cashmere_throw")
    make_draped_blanket("Throw_BedB_Runner", 9.14, 9.74, 11.72, 13.48, 0.595, drop_axis="y", drop_len=0.26, both_sides=True, mat_key="taupe_cashmere")
    # Esports Bouclé Reading Chair draped throw
    make_draped_blanket("Throw_Esports_ReadChair", 5.15, 5.62, 11.67, 12.18, 0.436, drop_axis="x-", drop_len=0.22, mat_key="cashmere_throw")

    # --------------------------------------------------------------------------
    # 3) 推门回家的玄关细节 & 走廊端景画廊 ("沉浸式回家的第一眼温度")
    # --------------------------------------------------------------------------
    # Woven sisal welcome mat + 2 pairs of home slippers waiting for Lucien & 拯!
    make_box("Foyer_WelcomeMat", 3.36, 4.06, 9.28, 10.02, 0.0025, 0.012, "wool_rug", "05_Furniture_Soft_Decor", uv_scale=0.5, bevel=0.004)
    for pi, (sx, sy, sang, smat) in enumerate([
        (3.82, 9.48, 12.0, "cognac_leather"),
        (3.84, 9.60, 8.0, "cognac_leather"),
        (3.92, 9.80, -10.0, "cream_boucle"),
        (3.90, 9.91, -14.0, "cream_boucle"),
    ]):
        rad = math.radians(sang)
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(0.25, 0.095, 0.032), verts=bm.verts)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.014, segments=2, affect='EDGES')
        smesh = bpy.data.meshes.new(f"Foyer_Slipper_{pi}")
        bm.to_mesh(smesh)
        bm.free()
        sobj = bpy.data.objects.new(f"Foyer_Slipper_{pi}", smesh)
        sobj.location = (sx, sy, 0.024)
        sobj.rotation_euler = (0, 0, rad)
        link_obj(sobj, "05_Furniture_Soft_Decor")
        bpy.context.view_layer.update()
        assign_mat(sobj, smat, uv_scale=0.3)

    # Foyer Travertine Niche: Reed diffuser, glowing mini Panthella lamp, stacked art books!
    build_reed_diffuser_and_candle("Foyer_Niche", 4.18, 9.06, 0.945)
    build_panthella_lamp("Foyer_NicheLamp", 5.02, 9.06, 0.945, scale=0.68)
    make_box("Foyer_NicheBook1", 4.72, 4.94, 8.94, 9.18, 0.945, 0.970, "ivory_linen", "05_Furniture_Soft_Decor", bevel=0.004)
    # North Foyer Wall: Walnut Coat Hooks + Draped Camel Trench Coat & Cognac Tote Bag + Bench Cushion
    for hx in (5.26, 5.42, 5.58):
        make_cylinder(f"Foyer_CoatPeg_{hx:.2f}", (hx, 10.43, 1.66), 0.016, 0.07, "black_walnut", "04_Millwork_Walnut_Stone", segments=12, rot_euler=(math.pi * 0.5, 0, 0))
    make_draped_blanket("Foyer_HangingCamelCoat", 5.20, 5.34, 10.33, 10.42, 1.65, drop_axis="y-", drop_len=0.78, mat_key="cashmere_throw")
    make_box("Foyer_ToteBag", 5.38, 5.54, 10.32, 10.41, 1.12, 1.42, "cognac_leather", "05_Furniture_Soft_Decor", bevel=0.02)
    make_tufted_camaleonda_cushion("Foyer_BenchPillow", 3.92, 4.26, 10.14, 10.38, 0.44, 0.62, nx_tufts=1, ny_tufts=1, mat_key="cognac_leather")

    # South Corridor End Focal Art Gallery (x = 7.10, y = 4.54 — greets you looking South from Crossroads!)
    make_framed_artwork("Art_Corridor_SouthFocal", (7.52, 4.53), 90.0, 0.62, 0.88, 1.62)
    build_picture_light("PicLight_Corridor_South", 7.52, 4.53, 2.14, 90.0, width=0.42)
    make_box("Corridor_FocalConsole", 7.22, 7.86, 4.53, 4.76, 0.78, 0.83, "black_walnut", "04_Millwork_Walnut_Stone", bevel=0.008)
    make_cylinder("Corridor_FocalVase", (7.48, 4.65, 0.94), 0.055, 0.22, "travertine", "05_Furniture_Soft_Decor", segments=20, r2=0.032)

    # --------------------------------------------------------------------------
    # 4) 客厅设计师灯具、茶歇托盘、落地雕塑花器与自带空气净化器
    # --------------------------------------------------------------------------
    # Iconic Noguchi Akari Washi-Paper Floor Sculpture Lantern between Living & Dining!
    build_akari_floor_lantern("Living_AkariLantern", 15.12, 6.12)
    # Portable Panthella Mini Lamp on SE Nero Marquina Drink Table
    build_panthella_lamp("Living_SE_MiniLamp", 14.92, 0.72, 0.464, scale=0.62)

    # Low Movable Roman Travertine & Walnut Cocktail Tray Pouf beside Sofa/Ottoman (NOT a big center coffee table!)
    tc_x, tc_y = 13.76, 3.85
    make_contact_ao("Living_TeaTray", tc_x - 0.30, tc_x + 0.30, tc_y - 0.30, tc_y + 0.30, pad=0.10, z=0.019)
    make_cylinder("Living_TeaPouf_Base", (tc_x, tc_y, 0.13), 0.29, 0.22, "black_walnut", "05_Furniture_Soft_Decor", segments=36, bevel=0.015)
    make_cylinder("Living_TeaPouf_TravTop", (tc_x, tc_y, 0.255), 0.31, 0.032, "travertine", "04_Millwork_Walnut_Stone", segments=36, bevel=0.008)
    # Pour-over ceramic coffee carafe + 2 stoneware mugs + open architecture book + scented candle!
    make_cylinder("Living_CoffeeCarafe", (tc_x - 0.08, tc_y + 0.08, 0.34), 0.048, 0.14, "matte_ceramic", "05_Furniture_Soft_Decor", segments=22, r2=0.026)
    make_cylinder("Living_Mug1", (tc_x + 0.06, tc_y + 0.11, 0.305), 0.032, 0.068, "matte_ceramic", "05_Furniture_Soft_Decor", segments=18)
    make_cylinder("Living_Mug2", (tc_x + 0.12, tc_y + 0.01, 0.305), 0.032, 0.068, "travertine", "05_Furniture_Soft_Decor", segments=18)
    build_open_book("Living_Tray_OpenBook", tc_x - 0.04, tc_y - 0.11, 0.272, rot_deg=24.0)
    build_reed_diffuser_and_candle("Living_Tray", tc_x + 0.05, tc_y - 0.02, 0.272)

    # Tall Sculptural Travertine Floor Amphora Vase + Dried Arching Stems at SW Living Corner
    vx, vy = 10.28, 0.62
    make_contact_ao("Living_Amphora", vx - 0.18, vx + 0.18, vy - 0.18, vy + 0.18, pad=0.09)
    make_cylinder("Living_AmphoraBody", (vx, vy, 0.34), 0.17, 0.68, "travertine", "05_Furniture_Soft_Decor", segments=28, r2=0.075, bevel=0.02)
    for si in range(6):
        sa = si * (math.pi / 3.0) + 0.2
        make_curved_tube(
            f"Living_DryStem_{si}",
            [(vx, vy, 0.66, 0.005), (vx + math.cos(sa) * 0.10, vy + math.sin(sa) * 0.10, 1.15, 0.004), (vx + math.cos(sa) * 0.24, vy + math.sin(sa) * 0.24, 1.48, 0.002)],
            "cashmere_throw",
            "06_Greenery_Plants",
            radial_segs=5,
        )

    # 自带设备：极简圆柱形白色空气净化器 (Bring-Over Minimalist Air Purifier!)
    apx, apy = 10.26, 6.72
    make_contact_ao("BringOver_AirPurifier", apx - 0.16, apx + 0.16, apy - 0.16, apy + 0.16, pad=0.08)
    make_cylinder("BringOver_AirPurifier_Body", (apx, apy, 0.32), 0.145, 0.64, "matte_ceramic", "05_Furniture_Soft_Decor", segments=32, bevel=0.018)
    make_cylinder("BringOver_AirPurifier_Grille", (apx, apy, 0.635), 0.125, 0.018, "dark_bronze_frame", "05_Furniture_Soft_Decor", segments=28)

    # --------------------------------------------------------------------------
    # 5) 餐厅烛光餐桌布置、餐边柜灯具 & 西厨意式咖啡角
    # --------------------------------------------------------------------------
    tx, ty = 13.15, 8.55
    for ci in range(6):
        cang = ci * (math.pi / 3.0) + math.pi / 6.0
        px, py = tx + math.cos(cang) * 0.68, ty + math.sin(cang) * 0.68
        make_cylinder(f"Dining_Placemat_{ci}", (px, py, 0.768), 0.175, 0.004, "taupe_cashmere", "05_Furniture_Soft_Decor", segments=28, bevel=0.0)
        make_cylinder(f"Dining_SoupBowl_{ci}", (px, py, 0.788), 0.075, 0.032, "matte_ceramic", "05_Furniture_Soft_Decor", segments=22, r2=0.05)
    # 2 Slender Tapered Brass Candlesticks with Glowing 2200K Candle Flames + Crystal Wine Decanter!
    for side, dy_c in [("L", -0.24), ("R", 0.24)]:
        make_cylinder(f"Dining_Candlestick_{side}", (tx + 0.14, ty + dy_c, 0.87), 0.032, 0.16, "antique_bronze", "05_Furniture_Soft_Decor", segments=18, r2=0.010)
        make_cylinder(f"Dining_TaperCandle_{side}", (tx + 0.14, ty + dy_c, 1.01), 0.008, 0.14, "ivory_linen", "05_Furniture_Soft_Decor", segments=12, bevel=0.0)
        make_cylinder(f"Dining_CandleFlame_{side}", (tx + 0.14, ty + dy_c, 1.095), 0.006, 0.024, "warm_candle", "05_Furniture_Soft_Decor", segments=10, r2=0.001, bevel=0.0)
    make_cylinder("Dining_WineDecanter", (tx - 0.22, ty + 0.10, 0.86), 0.075, 0.15, "amber_glass", "03_Windows_Doors_Glass", segments=22, r2=0.022)

    # West Dining Sideboard: Panthella Brass Dome Lamp + Picture Light + Travertine Sculpture
    build_panthella_lamp("Dining_Sideboard_Lamp", 10.18, 7.22, 0.87, scale=0.88)
    build_picture_light("PicLight_Dining_West", 9.96, 7.92, 2.34, 0.0, width=0.56)
    make_ring_annulus("Dining_Sideboard_Sculpture", 10.18, 8.42, 0.87, 1.05, 0.10, 0.055, "travertine", "05_Furniture_Soft_Decor", segments=24)

    # Open Kitchen Italian Espresso Barista Station + Walnut Cutting Board + Cruets
    make_box("Kitchen_EspressoMachine", 11.48, 11.86, 13.02, 13.38, 0.90, 1.22, "dark_bronze_frame", "05_Furniture_Soft_Decor", bevel=0.015)
    make_box("Kitchen_EspressoCupTray", 11.80, 11.94, 13.06, 13.34, 0.90, 0.92, "antique_bronze", "05_Furniture_Soft_Decor")
    make_cylinder("Kitchen_CoffeeGrinder", (11.66, 13.54, 1.06), 0.065, 0.32, "dark_bronze_frame", "05_Furniture_Soft_Decor", segments=20, r2=0.08)
    make_box("Kitchen_WalnutBoard", 13.15, 13.68, 11.72, 12.14, 0.92, 0.942, "black_walnut", "05_Furniture_Soft_Decor", bevel=0.006)
    make_cylinder("Kitchen_OliveOilBottle", (11.58, 11.45, 1.01), 0.032, 0.22, "amber_glass", "03_Windows_Doors_Glass", segments=16, r2=0.012)

    # --------------------------------------------------------------------------
    # 6) 电竞书房屏幕挂灯、竖屏副屏、耳机架与阅读落地灯
    # --------------------------------------------------------------------------
    # 2700K Asymmetric Monitor Lightbar atop 49" Curved OLED
    make_curved_tube("Esports_MonitorLightbar", [(3.56, 12.48, 1.33, 0.011), (3.56, 13.16, 1.33, 0.011)], "dark_bronze_frame", "05_Furniture_Soft_Decor", radial_segs=10)
    make_curved_tube("Esports_MonitorLightGlow", [(3.575, 12.50, 1.318, 0.006), (3.575, 13.14, 1.318, 0.006)], "led_2700k", "05_Furniture_Soft_Decor", radial_segs=8)
    # Secondary Vertical Coding/Chat Display on Left
    make_box("Esports_VertMonitor_Bezel", 3.60, 3.63, 11.54, 11.88, 0.84, 1.36, "dark_bronze_frame", "05_Furniture_Soft_Decor", bevel=0.005)
    make_fitted_vertical_panel("Esports_VertMonitor_Screen", (3.634, 11.56), (3.634, 11.86), 0.86, 1.34, "monitor_screen", "05_Furniture_Soft_Decor")
    # Walnut & Brass Headphone Stand + Headphones + Coffee Mug
    make_cylinder("Esports_HPStand_Base", (3.72, 13.76, 0.78), 0.055, 0.015, "black_walnut", "05_Furniture_Soft_Decor", segments=20)
    make_cylinder("Esports_HPStand_Rod", (3.72, 13.76, 0.90), 0.008, 0.24, "antique_bronze", "05_Furniture_Soft_Decor", segments=12)
    make_ring_annulus("Esports_Headphones", 3.72, 13.76, 0.94, 1.04, 0.085, 0.065, "cognac_leather", "05_Furniture_Soft_Decor", segments=20)
    make_cylinder("Esports_CoffeeMug", (3.88, 12.36, 0.81), 0.034, 0.072, "matte_ceramic", "05_Furniture_Soft_Decor", segments=18)
    # Slender Brass Reading Floor Lamp beside Reading Chair
    make_cylinder("Esports_FloorLamp_Foot", (5.68, 11.36, 0.015), 0.13, 0.025, "antique_bronze", "05_Furniture_Soft_Decor", segments=24)
    make_curved_tube("Esports_FloorLamp_Pole", [(5.68, 11.36, 0.025, 0.011), (5.68, 11.36, 1.48, 0.009), (5.48, 11.66, 1.56, 0.008)], "antique_bronze", "05_Furniture_Soft_Decor", radial_segs=8)
    make_cylinder("Esports_FloorLamp_Cone", (5.48, 11.66, 1.51), 0.09, 0.09, "alabaster_glow", "05_Furniture_Soft_Decor", segments=22, r2=0.03)

    # --------------------------------------------------------------------------
    # 7) 主卧全身穿衣镜、挂画灯、衣帽间包包鞋履 & 主卫浴缸红酒香薰毛巾架
    # --------------------------------------------------------------------------
    # Leaning Full-Length Black Walnut & Brass Floor Mirror in Master Suite
    make_box("Master_FloorMirror_Frame", 2.12, 2.20, 4.10, 4.82, 0.02, 2.08, "black_walnut", "04_Millwork_Walnut_Stone", bevel=0.01)
    make_box("Master_FloorMirror_Glass", 2.20, 2.215, 4.14, 4.78, 0.06, 2.04, "mirror", "04_Millwork_Walnut_Stone")
    # West Master Wall Horizontal Gallery Art + Picture Light
    make_framed_artwork("Art_Master_West", (2.08, 2.48), 0.0, 1.26, 0.84, 1.58)
    build_picture_light("PicLight_Master_West", 2.08, 2.48, 2.08, 0.0, width=0.68)
    # Bedside Water Carafe & Candle
    build_reed_diffuser_and_candle("Master_Bedside", 5.72, 1.02, 0.472)

    # Open Walk-in Closet: Structured Leather Handbags & Paired Shoes & Perfume Tray!
    for wi in range(5):
        wx_mid = 0.56 + wi * 0.87
        make_box(f"Closet_Handbag_{wi}", wx_mid - 0.13, wx_mid + 0.13, 6.42, 6.62, 0.99, 1.19, "cognac_leather" if wi % 2 == 0 else "cream_boucle", "05_Furniture_Soft_Decor", bevel=0.025)
        make_box(f"Closet_ShoeL_{wi}", wx_mid - 0.14, wx_mid - 0.04, 6.38, 6.62, 0.49, 0.57, "dark_bronze_frame" if wi % 2 == 0 else "cognac_leather", "05_Furniture_Soft_Decor", bevel=0.015)
        make_box(f"Closet_ShoeR_{wi}", wx_mid + 0.02, wx_mid + 0.12, 6.38, 6.62, 0.49, 0.57, "dark_bronze_frame" if wi % 2 == 0 else "cognac_leather", "05_Furniture_Soft_Decor", bevel=0.015)
    build_reed_diffuser_and_candle("Closet_Vanity", 0.34, 5.26, 0.782)

    # 8.5㎡ Master Bath Spa Details: Rolled Spa Towel, Wine Glass & Glowing Candle on Bathtub Caddy + Walnut Bath Stool + Heated Bronze Towel Rail!
    make_cylinder("MasterBath_CaddyTowel", (1.02, 0.62, 0.635), 0.038, 0.22, "ivory_linen", "05_Furniture_Soft_Decor", segments=18, rot_euler=(0, math.pi * 0.5, 0))
    make_cylinder("MasterBath_CaddyCandle", (1.02, 1.02, 0.632), 0.026, 0.06, "warm_candle", "05_Furniture_Soft_Decor", segments=16)
    make_cylinder("MasterBath_CaddyWine", (1.02, 0.88, 0.65), 0.028, 0.09, "smoked_glass", "03_Windows_Doors_Glass", segments=16, r2=0.034)
    make_cylinder("MasterBath_WalnutStool", (0.34, 1.12, 0.23), 0.16, 0.46, "black_walnut", "05_Furniture_Soft_Decor", segments=24, r2=0.13, bevel=0.015)
    # Wall-mounted Brushed-Bronze Heated Towel Rail + Draped Waffle Bath Towel on East Wall
    for tz in (1.10, 1.35, 1.60):
        make_curved_tube(f"MasterBath_TowelBar_{tz:.2f}", [(1.92, 1.10, tz, 0.010), (1.84, 1.10, tz, 0.010), (1.84, 1.56, tz, 0.010), (1.92, 1.56, tz, 0.010)], "antique_bronze", "04_Millwork_Walnut_Stone", radial_segs=8)
    make_draped_blanket("MasterBath_HangingTowel", 1.83, 1.88, 1.16, 1.50, 1.36, drop_axis="x-", drop_len=0.52, mat_key="ivory_linen")
    build_reed_diffuser_and_candle("MasterBath_Vanity", 0.36, 2.70, 0.852)


# ==============================================================================
# 10C. V4 LUXURY SMART HOME OLED PANELS, KNURLED BRASS SWITCHES & NIGHT FOOTLIGHTS
#      (All switch meshes prefixed `Switch_` for real-time interactive scene click!)
# ==============================================================================
def build_smart_touch_panel_combo(tag, wall_xy, normal_deg, z_center=1.32):
    """
    Moorgen / Aqara-style 2-Gang Flush Dark-Bronze Bezel Smart Panel:
    - Left 86x86mm HD OLED Smart Central Screen (fitted `smart_panel_ui.jpg` glowing softly!)
    - Right 86x86mm 4-Key Tactile Piano Scene Keypad + Brushed Brass Dividers + 4 Warm Amber Status LEDs!
    """
    rad = math.radians(normal_deg)
    nx, ny = math.cos(rad), math.sin(rad)
    tx, ty = -ny, nx
    wx, wy = wall_xy

    def panel_part(sub, out_d, along_t, dz, sx, sy, sz, mat_k, bev=0.0015):
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
        if bev > 0:
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=min(bev, min(sx, sy, sz) * 0.35), segments=2, affect='EDGES')
        mesh = bpy.data.meshes.new(f"Switch_{tag}_{sub}")
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(f"Switch_{tag}_{sub}", mesh)
        obj.location = (wx + nx * out_d + tx * along_t, wy + ny * out_d + ty * along_t, z_center + dz)
        obj.rotation_euler = (0.0, 0.0, rad)
        link_obj(obj, "04_Millwork_Walnut_Stone")
        bpy.context.view_layer.update()
        assign_mat(obj, mat_k, uv_scale=0.3)
        return obj

    # Integrated 2-gang ultra-slim brushed dark-bronze outer frame (176mm wide x 90mm tall x 7mm thin)
    panel_part("OuterFrame", 0.0035, 0.0, 0.0, 0.007, 0.178, 0.090, "dark_bronze_frame", bev=0.002)
    panel_part("BrassTrim", 0.005, 0.0, 0.0, 0.005, 0.172, 0.084, "antique_bronze", bev=0.001)

    # Left Gang (-0.043m): Glowing Smart Home OLED Glass Screen
    scr_cx = wx + nx * 0.0082 - tx * 0.043
    scr_cy = wy + ny * 0.0082 - ty * 0.043
    p1 = (scr_cx - tx * 0.038, scr_cy - ty * 0.038)
    p2 = (scr_cx + tx * 0.038, scr_cy + ty * 0.038)
    make_fitted_vertical_panel(f"Switch_{tag}_OLED", p1, p2, z_center - 0.038, z_center + 0.038, "smart_screen", "04_Millwork_Walnut_Stone")

    # Right Gang (+0.043m): 4 Piano Rocker Keys + 4 Glowing Warm Amber Status Dots!
    for ki in range(4):
        kt = 0.043 - 0.0285 + ki * 0.019
        panel_part(f"Key_{ki}", 0.0085, kt, 0.0, 0.005, 0.017, 0.074, "dark_bronze_frame", bev=0.001)
        panel_part(f"LED_{ki}", 0.0112, kt, 0.024, 0.002, 0.006, 0.0022, "led_2700k", bev=0.0)


def build_brass_toggle_switch(tag, wall_xy, normal_deg, z_center=1.28, levers=3):
    """Buster+Punch-style Brushed Dark-Bronze 86x86mm Plate + Knurled Antique-Brass Toggle Levers & Locator Glow."""
    rad = math.radians(normal_deg)
    nx, ny = math.cos(rad), math.sin(rad)
    tx, ty = -ny, nx
    wx, wy = wall_xy

    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(0.006, 0.088, 0.088), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0015, segments=2, affect='EDGES')
    mesh = bpy.data.meshes.new(f"Switch_{tag}_Plate")
    bm.to_mesh(mesh)
    bm.free()
    plate = bpy.data.objects.new(f"Switch_{tag}_Plate", mesh)
    plate.location = (wx + nx * 0.003, wy + ny * 0.003, z_center)
    plate.rotation_euler = (0.0, 0.0, rad)
    link_obj(plate, "04_Millwork_Walnut_Stone")
    bpy.context.view_layer.update()
    assign_mat(plate, "dark_bronze_frame", uv_scale=0.2)

    span = 0.046 if levers > 1 else 0.0
    for li in range(levers):
        off_t = -span * 0.5 + (span * li / max(1, levers - 1)) if levers > 1 else 0.0
        bx = wx + nx * 0.007 + tx * off_t
        by = wy + ny * 0.007 + ty * off_t
        # Knurled brass collar + angled toggle pin + tiny 2700K locator dot
        make_cylinder(f"Switch_{tag}_Collar_{li}", (bx, by, z_center), 0.0055, 0.005, "antique_bronze", "04_Millwork_Walnut_Stone", segments=14, bevel=0.0, rot_euler=(0, math.pi * 0.5, rad))
        tip_x = bx + nx * 0.015
        tip_y = by + ny * 0.015
        make_curved_tube(f"Switch_{tag}_Toggle_{li}", [(bx, by, z_center, 0.0024), (tip_x, tip_y, z_center + 0.007, 0.0032)], "antique_bronze", "04_Millwork_Walnut_Stone", radial_segs=10)
        make_cylinder(f"Switch_{tag}_Dot_{li}", (bx + nx * 0.001, by + ny * 0.001, z_center - 0.024), 0.0016, 0.002, "led_2700k", "04_Millwork_Walnut_Stone", segments=10, bevel=0.0, rot_euler=(0, math.pi * 0.5, rad))


def build_power_track_outlet(tag, wall_xy, normal_deg, z_center, length=0.54, adapters=3):
    """Sleek Matte-Black & Brushed-Brass Linear Power Track + Round Twist-Lock Socket Adapters with Amber Halo!"""
    rad = math.radians(normal_deg)
    nx, ny = math.cos(rad), math.sin(rad)
    tx, ty = -ny, nx
    wx, wy = wall_xy

    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(0.014, length, 0.082), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.003, segments=2, affect='EDGES')
    mesh = bpy.data.meshes.new(f"PowerTrack_{tag}_Rail")
    bm.to_mesh(mesh)
    bm.free()
    rail = bpy.data.objects.new(f"PowerTrack_{tag}_Rail", mesh)
    rail.location = (wx + nx * 0.007, wy + ny * 0.007, z_center)
    rail.rotation_euler = (0.0, 0.0, rad)
    link_obj(rail, "04_Millwork_Walnut_Stone")
    bpy.context.view_layer.update()
    assign_mat(rail, "dark_bronze_frame", uv_scale=0.5)

    # Center brass power slot groove
    p1 = (wx + nx * 0.0145 - tx * (length * 0.46), wy + ny * 0.0145 - ty * (length * 0.46), z_center, 0.0022)
    p2 = (wx + nx * 0.0145 + tx * (length * 0.46), wy + ny * 0.0145 + ty * (length * 0.46), z_center, 0.0022)
    make_curved_tube(f"PowerTrack_{tag}_Slot", [p1, p2], "antique_bronze", "04_Millwork_Walnut_Stone", radial_segs=8)

    for ai in range(adapters):
        at = -length * 0.32 + (length * 0.64) * (ai / max(1, adapters - 1))
        ax = wx + nx * 0.018 + tx * at
        ay = wy + ny * 0.018 + ty * at
        make_cylinder(f"PowerTrack_{tag}_Adapter_{ai}", (ax, ay, z_center), 0.030, 0.014, "dark_bronze_frame", "04_Millwork_Walnut_Stone", segments=24, bevel=0.002, rot_euler=(0, math.pi * 0.5, rad))
        make_cylinder(f"PowerTrack_{tag}_Halo_{ai}", (ax - nx * 0.003, ay - ny * 0.003, z_center), 0.0315, 0.003, "led_2700k", "04_Millwork_Walnut_Stone", segments=24, bevel=0.0, rot_euler=(0, math.pi * 0.5, rad))


def build_night_footlight(tag, wall_xy, normal_deg, z_center=0.24):
    """Recessed 86x86mm Motion-Sensor Night Footlight casting warm 2700K glow onto the floor."""
    rad = math.radians(normal_deg)
    nx, ny = math.cos(rad), math.sin(rad)
    wx, wy = wall_xy
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(0.006, 0.086, 0.086), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.0015, segments=2, affect='EDGES')
    mesh = bpy.data.meshes.new(f"Footlight_{tag}_Frame")
    bm.to_mesh(mesh)
    bm.free()
    fl = bpy.data.objects.new(f"Footlight_{tag}_Frame", mesh)
    fl.location = (wx + nx * 0.003, wy + ny * 0.003, z_center)
    fl.rotation_euler = (0.0, 0.0, rad)
    link_obj(fl, "04_Millwork_Walnut_Stone")
    bpy.context.view_layer.update()
    assign_mat(fl, "dark_bronze_frame", uv_scale=0.2)

    bm_g = bmesh.new()
    bmesh.ops.create_cube(bm_g, size=1.0)
    bmesh.ops.scale(bm_g, vec=(0.004, 0.056, 0.018), verts=bm_g.verts)
    gmesh = bpy.data.meshes.new(f"Footlight_{tag}_Glow")
    bm_g.to_mesh(gmesh)
    bm_g.free()
    gl = bpy.data.objects.new(f"Footlight_{tag}_Glow", gmesh)
    gl.location = (wx + nx * 0.0055, wy + ny * 0.0055, z_center - 0.010)
    gl.rotation_euler = (0.0, 0.0, rad)
    link_obj(gl, "04_Millwork_Walnut_Stone")
    bpy.context.view_layer.update()
    assign_mat(gl, "led_2700k", uv_scale=0.2)


def build_smart_switches_and_footlights():
    # 1) 6 Prime Multi-Gang Smart OLED Central Touch Panels + 4-Button Scene Keypads
    build_smart_touch_panel_combo("Foyer_Welcome", (3.62, 10.48), -90.0, z_center=1.34)
    # Right beside Foyer OLED panel: Buster+Punch Knurled Antique-Brass 3-Gang Toggle Switch (aligned side-by-side!)
    build_brass_toggle_switch("Foyer_BrassScene", (3.83, 10.48), -90.0, z_center=1.34, levers=3)

    build_smart_touch_panel_combo("Living_Dining_Hub", (9.91, 6.64), 0.0, z_center=1.34)
    build_brass_toggle_switch("Living_Dining_Toggle", (9.91, 6.84), 0.0, z_center=1.34, levers=3)
    build_smart_touch_panel_combo("Kitchen_Entry", (11.37, 10.82), 0.0, z_center=1.32)
    build_smart_touch_panel_combo("Esports_Entry", (6.13, 12.22), 180.0, z_center=1.32)
    build_smart_touch_panel_combo("Master_Entry", (6.13, 5.38), 180.0, z_center=1.32)
    build_smart_touch_panel_combo("Master_BedsideN", (6.02, 3.92), 180.0, z_center=0.66)

    # 2) 10 Knurled Antique-Brass Toggle Switch Panels beside Every Room Doorway & Bedside!
    build_brass_toggle_switch("Master_BedsideS", (6.02, 1.05), 180.0, z_center=0.66, levers=3)
    build_brass_toggle_switch("MasterBath_Door", (2.07, 3.74), 0.0, z_center=1.30, levers=3)
    build_brass_toggle_switch("Corridor_MasterDoor", (6.27, 5.38), 0.0, z_center=1.30, levers=3)
    build_brass_toggle_switch("BedroomA_Door", (7.70, 4.52), 90.0, z_center=1.30, levers=2)
    build_brass_toggle_switch("BedroomA_Bedside", (9.60, 3.16), 180.0, z_center=0.64, levers=2)
    build_brass_toggle_switch("BathA_Door", (7.93, 5.65), 180.0, z_center=1.30, levers=2)
    build_brass_toggle_switch("NewStorage_Door", (7.93, 8.24), 180.0, z_center=1.30, levers=1)
    build_brass_toggle_switch("Storage800_Door", (6.27, 7.08), 0.0, z_center=1.30, levers=1)
    build_brass_toggle_switch("BedroomB_Door", (8.07, 12.24), 0.0, z_center=1.30, levers=3)
    build_brass_toggle_switch("PublicBath_Door", (6.42, 12.38), -90.0, z_center=1.30, levers=2)

    # 3) 3 Linear Matte-Black & Brass Power Track Outlets (电力轨道插座)
    build_power_track_outlet("Kitchen_Barista", (11.42, 12.95), 0.0, z_center=1.06, length=0.56, adapters=3)
    build_power_track_outlet("Dining_Sideboard", (9.96, 7.62), 0.0, z_center=0.98, length=0.48, adapters=2)
    build_power_track_outlet("Esports_Desk", (4.85, 14.64), -90.0, z_center=0.88, length=0.52, adapters=3)

    # 4) 6 Recessed Motion-Sensor Night Footlights (感应地脚夜灯)
    build_night_footlight("Foyer_South", (5.58, 8.82), 90.0)
    build_night_footlight("Crossroads_North", (7.10, 12.38), -90.0)
    build_night_footlight("Corridor_West", (6.27, 5.15), 0.0)
    build_night_footlight("Corridor_East", (7.93, 6.20), 180.0)
    build_night_footlight("Master_ToBath", (2.07, 3.74), 0.0)
    build_night_footlight("Living_Entry", (9.91, 6.64), 0.0)


# ==============================================================================
# 11. HIGH-CONTRAST ARCHITECTURAL LIGHTING & CAMERAS FOR CYCLES RENDERS
# ==============================================================================
def setup_lights_and_cameras():
    world = bpy.data.worlds.new("Xiangjiangwan_GalleryDusk")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        # Warm charcoal-taupe dusk ambient sky so renders have rich shadow depth & zero whiteout!
        bg.inputs["Color"].default_value = (0.20, 0.17, 0.15, 1.0)
        bg.inputs["Strength"].default_value = 0.75

    # Low raking golden-hour afternoon river sunlight through East & Curved SE panoramic glass!
    sun_data = bpy.data.lights.new(name="Sun_RiverGoldenHour", type='SUN')
    sun_data.energy = 3.4
    sun_data.color = (1.0, 0.89, 0.73)
    sun_data.angle = math.radians(3.5)
    sun_obj = bpy.data.objects.new(name="Sun_RiverGoldenHour", object_data=sun_data)
    sun_obj.location = (24.0, -7.0, 12.0)
    sun_obj.rotation_euler = (math.radians(62.0), math.radians(20.0), math.radians(-56.0))
    link_obj(sun_obj, "08_Cameras_Lights")

    room_lights = [
        ("Area_Living", (13.05, 3.85, 2.52), 3.4, 95.0),
        ("Area_Dining", (13.15, 8.55, 2.52), 2.6, 75.0),
        ("Area_Crossroads", (7.10, 9.65, 2.48), 1.5, 45.0),
        ("Area_Kitchen", (13.85, 12.25, 2.52), 2.4, 65.0),
        ("Area_Esports", (4.70, 12.65, 2.50), 2.0, 52.0),
        ("Area_Master", (4.10, 2.65, 2.52), 2.6, 72.0),
        ("Area_Closet", (2.30, 5.85, 2.48), 1.8, 42.0),
        ("Area_MasterBath", (1.00, 2.50, 2.48), 1.5, 38.0),
    ]
    for (lname, loc, sz, eng) in room_lights:
        ld = bpy.data.lights.new(name=lname, type='AREA')
        ld.shape = 'SQUARE'
        ld.size = sz
        ld.energy = eng
        ld.color = (1.0, 0.86, 0.66)
        lo = bpy.data.objects.new(name=lname, object_data=ld)
        lo.location = loc
        link_obj(lo, "08_Cameras_Lights")

    def add_cam(cname, pos, target, lens=22.0):
        cd = bpy.data.cameras.new(name=cname)
        cd.lens = lens
        cd.clip_start = 0.08
        cd.clip_end = 120.0
        co = bpy.data.objects.new(name=cname, object_data=cd)
        co.location = pos
        direction = Vector(target) - Vector(pos)
        co.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        link_obj(co, "08_Cameras_Lights")
        return co

    cams = {
        "Cam_00_BirdsEye_Cutaway": add_cam("Cam_00_BirdsEye_Cutaway", (11.0, -7.2, 19.2), (8.45, 7.05, 0.45), lens=26.0),
        "Cam_01_Living_110Cinema": add_cam("Cam_01_Living_110Cinema", (15.75, 1.65, 1.48), (10.15, 4.10, 1.24), lens=18.5),
        "Cam_02_Crossroads_Foyer": add_cam("Cam_02_Crossroads_Foyer", (4.20, 9.65, 1.50), (9.50, 9.35, 1.28), lens=17.5),
        "Cam_03_Dining_Fireplace_Glass": add_cam("Cam_03_Dining_Fireplace_Glass", (11.20, 9.75, 1.48), (15.35, 2.45, 1.10), lens=18.5),
        "Cam_04_MasterSuite_OpenCloset": add_cam("Cam_04_MasterSuite_OpenCloset", (2.50, 0.95, 1.48), (4.50, 5.35, 1.12), lens=18.0),
        "Cam_05_Esports_Study": add_cam("Cam_05_Esports_Study", (5.80, 11.05, 1.46), (3.65, 13.70, 1.12), lens=17.5),
    }
    scene.camera = cams["Cam_00_BirdsEye_Cutaway"]
    return cams


# ==============================================================================
# 12. BUILD ALL, EXPORT GLB & RENDER HIGH-CONTRAST CYCLES PREVIEWS
# ==============================================================================
print(">>> Building v2 Ultra-Detail 乾道湘江湾 232㎡ Architectural Masterpiece ...")
build_floors()
build_walls_windows_and_curtains()
build_living_room_masterpiece()
build_dining_and_open_kitchen()
build_foyer_and_storage_rooms()
build_esports_study_room()
build_master_suite_and_bedrooms()
build_ceilings_and_av()
build_immersive_home_soul_and_lamps()
build_smart_switches_and_footlights()
CAMS = setup_lights_and_cameras()

mesh_objs = [o for o in bpy.data.objects if o.type == 'MESH']
total_polys = sum(len(o.data.polygons) for o in mesh_objs)
print(f">>> v2 Geometry built: {len(mesh_objs)} mesh objects, {total_polys} polygons.")

bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
print(f">>> Saved native Blender file: {BLEND_OUT} ({os.path.getsize(BLEND_OUT)//1024} KB)")

bpy.ops.object.select_all(action='DESELECT')
for o in mesh_objs:
    o.select_set(True)

bpy.ops.export_scene.gltf(
    filepath=GLB_OUT,
    export_format='GLB',
    use_selection=True,
    export_apply=True,
    export_texcoords=True,
    export_normals=True,
    export_materials='EXPORT',
    export_image_format='AUTO',
    export_jpeg_quality=90,
)
print(f">>> Exported WebGL GLB: {GLB_OUT} ({os.path.getsize(GLB_OUT)//1024} KB)")

if "--render-previews" in sys.argv:
    scene.render.engine = 'CYCLES'
    try:
        scene.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
    prefs = bpy.context.preferences
    if 'cycles' in prefs.addons:
        cprefs = prefs.addons['cycles'].preferences
        try:
            cprefs.compute_device_type = 'METAL'
            cprefs.get_devices()
            for d in cprefs.devices:
                d.use = True
            scene.cycles.device = 'GPU'
        except Exception:
            pass

    scene.cycles.samples = 56
    try:
        scene.cycles.use_denoising = True
    except Exception:
        pass
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 960
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.image_settings.quality = 93

    COLLECTIONS["07_Ceilings_LED_AV"].hide_render = True
    scene.camera = CAMS["Cam_00_BirdsEye_Cutaway"]
    scene.render.filepath = os.path.join(RENDER_DIR, "blender_00_birdseye_cutaway.jpg")
    bpy.ops.render.render(write_still=True)

    COLLECTIONS["07_Ceilings_LED_AV"].hide_render = False
    for cam_key, fname in [
        ("Cam_01_Living_110Cinema", "blender_01_living_cinema.jpg"),
        ("Cam_02_Crossroads_Foyer", "blender_02_crossroads_foyer.jpg"),
        ("Cam_03_Dining_Fireplace_Glass", "blender_03_dining_curved_glass.jpg"),
        ("Cam_04_MasterSuite_OpenCloset", "blender_04_master_suite.jpg"),
        ("Cam_05_Esports_Study", "blender_05_esports_study.jpg"),
    ]:
        scene.camera = CAMS[cam_key]
        scene.render.filepath = os.path.join(RENDER_DIR, fname)
        bpy.ops.render.render(write_still=True)

    scene.camera = CAMS["Cam_00_BirdsEye_Cutaway"]
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    print(">>> All v2 Blender Cycles high-contrast renders completed!")
