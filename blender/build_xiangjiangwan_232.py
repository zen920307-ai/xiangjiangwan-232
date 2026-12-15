#!/usr/bin/env python3
"""
Lucien & 拯 · 乾道湘江湾 232㎡ 全屋 1:1 毫米级精细 Blender 3D 建模与 GLB 导出脚本
Compatible with Blender 4.5 LTS (Apple Silicon arm64) & Three.js WebGL glTF 2.0.

Key Architectural & Material Highlights:
- 公区通铺乳白色无缝哑光柔光砖 (Roughness ~0.36 丝绒柔光漫反射 + 同色微缝 + 极简暗藏踢脚线)
- 卧室区通铺北美黑胡桃木宽板地板；三卫微水泥柔光石材地面
- 80% 乳白肌理艺术漆 + 20% 北美黑胡桃木圆弧格栅/护墙板 + 宝格丽紫金花/黑金花奢石
- [Image #3] 1.80m × 1.80m 四斜切面十字路口 (八角星钻奢石古铜拼花 + 四面斜角壁灯 + 八角暗藏灯槽)
- 卫生间 A 正北方新建封闭储物间 (北墙与 800 库平齐 y=8.75，内置多层胡桃木发光层板)
- 江景大客厅：东墙 1.1m 全包边无镂空壁炉柱 + 东南 90° 大圆弧转角落地江景玻璃幕墙；
  西墙 110 寸巨幕悬浮发光背景墙 + 两侧 3D 半圆胡桃木格栅塔与紫金花奢石壁龛；
  意式 Camaleonda 拉扣羊羔绒模块沙发靠东窗布置（无茶几）+ 干邑真皮单椅 + 橄榄树；
  顶部自带投影仪 + 4 只嵌入式 Bose 950 吸顶音箱 + 全屋 2700K 无主灯暗藏灯带
- 1.8m 卡拉卡塔紫金花圆桌餐厅（无吊灯）+ 5.4m 开放式岛台西厨 + 阳台 B 胡桃木高柜群
- 左上角 10.4㎡ 黑胡桃木电竞房+书房（L型悬浮桌 + 49寸带鱼屏 + 水冷海景房主机 + 3D格栅灯带墙）
- 左下角 24.2㎡ 主卧 + 全敞开 L 型黑胡桃木玻璃衣帽间 + 8.5㎡ 独立浴缸双台盆主卫 + 次卧 A/B + 卫 A/公卫
"""

import os
import sys
import math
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
CEIL_Z = 2.85


# ==============================================================================
# 1. SCENE RESET & COLLECTIONS
# ==============================================================================
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    scene.unit_settings.length_unit = 'METERS'
    return scene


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
# 2. PBR MATERIAL BUILDER (100% Blender Cycles/EEVEE + glTF 2.0 Compatible)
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


def get_bsdf_input(bsdf, candidates):
    for name in candidates:
        if name in bsdf.inputs:
            return bsdf.inputs[name]
    return None


def make_pbr_mat(
    name,
    base_color=(0.9, 0.9, 0.9, 1.0),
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
    transmission=0.0,
    emission_color=None,
    emission_strength=0.0,
    double_sided=True,
):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = not double_sided

    if alpha < 0.999:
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
    out.location = (420, 0)

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (80, 0)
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
    # 核心：公区乳白色无缝哑光柔光砖地板（丝绒漫反射 + 同色环氧微缝 + 柔润微釉层）
    "soft_matte_tile": make_pbr_mat(
        "Mat_SoftMattePorcelain_Tile",
        albedo_tex="soft_matte_tile_albedo.jpg",
        rough_tex="soft_matte_tile_roughness.jpg",
        normal_tex="soft_matte_tile_normal.png",
        normal_strength=0.22,
        roughness=0.36,
        specular_level=0.54,
        coat_weight=0.12,
        coat_roughness=0.34,
    ),
    # 卧室北美深黑胡桃木宽板木地板
    "walnut_floor": make_pbr_mat(
        "Mat_BlackWalnut_WidePlankFloor",
        albedo_tex="walnut_floor_albedo.jpg",
        rough_tex="walnut_floor_roughness.jpg",
        normal_tex="walnut_floor_normal.png",
        normal_strength=0.32,
        roughness=0.40,
        coat_weight=0.06,
        coat_roughness=0.38,
    ),
    # 北美黑胡桃木护墙板/定制柜/格栅/家具木作
    "black_walnut": make_pbr_mat(
        "Mat_AmericanBlackWalnut",
        albedo_tex="black_walnut_albedo.jpg",
        rough_tex="black_walnut_roughness.jpg",
        normal_tex="black_walnut_normal.png",
        normal_strength=0.18,
        roughness=0.38,
        coat_weight=0.08,
        coat_roughness=0.35,
    ),
    # 乳白色肌理艺术漆墙面与雕塑吊顶
    "milky_plaster": make_pbr_mat(
        "Mat_MilkyArtisticPlaster",
        albedo_tex="milky_plaster_albedo.jpg",
        rough_tex="milky_plaster_roughness.jpg",
        normal_tex="milky_plaster_normal.png",
        normal_strength=0.24,
        roughness=0.78,
        specular_level=0.28,
    ),
    # 墙顶截面装饰封边色（开顶鸟瞰时墙体顶面显高级深胡桃木/暖灰截面线）
    "wall_cap": make_pbr_mat(
        "Mat_WallSectionCap",
        base_color=(0.24, 0.19, 0.16, 1.0),
        roughness=0.65,
    ),
    # 三卫暖白微水泥柔光防滑石材
    "bath_microcement": make_pbr_mat(
        "Mat_WarmMicrocement_Bath",
        albedo_tex="milky_plaster_albedo.jpg",
        normal_tex="milky_plaster_normal.png",
        normal_strength=0.35,
        roughness=0.52,
        specular_level=0.38,
    ),
    # 宝格丽卡拉卡塔紫金花奢石 (Calacatta Viola)
    "calacatta_viola": make_pbr_mat(
        "Mat_CalacattaViola_Marble",
        albedo_tex="calacatta_viola_albedo.jpg",
        rough_tex="calacatta_viola_roughness.jpg",
        roughness=0.22,
        coat_weight=0.18,
        coat_roughness=0.18,
    ),
    # 黑金花奢石 (Nero Marquina)
    "nero_marquina": make_pbr_mat(
        "Mat_NeroMarquina_Marble",
        albedo_tex="nero_marquina_albedo.jpg",
        rough_tex="nero_marquina_roughness.jpg",
        roughness=0.24,
        coat_weight=0.16,
        coat_roughness=0.20,
    ),
    # 洞石花盆与雕塑器皿 (Warm Travertine)
    "travertine": make_pbr_mat(
        "Mat_RomanTravertine",
        base_color=(0.84, 0.79, 0.71, 1.0),
        normal_tex="milky_plaster_normal.png",
        normal_strength=0.85,
        roughness=0.68,
    ),
    # 意式奶油羊羔绒 (Cream Bouclé)
    "cream_boucle": make_pbr_mat(
        "Mat_ItalianCreamBoucle",
        albedo_tex="cream_boucle_albedo.jpg",
        normal_tex="cream_boucle_normal.png",
        normal_strength=1.10,
        roughness=0.88,
        specular_level=0.18,
    ),
    # 手工编织羊毛地毯
    "wool_rug": make_pbr_mat(
        "Mat_HandwovenWoolRug",
        albedo_tex="wool_rug_albedo.jpg",
        normal_tex="wool_rug_normal.png",
        normal_strength=0.95,
        roughness=0.92,
        specular_level=0.12,
    ),
    # 干邑色马鞍真皮 (Cognac Saddle Leather)
    "cognac_leather": make_pbr_mat(
        "Mat_CognacSaddleLeather",
        albedo_tex="cognac_leather_albedo.jpg",
        rough_tex="cognac_leather_roughness.jpg",
        roughness=0.40,
        coat_weight=0.05,
    ),
    # 亚麻床品奶油白与暖灰抱枕
    "ivory_linen": make_pbr_mat(
        "Mat_IvorySoftLinen",
        base_color=(0.94, 0.92, 0.88, 1.0),
        normal_tex="cream_boucle_normal.png",
        normal_strength=0.40,
        roughness=0.85,
    ),
    "taupe_fabric": make_pbr_mat(
        "Mat_WarmTaupeFabric",
        base_color=(0.56, 0.49, 0.43, 1.0),
        normal_tex="cream_boucle_normal.png",
        normal_strength=0.50,
        roughness=0.84,
    ),
    # 哑光肤感乳白烤漆橱柜
    "matte_cream_lacquer": make_pbr_mat(
        "Mat_MatteCreamLacquer",
        base_color=(0.93, 0.91, 0.87, 1.0),
        roughness=0.34,
        specular_level=0.46,
    ),
    # 拉丝古铜五金/嵌条/灯体/龙头
    "antique_bronze": make_pbr_mat(
        "Mat_BrushedAntiqueBronze",
        base_color=(0.64, 0.49, 0.33, 1.0),
        metallic=0.88,
        roughness=0.30,
    ),
    # 极窄深古铜黑窗框/投影边框
    "dark_bronze_frame": make_pbr_mat(
        "Mat_SlimDarkBronzeFrame",
        base_color=(0.11, 0.09, 0.08, 1.0),
        metallic=0.78,
        roughness=0.34,
    ),
    # 110寸黑栅抗光幕布 (ALR Projection Screen with subtle warm cinema preview sheen)
    "alr_screen": make_pbr_mat(
        "Mat_110Inch_ALR_Screen",
        base_color=(0.16, 0.16, 0.17, 1.0),
        metallic=0.15,
        roughness=0.28,
        emission_color=(0.24, 0.21, 0.18),
        emission_strength=0.35,
    ),
    # 超白落地江景玻璃
    "river_glass": make_pbr_mat(
        "Mat_ArchitecturalRiverGlass",
        base_color=(0.76, 0.86, 0.89, 1.0),
        metallic=0.05,
        roughness=0.06,
        alpha=0.20,
        transmission=0.82,
        specular_level=0.9,
    ),
    # 茶色烟熏钢化玻璃柜门/淋浴隔断
    "smoked_glass": make_pbr_mat(
        "Mat_TintedSmokedGlass",
        base_color=(0.22, 0.17, 0.14, 1.0),
        metallic=0.10,
        roughness=0.08,
        alpha=0.34,
        transmission=0.65,
    ),
    # 浴室银镜
    "mirror": make_pbr_mat(
        "Mat_SilverMirror",
        base_color=(0.94, 0.95, 0.96, 1.0),
        metallic=0.98,
        roughness=0.04,
    ),
    # 哑光白人造石独立浴缸/洁具/投影仪机身
    "matte_ceramic": make_pbr_mat(
        "Mat_MatteWhiteStoneware",
        base_color=(0.96, 0.95, 0.93, 1.0),
        roughness=0.26,
    ),
    # 黑色电器玻璃 (嵌入式蒸烤箱/电磁炉/曲面显示器)
    "appliance_black_glass": make_pbr_mat(
        "Mat_ApplianceBlackGlass",
        base_color=(0.04, 0.04, 0.045, 1.0),
        metallic=0.2,
        roughness=0.12,
    ),
    # 2700K 无主灯暖光暗藏灯带 & 雪花石膏发光壁灯
    "led_2700k": make_pbr_mat(
        "Mat_LED_Warm2700K",
        base_color=(1.0, 0.89, 0.72, 1.0),
        roughness=0.2,
        emission_color=(1.0, 0.84, 0.58),
        emission_strength=4.5,
    ),
    "alabaster_glow": make_pbr_mat(
        "Mat_AlabasterSconceGlow",
        base_color=(0.99, 0.93, 0.82, 1.0),
        roughness=0.35,
        emission_color=(1.0, 0.85, 0.62),
        emission_strength=3.2,
    ),
    # 3D 仿真壁炉琥珀火焰芯
    "fireplace_flame": make_pbr_mat(
        "Mat_3DFireplaceFlame",
        base_color=(1.0, 0.52, 0.14, 1.0),
        roughness=0.2,
        emission_color=(1.0, 0.48, 0.12),
        emission_strength=7.5,
    ),
    # 49寸带鱼屏桌面微光
    "monitor_screen": make_pbr_mat(
        "Mat_UltrawideScreenGlow",
        base_color=(0.14, 0.16, 0.20, 1.0),
        roughness=0.16,
        emission_color=(0.85, 0.72, 0.56),
        emission_strength=1.1,
    ),
    # 绿植枝干与橄榄树叶片双色层次
    "olive_trunk": make_pbr_mat(
        "Mat_OliveTreeTrunk",
        base_color=(0.27, 0.22, 0.18, 1.0),
        normal_tex="black_walnut_normal.png",
        normal_strength=0.9,
        roughness=0.82,
    ),
    "olive_leaf": make_pbr_mat(
        "Mat_OliveFoliage",
        base_color=(0.28, 0.36, 0.26, 1.0),
        roughness=0.62,
    ),
    "olive_leaf_light": make_pbr_mat(
        "Mat_OliveFoliageSilver",
        base_color=(0.38, 0.46, 0.35, 1.0),
        roughness=0.58,
    ),
}


# ==============================================================================
# 3. GEOMETRY & WORLD-METRIC UV HELPERS
# ==============================================================================
def apply_world_box_uv(obj, uv_scale=1.0):
    """Deterministic world-space triplanar box UV mapping: crisp, seamless, zero distortion."""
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


def assign_mat(obj, mat_key, uv_scale=1.5):
    mat = MATS[mat_key] if isinstance(mat_key, str) else mat_key
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)
    apply_world_box_uv(obj, uv_scale=uv_scale)
    return obj


def make_box(name, x0, x1, y0, y1, z0, z1, mat_key, col_key, uv_scale=1.5, bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = (x1 - x0), (y1 - y0), (z1 - z0)
    cx, cy, cz = (x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=min(bevel, min(abs(sx), abs(sy), abs(sz)) * 0.32),
            segments=3,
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


def make_extruded_poly(name, pts_2d, z0, z1, mat_key, col_key, uv_scale=2.4):
    """Creates a clean solid prism from an arbitrary 2D polygon [(x, y), ...]."""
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


def make_cylinder(name, center, radius, height, mat_key, col_key, segments=48, uv_scale=1.2, bevel=0.008, rot_euler=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius,
        radius2=radius,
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


def make_ring_annulus(name, cx, cy, z0, z1, r_outer, r_inner, mat_key, col_key, segments=8, rot_offset=0.0, uv_scale=1.6):
    """Builds a clean polygonal/circular flat hollow ring (e.g. octagonal crossroads inlay or ceiling cove)."""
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


def make_wall_with_openings(name, p1, p2, thickness, height, mat_key="milky_plaster", openings=None, cap_dark=True):
    """
    Builds a wall along centerline p1=(x1,y1) -> p2=(x2,y2) of total height,
    with optional rectangular openings: list of (s0, s1, z0, z1) in meters along p1->p2.
    """
    v1 = Vector((p1[0], p1[1]))
    v2 = Vector((p2[0], p2[1]))
    diff = v2 - v1
    L = diff.length
    if L < 1e-4:
        return []
    t_dir = diff / L
    n_dir = Vector((-t_dir.y, t_dir.x)) * (thickness * 0.5)

    def quad_pts(s_a, s_b):
        a = v1 + t_dir * s_a
        b = v1 + t_dir * s_b
        p_al = a + n_dir
        p_ar = a - n_dir
        p_br = b - n_dir
        p_bl = b + n_dir
        return [(p_al.x, p_al.y), (p_ar.x, p_ar.y), (p_br.x, p_br.y), (p_bl.x, p_bl.y)]

    objs = []
    if not openings:
        objs.append(make_extruded_poly(name, quad_pts(0.0, L), 0.0, height, mat_key, "02_Walls_Architecture", uv_scale=2.2))
    else:
        ops = sorted(openings, key=lambda o: o[0])
        cur = 0.0
        idx = 0
        for (s0, s1, oz0, oz1) in ops:
            s0 = max(cur, min(L, s0))
            s1 = max(s0, min(L, s1))
            if s0 - cur > 0.01:
                objs.append(make_extruded_poly(f"{name}_seg{idx}", quad_pts(cur, s0), 0.0, height, mat_key, "02_Walls_Architecture", uv_scale=2.2))
                idx += 1
            if s1 - s0 > 0.01:
                if oz0 > 0.01:
                    objs.append(make_extruded_poly(f"{name}_sill{idx}", quad_pts(s0, s1), 0.0, oz0, mat_key, "02_Walls_Architecture", uv_scale=2.2))
                if height - oz1 > 0.01:
                    objs.append(make_extruded_poly(f"{name}_hdr{idx}", quad_pts(s0, s1), oz1, height, mat_key, "02_Walls_Architecture", uv_scale=2.2))
                idx += 1
            cur = s1
        if L - cur > 0.01:
            objs.append(make_extruded_poly(f"{name}_end", quad_pts(cur, L), 0.0, height, mat_key, "02_Walls_Architecture", uv_scale=2.2))

    # Architectural dark section cap at z = height..height+0.012 so cutaway dollhouse top edges read razor-sharp!
    if cap_dark:
        make_extruded_poly(f"{name}_TopCap", quad_pts(0.0, L), height - 0.005, height + 0.008, "wall_cap", "02_Walls_Architecture", uv_scale=1.0)
    return objs


# ==============================================================================
# 4. BUILD ALL FLOORS (核心：无缝乳白色哑光柔光砖 + 卧室胡桃木地板 + 三卫微水泥)
# ==============================================================================
def build_floors():
    # Structural concrete architectural plinth slab underneath entire 232㎡ residence
    arc_pts = []
    cx_arc, cy_arc, r_arc = 15.25, 1.45, 1.45
    for i in range(25):
        ang = -0.5 * math.pi + (0.5 * math.pi * i) / 24.0
        # Sweep from (15.25, 0.00) -> (16.70, 1.45)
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
    make_extruded_poly("Base_Architectural_Plinth", slab_poly, -0.14, -0.004, "wall_cap", "01_Floors_Slabs", uv_scale=2.0)

    # 1) 核心重点：公区通铺乳白色无缝哑光柔光砖 (1.80m UV repeat = 900x1800mm 大板无缝同色微缝柔光砖!)
    # Covers 玄关 + 1.8m四斜角十字路口(含4角斜切贴合!) + 南北走廊 + 800库 + 新建储物间 + 江景大客厅(含东南大圆弧) + 圆桌餐厅 + 开放式厨房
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

    # 2) [Image #3] 1.80m × 1.80m 四斜切面十字路口地面造型拼花 (center = 7.10, 9.65)
    fx, fy = 7.10, 9.65
    # Outer antique-bronze octagon inlay border
    make_ring_annulus("FloorInlay_Crossroads_BronzeOuter", fx, fy, 0.002, 0.0045, 0.72, 0.695, "antique_bronze", "01_Floors_Slabs", segments=8, rot_offset=math.pi / 8)
    # Nero Marquina black-gold luxury marble octagonal band
    make_ring_annulus("FloorInlay_Crossroads_NeroBand", fx, fy, 0.002, 0.004, 0.695, 0.54, "nero_marquina", "01_Floors_Slabs", segments=8, rot_offset=math.pi / 8)
    # Inner bronze octagonal fillet
    make_ring_annulus("FloorInlay_Crossroads_BronzeMid", fx, fy, 0.002, 0.0045, 0.54, 0.52, "antique_bronze", "01_Floors_Slabs", segments=8, rot_offset=math.pi / 8)
    # Rotated diamond Calacatta Viola centerpiece + bronze star medallion
    make_ring_annulus("FloorInlay_Crossroads_ViolaDiamond", fx, fy, 0.002, 0.0042, 0.48, 0.14, "calacatta_viola", "01_Floors_Slabs", segments=4, rot_offset=0.0)
    make_ring_annulus("FloorInlay_Crossroads_BronzeDiamond", fx, fy, 0.002, 0.0048, 0.50, 0.48, "antique_bronze", "01_Floors_Slabs", segments=4, rot_offset=0.0)
    make_cylinder("FloorInlay_Crossroads_CenterStar", (fx, fy, 0.0035), 0.14, 0.003, "antique_bronze", "01_Floors_Slabs", segments=8, bevel=0.0)

    # 3) 四大卧室 + 全敞开衣帽间：通铺北美黑胡桃木宽板木地板（斜切角严丝合缝，绝不外露！）
    # 主卧 24.2㎡ + 全敞开衣帽间 L 型整体地板
    master_poly = [(2.00, 0.10), (6.20, 0.10), (6.20, 6.95), (0.00, 6.95), (0.00, 4.95), (2.00, 4.95)]
    make_extruded_poly("Floor_MasterSuite_Walnut", master_poly, -0.003, 0.002, "walnut_floor", "01_Floors_Slabs", uv_scale=1.85)
    # 卧室 A (14.4㎡, 含小门厅)
    make_box("Floor_BedroomA_Walnut", 6.20, 9.80, 0.10, 4.45, -0.003, 0.002, "walnut_floor", "01_Floors_Slabs", uv_scale=1.85)
    # 左上角电竞房+书房 (10.4㎡, SE角与十字路口45°斜切对齐)
    esports_poly = [(3.20, 10.55), (6.20 - C_BEV, 10.55), (6.20, 10.55 + C_BEV), (6.20, 14.75), (3.20, 14.75)]
    make_extruded_poly("Floor_EsportsStudy_Walnut", esports_poly, -0.003, 0.002, "walnut_floor", "01_Floors_Slabs", uv_scale=1.85)
    # 卧室 B (11.5㎡, SW角与十字路口45°斜切对齐)
    bedb_poly = [(8.00 + C_BEV, 10.55), (11.30, 10.55), (11.30, 14.75), (8.00, 14.75), (8.00, 10.55 + C_BEV)]
    make_extruded_poly("Floor_BedroomB_Walnut", bedb_poly, -0.003, 0.002, "walnut_floor", "01_Floors_Slabs", uv_scale=1.85)

    # 4) 三间卫生间：暖白微水泥防滑石材地面 (覆盖在卫生间 A 对应范围，高 1mm 无门槛齐平衔接)
    make_box("Floor_MasterBath_Stone", 0.00, 2.00, 0.10, 4.95, -0.003, 0.0025, "bath_microcement", "01_Floors_Slabs", uv_scale=1.6)
    make_box("Floor_BathA_Stone", 8.00, 9.80, 4.45, 7.35, -0.003, 0.0035, "bath_microcement", "01_Floors_Slabs", uv_scale=1.6)
    make_box("Floor_NorthBath_Stone", 6.20, 8.00, 12.45, 14.75, -0.003, 0.0025, "bath_microcement", "01_Floors_Slabs", uv_scale=1.6)


# ==============================================================================
# 5. BUILD ALL WALLS, WINDOWS, DOORS & [IMAGE #3] 1.8m FOUR-BEVEL CROSSROADS
# ==============================================================================
def build_window_assembly(name, p1, p2, z0, z1, mullions=2):
    """Builds slim dark-bronze architectural window frames, mullions, and river-view glass."""
    v1 = Vector((p1[0], p1[1]))
    v2 = Vector((p2[0], p2[1]))
    diff = v2 - v1
    L = diff.length
    ang = math.atan2(diff.y, diff.x)
    mid = (v1 + v2) * 0.5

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
        frame_part(f"Mullion{m}", sm - 0.018, sm + 0.018, z0 + t, z1 - t, depth=0.075)
    frame_part("Glass", t, L - t, z0 + t, z1 - t, depth=0.016, mat="river_glass")


def build_door_assembly(name, hinge_xy, width, dir_angle_deg, open_angle_deg=18.0, door_h=2.38, glass_panel=False):
    """Builds a minimal floor-to-2.38m dark American Black Walnut concealed-frame architectural door + bronze lever."""
    rad_dir = math.radians(dir_angle_deg)
    rad_open = math.radians(dir_angle_deg + open_angle_deg)
    hx, hy = hinge_xy

    # Slim walnut door casing jambs
    j_end = (hx + math.cos(rad_dir) * width, hy + math.sin(rad_dir) * width)
    make_cylinder(f"{name}_JambH", (hx, hy, door_h * 0.5), 0.032, door_h, "black_walnut", "03_Windows_Doors_Glass", segments=12)
    make_cylinder(f"{name}_JambL", (j_end[0], j_end[1], door_h * 0.5), 0.032, door_h, "black_walnut", "03_Windows_Doors_Glass", segments=12)

    # Door leaf rotated slightly ajar so空間动线一目了然
    cx = hx + math.cos(rad_open) * (width * 0.5)
    cy = hy + math.sin(rad_open) * (width * 0.5)

    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(width - 0.02, 0.046, door_h - 0.02), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.004, segments=2, affect='EDGES')
    mesh = bpy.data.meshes.new(f"{name}_Leaf")
    bm.to_mesh(mesh)
    bm.free()
    leaf = bpy.data.objects.new(f"{name}_Leaf", mesh)
    leaf.location = (cx, cy, door_h * 0.5)
    leaf.rotation_euler = (0.0, 0.0, rad_open)
    link_obj(leaf, "03_Windows_Doors_Glass")
    bpy.context.view_layer.update()
    assign_mat(leaf, "smoked_glass" if glass_panel else "black_walnut", uv_scale=1.2)

    # Brushed antique-bronze lever handle
    lx = hx + math.cos(rad_open) * (width - 0.11)
    ly = hy + math.sin(rad_open) * (width - 0.11)
    make_cylinder(f"{name}_Handle", (lx, ly, 1.02), 0.014, 0.13, "antique_bronze", "03_Windows_Doors_Glass", segments=16, rot_euler=(math.pi * 0.5, 0.0, rad_open))


def build_walls_and_windows():
    EXT_T = 0.22
    INT_T = 0.14
    C = 0.44  # 45° corner bevel leg on the 1.80m × 1.80m Entry Crossroads!

    # --- EXTERIOR PERIMETER WALLS & WINDOWS ---
    # West Master Bath + Walk-in Closet wall (x = 0.00, y = 0.10 .. 6.95)
    make_wall_with_openings("Wall_Ext_West_Master", (0.00, 0.10), (0.00, 6.95), EXT_T, WALL_H)
    # Step-in North of Walk-in Closet (y = 6.95, x = 0.00 .. 3.20)
    make_wall_with_openings("Wall_Ext_Step_ClosetNorth", (0.00, 6.95), (3.20, 6.95), EXT_T, WALL_H)
    # West Entry & 800库 & Esports Study wall (x = 3.20, y = 6.95 .. 14.75) with Grand Double Entry Door at y = 9.05..10.25 (s = 2.10..3.30)
    make_wall_with_openings("Wall_Ext_West_FoyerStudy", (3.20, 6.95), (3.20, 14.75), EXT_T, WALL_H, openings=[(2.10, 3.30, 0.0, 2.42)])
    # Grand Double Walnut & Bronze Armored Entry Door
    build_door_assembly("Door_MainEntry_L", (3.20, 9.08), 0.58, 90.0, open_angle_deg=12.0, door_h=2.40)
    build_door_assembly("Door_MainEntry_R", (3.20, 10.22), 0.58, -90.0, open_angle_deg=-15.0, door_h=2.40)

    # North Wall Segment 1: Esports Study + North Bath + Bedroom B (y = 14.75, x = 3.20 .. 11.30)
    make_wall_with_openings(
        "Wall_Ext_North_WestSpan",
        (3.20, 14.75),
        (11.30, 14.75),
        EXT_T,
        WALL_H,
        openings=[
            (0.45, 2.55, 0.72, 2.55),  # Esports Study North Window (x=3.65..5.75)
            (3.40, 4.40, 0.95, 2.55),  # Public Bath North Window (x=6.60..7.60)
            (5.30, 7.65, 0.65, 2.55),  # Bedroom B North Window (x=8.50..10.85)
        ],
    )
    build_window_assembly("Win_Esports_North", (3.65, 14.75), (5.75, 14.75), 0.72, 2.55, mullions=2)
    build_window_assembly("Win_PublicBath_North", (6.60, 14.75), (7.60, 14.75), 0.95, 2.55, mullions=1)
    build_window_assembly("Win_BedroomB_North", (8.50, 14.75), (10.85, 14.75), 0.65, 2.55, mullions=2)

    # North Kitchen Recess (x = 11.30, y = 14.75 -> 13.95; y = 13.95, x = 11.30 .. 14.30; x = 14.30, y = 13.95 -> 14.75)
    make_wall_with_openings("Wall_Ext_KitchenStepW", (11.30, 14.75), (11.30, 13.95), EXT_T, WALL_H)
    make_wall_with_openings("Wall_Ext_KitchenSinkN", (11.30, 13.95), (14.30, 13.95), EXT_T, WALL_H, openings=[(0.75, 2.55, 0.96, 2.48)])
    build_window_assembly("Win_KitchenSink_North", (12.05, 13.95), (13.85, 13.95), 0.96, 2.48, mullions=2)
    make_wall_with_openings("Wall_Ext_KitchenStepE", (14.30, 13.95), (14.30, 14.75), EXT_T, WALL_H)
    make_wall_with_openings("Wall_Ext_BalconyB_North", (14.30, 14.75), (16.70, 14.75), EXT_T, WALL_H)

    # East Kitchen / Balcony B Wall (x = 16.70, y = 14.75 -> 10.55) with large East window
    make_wall_with_openings("Wall_Ext_KitchenEast", (16.70, 14.75), (16.70, 10.55), EXT_T, WALL_H, openings=[(0.85, 3.35, 0.85, 2.55)])
    build_window_assembly("Win_Kitchen_East", (16.70, 13.90), (16.70, 11.40), 0.85, 2.55, mullions=2)

    # --- 江景客厅与餐厅 东立面 + 1.1m 全包边壁炉 + 东南 90° 大圆弧转角落地江景玻璃 + 南立面 ---
    # 1) East Panoramic Floor-to-Ceiling River Window (x = 16.70, y = 2.55 .. 10.55 -> 8.00m uninterrupted river glass!)
    build_window_assembly("Win_RiverEast_Panoramic", (16.70, 2.55), (16.70, 10.55), 0.04, 2.74, mullions=5)
    make_box("Wall_Header_RiverEast", 16.58, 16.76, 2.55, 10.55, 2.74, WALL_H, "milky_plaster", "02_Walls_Architecture")

    # 2) 东墙全包边无镂空壁炉柱体 (x = 16.18 .. 16.75, y = 1.45 .. 2.55, width = 1.10m, SOLID floor-to-ceiling!)
    # Encloses the immovable structural column, milky-white plaster front + American Black Walnut side cheeks + Nero Marquina firebox
    make_box("Fireplace_WalnutCheek_N", 16.20, 16.75, 2.47, 2.56, 0.0, WALL_H, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.2, bevel=0.004)
    make_box("Fireplace_WalnutCheek_S", 16.20, 16.75, 1.44, 1.53, 0.0, WALL_H, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.2, bevel=0.004)
    # Upper solid milky-white artistic plaster monolith (NO cutout hole!)
    make_box("Fireplace_SolidPlasterUpper", 16.18, 16.74, 1.53, 2.47, 0.72, WALL_H, "milky_plaster", "04_Millwork_Walnut_Stone", uv_scale=1.8, bevel=0.006)
    # Bronze horizontal shadow reveal above firebox
    make_box("Fireplace_BronzeReveal", 16.17, 16.22, 1.53, 2.47, 0.70, 0.72, "antique_bronze", "04_Millwork_Walnut_Stone")
    # Lower Nero Marquina black-gold marble hearth plinth & side piers + recessed 3D flame chamber
    make_box("Fireplace_NeroPlinth", 16.10, 16.74, 1.44, 2.56, 0.0, 0.24, "nero_marquina", "04_Millwork_Walnut_Stone", uv_scale=1.4, bevel=0.005)
    make_box("Fireplace_NeroBack", 16.44, 16.74, 1.53, 2.47, 0.24, 0.70, "nero_marquina", "04_Millwork_Walnut_Stone", uv_scale=1.4)
    make_box("Fireplace_NeroSideN", 16.18, 16.44, 2.34, 2.47, 0.24, 0.70, "nero_marquina", "04_Millwork_Walnut_Stone", uv_scale=1.4)
    make_box("Fireplace_NeroSideS", 16.18, 16.44, 1.53, 1.66, 0.24, 0.70, "nero_marquina", "04_Millwork_Walnut_Stone", uv_scale=1.4)
    # Glowing 3D water-vapor linear amber flame ribbons
    make_box("Fireplace_FlameBurner", 16.26, 16.38, 1.68, 2.32, 0.24, 0.27, "dark_bronze_frame", "04_Millwork_Walnut_Stone")
    for fi in range(7):
        fy0 = 1.71 + fi * 0.085
        fh = 0.11 + 0.045 * math.sin(fi * 1.7 + 0.6)
        make_box(f"Fireplace_3DFlame_{fi}", 16.30, 16.33, fy0, fy0 + 0.065, 0.27, 0.27 + fh, "fireplace_flame", "04_Millwork_Walnut_Stone", bevel=0.01)

    # 3) 过了壁炉包边后：东南角 90° 连续大圆弧转角落地江景玻璃幕墙!
    # Center = (15.25, 1.45), R = 1.45m, sweeping smoothly from (16.70, 1.45) to (15.25, 0.00)
    cx_a, cy_a, r_a = 15.25, 1.45, 1.45
    n_arc = 24
    for i in range(n_arc):
        a0 = 0.0 - (0.5 * math.pi * i) / n_arc
        a1 = 0.0 - (0.5 * math.pi * (i + 1)) / n_arc
        p0 = (cx_a + r_a * math.cos(a0), cy_a + r_a * math.sin(a0))
        p1 = (cx_a + r_a * math.cos(a1), cy_a + r_a * math.sin(a1))
        seg_len = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        seg_ang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
        mx, my = (p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5

        for (sub, za, zb, depth, mat_k) in [
            ("Bot", 0.00, 0.045, 0.085, "dark_bronze_frame"),
            ("Glass", 0.045, 2.74, 0.018, "river_glass"),
            ("Top", 2.74, 2.785, 0.085, "dark_bronze_frame"),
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

        # Ultra-slim curved seam vertical bronze mullion every 8 segments
        if i in (0, 8, 16, 23):
            ux = p0[0] if i < 23 else p1[0]
            uy = p0[1] if i < 23 else p1[1]
            make_cylinder(f"CurvedSE_Mullion_{i}", (ux, uy, 1.39), 0.018, 2.70, "dark_bronze_frame", "03_Windows_Doors_Glass", segments=14)

    # 4) South Panoramic Floor-to-Ceiling River Window (y = 0.00, x = 9.80 .. 15.25)
    build_window_assembly("Win_RiverSouth_Panoramic", (9.80, 0.00), (15.25, 0.00), 0.04, 2.74, mullions=3)
    make_box("Wall_Header_RiverSouth", 9.80, 15.25, -0.07, 0.07, 2.74, WALL_H, "milky_plaster", "02_Walls_Architecture")

    # 5) South Bedroom & Master Bath Exterior Wall (y = 0.10, x = 0.00 .. 9.80)
    make_wall_with_openings(
        "Wall_Ext_South_Bedrooms",
        (0.00, 0.10),
        (9.80, 0.10),
        EXT_T,
        WALL_H,
        openings=[
            (0.35, 1.65, 0.55, 2.55),  # Master Bath South Window (x=0.35..1.65)
            (2.45, 5.75, 0.35, 2.60),  # Master Bedroom Wide South Window (x=2.45..5.75)
            (6.60, 9.40, 0.45, 2.58),  # Bedroom A South Window (x=6.60..9.40)
        ],
    )
    build_window_assembly("Win_MasterBath_South", (0.35, 0.10), (1.65, 0.10), 0.55, 2.55, mullions=1)
    build_window_assembly("Win_MasterBed_South", (2.45, 0.10), (5.75, 0.10), 0.35, 2.60, mullions=2)
    build_window_assembly("Win_BedroomA_South", (6.60, 0.10), (9.40, 0.10), 0.45, 2.58, mullions=2)

    # --- INTERIOR PARTITION WALLS + [IMAGE #3] 1.8m FOUR-BEVEL CROSSROADS & NEW STORAGE ROOM ---
    # A) Master Bath / Master Bedroom partition (x = 2.00, y = 0.10 .. 4.95; fluted smoked-glass door at y = 3.92..4.76)
    make_wall_with_openings("Wall_MasterBath_East", (2.00, 0.10), (2.00, 4.95), INT_T, WALL_H, openings=[(3.82, 4.66, 0.0, 2.38)])
    build_door_assembly("Door_MasterBath", (2.00, 3.92), 0.84, 90.0, open_angle_deg=-18.0, glass_panel=True)
    # Note: NO wall between Master Bedroom and Walk-in Closet at y=4.95 (与主卧全敞开!)

    # B) Master Suite / Corridor & Bedroom A dividing wall (x = 6.20, y = 0.10 .. 6.95; Master Suite Entry Door at y = 5.65..6.60)
    make_wall_with_openings("Wall_MasterSuite_East", (6.20, 0.10), (6.20, 6.95), INT_T, WALL_H, openings=[(5.55, 6.50, 0.0, 2.40)])
    build_door_assembly("Door_MasterSuite", (6.20, 6.60), 0.95, -90.0, open_angle_deg=-24.0)

    # C) 800 库 walls (x = 3.20 .. 6.20, y = 6.95 .. 8.75) with SW bevel at (6.20, 8.75)!
    make_wall_with_openings("Wall_800Ku_South", (3.20, 6.95), (6.20, 6.95), INT_T, WALL_H)
    # North green wall of 800 库 stops at x = 6.20 - C (5.76) so the SW corner of the 1.8m crossroads bevels at 45°!
    make_wall_with_openings("Wall_800Ku_North", (3.20, 8.75), (6.20 - C, 8.75), INT_T, WALL_H)
    # East wall of 800 库 from y = 6.95 to 8.75 - C (8.31) with 800 库 door at y = 7.20..8.05
    make_wall_with_openings("Wall_800Ku_East", (6.20, 6.95), (6.20, 8.75 - C), INT_T, WALL_H, openings=[(0.25, 1.10, 0.0, 2.38)])
    build_door_assembly("Door_800Ku", (6.20, 8.05), 0.85, -90.0, open_angle_deg=-22.0)

    # D) 电竞房+书房 walls (x = 3.20 .. 6.20, y = 10.55 .. 14.75) with NW bevel at (6.20, 10.55)!
    make_wall_with_openings("Wall_Esports_South", (3.20, 10.55), (6.20 - C, 10.55), INT_T, WALL_H)
    make_wall_with_openings("Wall_Esports_East", (6.20, 10.55 + C), (6.20, 14.75), INT_T, WALL_H, openings=[(0.25, 1.15, 0.0, 2.38)])
    build_door_assembly("Door_Esports", (6.20, 10.55 + C + 0.25), 0.90, 90.0, open_angle_deg=22.0)

    # E) 北侧公卫 3.4㎡ South wall (y = 12.45, x = 6.20 .. 8.00)
    make_wall_with_openings("Wall_PublicBath_South", (6.20, 12.45), (8.00, 12.45), INT_T, WALL_H, openings=[(0.50, 1.30, 0.0, 2.38)])
    build_door_assembly("Door_PublicBath", (7.50, 12.45), 0.80, 180.0, open_angle_deg=-18.0, glass_panel=True)

    # F) 卧室 B walls (x = 8.00 .. 11.30, y = 10.55 .. 14.75) with NE bevel at (8.00, 10.55)!
    make_wall_with_openings("Wall_BedroomB_West", (8.00, 10.55 + C), (8.00, 14.75), INT_T, WALL_H, openings=[(0.25, 1.15, 0.0, 2.38)])
    build_door_assembly("Door_BedroomB", (8.00, 10.55 + C + 0.25), 0.90, 90.0, open_angle_deg=-22.0)
    make_wall_with_openings("Wall_BedroomB_South", (8.00 + C, 10.55), (11.30, 10.55), INT_T, WALL_H)
    make_wall_with_openings("Wall_BedroomB_East", (11.30, 10.55), (11.30, 14.75), INT_T, WALL_H)

    # G) 卧室 A + 卫生间 A + [IMAGE #3] 卫生间 A 正北方新建封闭储物间!
    # Bedroom A North vestibule wall (y = 4.45, x = 6.20 .. 8.00) with Bedroom A door
    make_wall_with_openings("Wall_BedroomA_EntryN", (6.20, 4.45), (8.00, 4.45), INT_T, WALL_H, openings=[(0.40, 1.30, 0.0, 2.38)])
    build_door_assembly("Door_BedroomA", (6.60, 4.45), 0.90, 0.0, open_angle_deg=-22.0)
    # Bathroom A South wall (y = 4.45, x = 8.00 .. 9.80)
    make_wall_with_openings("Wall_BathA_South", (8.00, 4.45), (9.80, 4.45), INT_T, WALL_H)
    # Bathroom A West wall (x = 8.00, y = 4.45 .. 7.35) with door at y = 4.65..5.45
    make_wall_with_openings("Wall_BathA_West", (8.00, 4.45), (8.00, 7.35), INT_T, WALL_H, openings=[(0.20, 1.00, 0.0, 2.38)])
    build_door_assembly("Door_BathA", (8.00, 4.65), 0.80, 90.0, open_angle_deg=-18.0, glass_panel=True)
    # Partition wall between Bathroom A and New Storage Room (y = 7.35, x = 8.00 .. 9.80)
    make_wall_with_openings("Wall_BathA_StorageDiv", (8.00, 7.35), (9.80, 7.35), INT_T, WALL_H)

    # 新建储物间 West wall (x = 8.00, y = 7.35 .. 8.75 - C) with concealed walnut door facing 800 库!
    make_wall_with_openings("Wall_NewStorage_West", (8.00, 7.35), (8.00, 8.75 - C), INT_T, WALL_H, openings=[(0.12, 0.88, 0.0, 2.38)])
    build_door_assembly("Door_NewStorage", (8.00, 7.47), 0.76, 90.0, open_angle_deg=-20.0)
    # 新建储物间 North wall (y = 8.75, x = 8.00 + C .. 9.80 — 100% FLUSH with 800 库 North wall at y = 8.75!)
    make_wall_with_openings("Wall_NewStorage_North", (8.00 + C, 8.75), (9.80, 8.75), INT_T, WALL_H)
    # Extended continuous Living / Dining / Bedroom A West Wall (x = 9.80, y = 0.00 .. 8.75 — zero extra protrusion, flush all the way!)
    make_wall_with_openings("Wall_LivingWest_Extended", (9.80, 0.00), (9.80, 8.75), EXT_T, WALL_H)

    # H) [IMAGE #3] 1.80m × 1.80m 十字路口 四面 45° 斜切墙面 + 胡桃木暗缝收口 + 4盏雪花石膏古铜壁灯!
    bevels = [
        # (name, p_start, p_end, inward_normal_angle_deg)
        ("NW", (6.20 - C, 10.55), (6.20, 10.55 + C), -45.0),
        ("NE", (8.00, 10.55 + C), (8.00 + C, 10.55), -135.0),
        ("SW", (6.20, 8.75 - C), (6.20 - C, 8.75), 45.0),
        ("SE", (8.00 + C, 8.75), (8.00, 8.75 - C), 135.0),
    ]
    for (btag, bp1, bp2, nang_deg) in bevels:
        make_wall_with_openings(f"Wall_Crossroads_Bevel_{btag}", bp1, bp2, INT_T, WALL_H, mat_key="milky_plaster")
        # Vertical dark walnut trim strips framing each 45° chamfered bevel face
        make_cylinder(f"Trim_Bevel_{btag}_A", (bp1[0], bp1[1], WALL_H * 0.5), 0.024, WALL_H, "black_walnut", "04_Millwork_Walnut_Stone", segments=8)
        make_cylinder(f"Trim_Bevel_{btag}_B", (bp2[0], bp2[1], WALL_H * 0.5), 0.024, WALL_H, "black_walnut", "04_Millwork_Walnut_Stone", segments=8)

        # Wall sconce mounted at z = 1.68m on the center of each beveled 45° face, facing the crossroads center (7.10, 9.65)!
        n_rad = math.radians(nang_deg)
        mx = (bp1[0] + bp2[0]) * 0.5 + math.cos(n_rad) * (INT_T * 0.5 + 0.025)
        my = (bp1[1] + bp2[1]) * 0.5 + math.sin(n_rad) * (INT_T * 0.5 + 0.025)
        # Antique-bronze vertical backplate + glowing alabaster fluted column sconce
        make_cylinder(f"Sconce_Crossroads_{btag}_Bronze", (mx, my, 1.68), 0.022, 0.48, "antique_bronze", "04_Millwork_Walnut_Stone", segments=16)
        gx = mx + math.cos(n_rad) * 0.024
        gy = my + math.sin(n_rad) * 0.024
        make_cylinder(f"Sconce_Crossroads_{btag}_Glow", (gx, gy, 1.68), 0.036, 0.36, "alabaster_glow", "04_Millwork_Walnut_Stone", segments=20)


# ==============================================================================
# 6. CUSTOM FURNITURE, MILLWORK & GREENERY BUILDERS
# ==============================================================================
def build_olive_tree(name, cx, cy, scale=1.0):
    """Builds an organic multi-branch indoor Black Olive Tree in a fluted Roman Travertine planter."""
    # Fluted travertine cylindrical planter + soil
    ph = 0.46 * scale
    pr = 0.24 * scale
    make_cylinder(f"{name}_Planter", (cx, cy, ph * 0.5), pr, ph, "travertine", "06_Greenery_Plants", segments=28, bevel=0.015)
    make_cylinder(f"{name}_Soil", (cx, cy, ph - 0.02), pr * 0.86, 0.03, "black_walnut", "06_Greenery_Plants", segments=20, bevel=0.0)

    # Organic branching trunks
    branches = [
        ((0.0, 0.0, ph), (0.04, 0.02, ph + 0.95 * scale), 0.038 * scale),
        ((0.04, 0.02, ph + 0.85 * scale), (-0.16 * scale, 0.14 * scale, ph + 1.55 * scale), 0.024 * scale),
        ((0.04, 0.02, ph + 0.90 * scale), (0.20 * scale, -0.12 * scale, ph + 1.68 * scale), 0.025 * scale),
        ((0.02, 0.01, ph + 0.65 * scale), (0.14 * scale, 0.18 * scale, ph + 1.32 * scale), 0.020 * scale),
        ((-0.08 * scale, 0.08 * scale, ph + 1.25 * scale), (-0.22 * scale, -0.14 * scale, ph + 1.78 * scale), 0.018 * scale),
    ]
    for bi, (p0, p1, br) in enumerate(branches):
        v0 = Vector((cx + p0[0], cy + p0[1], p0[2]))
        v1 = Vector((cx + p1[0], cy + p1[1], p1[2]))
        dv = v1 - v0
        blen = dv.length
        mid = (v0 + v1) * 0.5
        rot = dv.normalized().to_track_quat('Z', 'Y').to_euler()
        make_cylinder(f"{name}_Branch_{bi}", (mid.x, mid.y, mid.z), br, blen, "olive_trunk", "06_Greenery_Plants", segments=10, bevel=0.0, rot_euler=rot)

    # Layered airy olive foliage clusters (icosphere clouds flattened slightly for natural Mediterranean canopy)
    canopy = [
        (-0.18, 0.15, ph + 1.60 * scale, 0.30 * scale, "olive_leaf"),
        (0.22, -0.13, ph + 1.74 * scale, 0.32 * scale, "olive_leaf_light"),
        (0.15, 0.20, ph + 1.38 * scale, 0.26 * scale, "olive_leaf"),
        (-0.22, -0.15, ph + 1.84 * scale, 0.28 * scale, "olive_leaf_light"),
        (0.02, 0.02, ph + 1.96 * scale, 0.31 * scale, "olive_leaf"),
        (-0.04, -0.20, ph + 1.45 * scale, 0.24 * scale, "olive_leaf"),
    ]
    for ci, (dx, dy, cz, cr, lmat) in enumerate(canopy):
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=cr)
        bmesh.ops.scale(bm, vec=(1.08, 1.08, 0.72), verts=bm.verts)
        mesh = bpy.data.meshes.new(f"{name}_Canopy_{ci}")
        bm.to_mesh(mesh)
        bm.free()
        for p in mesh.polygons:
            p.use_smooth = True
        obj = bpy.data.objects.new(f"{name}_Canopy_{ci}", mesh)
        obj.location = (cx + dx * scale, cy + dy * scale, cz)
        link_obj(obj, "06_Greenery_Plants")
        bpy.context.view_layer.update()
        assign_mat(obj, lmat, uv_scale=0.6)


def build_camaleonda_sofa():
    """
    Iconic B&B Italia Camaleonda modular tufted creamy-ivory bouclé sofa:
    Positioned near the East window (x = 14.35 .. 15.45, y = 2.45 .. 5.35) facing West toward the 110" screen!
    Leaves ~1.15m behind to the East glass & ~4.55m grand open cinema lounge in front (STRICTLY ZERO COFFEE TABLE!).
    """
    # Plush handwoven wool area rug anchoring the cinema zone (still exposing wide margins of soft-matte porcelain floor!)
    make_box("Living_WoolAreaRug", 11.35, 15.60, 1.95, 5.75, 0.002, 0.016, "wool_rug", "05_Furniture_Soft_Decor", uv_scale=0.95, bevel=0.006)

    # 3 Modular Camaleonda Seat Units along Y (each 0.94m wide x 0.98m deep), each topped with a 3x3 grid of pillowed tuft cushions!
    seat_x0, seat_x1 = 14.38, 15.38
    module_ys = [(2.48, 3.42), (3.44, 4.38), (4.40, 5.34)]

    for mi, (my0, my1) in enumerate(module_ys):
        # Recessed dark plinth base
        make_box(f"Camaleonda_Plinth_{mi}", seat_x0 + 0.05, seat_x1 - 0.05, my0 + 0.05, my1 - 0.05, 0.016, 0.07, "dark_bronze_frame", "05_Furniture_Soft_Decor")
        # Core cushion block
        make_box(f"Camaleonda_SeatCore_{mi}", seat_x0, seat_x1, my0, my1, 0.07, 0.34, "cream_boucle", "05_Furniture_Soft_Decor", uv_scale=0.55, bevel=0.055)
        # 3x3 Pillowed tufted top domes (signature Camaleonda capitonné grid!)
        gx = (seat_x1 - seat_x0) / 3.0
        gy = (my1 - my0) / 3.0
        for ix in range(3):
            for iy in range(3):
                px0 = seat_x0 + ix * gx + 0.012
                px1 = seat_x0 + (ix + 1) * gx - 0.012
                py0 = my0 + iy * gy + 0.012
                py1 = my0 + (iy + 1) * gy - 0.012
                make_box(f"Camaleonda_Tuft_{mi}_{ix}_{iy}", px0, px1, py0, py1, 0.31, 0.42, "cream_boucle", "05_Furniture_Soft_Decor", uv_scale=0.50, bevel=0.045)

        # Rounded tufted backrest bolstering the East side (x = 15.08 .. 15.44)
        make_box(f"Camaleonda_Back_{mi}", 15.08, 15.44, my0 + 0.02, my1 - 0.02, 0.38, 0.75, "cream_boucle", "05_Furniture_Soft_Decor", uv_scale=0.55, bevel=0.075)
        for ib in range(2):
            by0 = my0 + 0.03 + ib * ((my1 - my0 - 0.06) * 0.5)
            by1 = by0 + (my1 - my0 - 0.08) * 0.5
            make_box(f"Camaleonda_BackTuft_{mi}_{ib}", 15.03, 15.20, by0, by1, 0.42, 0.72, "cream_boucle", "05_Furniture_Soft_Decor", uv_scale=0.50, bevel=0.05)

    # South wide tufted armrest + Cognac throw pillow
    make_box("Camaleonda_Arm_South", seat_x0 + 0.02, 15.42, 2.20, 2.48, 0.07, 0.62, "cream_boucle", "05_Furniture_Soft_Decor", uv_scale=0.55, bevel=0.07)
    make_box("Camaleonda_CognacPillow_S", 14.78, 15.05, 2.52, 2.94, 0.41, 0.68, "cognac_leather", "05_Furniture_Soft_Decor", uv_scale=0.5, bevel=0.06)
    make_box("Camaleonda_TaupePillow_N", 14.80, 15.06, 4.82, 5.24, 0.41, 0.67, "taupe_fabric", "05_Furniture_Soft_Decor", uv_scale=0.5, bevel=0.06)

    # North cantilevered American Black Walnut architectural side tray platform (replaces traditional arm!)
    make_box("Camaleonda_WalnutSideTray", seat_x0 + 0.04, 15.38, 5.34, 5.76, 0.22, 0.28, "black_walnut", "05_Furniture_Soft_Decor", uv_scale=1.0, bevel=0.01)
    make_box("Camaleonda_WalnutSideBase", 14.55, 15.20, 5.36, 5.66, 0.016, 0.22, "black_walnut", "05_Furniture_Soft_Decor", uv_scale=1.0)
    make_cylinder("Camaleonda_TrayVessel", (14.85, 5.55, 0.36), 0.08, 0.16, "travertine", "05_Furniture_Soft_Decor", segments=24)

    # Matching Camaleonda detached square tufted ottoman on North-West side (x = 13.38 .. 14.22, y = 4.52 .. 5.34)
    ox0, ox1, oy0, oy1 = 13.38, 14.22, 4.52, 5.34
    make_box("Camaleonda_OttomanCore", ox0, ox1, oy0, oy1, 0.06, 0.33, "cream_boucle", "05_Furniture_Soft_Decor", uv_scale=0.55, bevel=0.055)
    for ix in range(3):
        for iy in range(3):
            make_box(
                f"Camaleonda_OttoTuft_{ix}_{iy}",
                ox0 + ix * 0.28 + 0.01,
                ox0 + (ix + 1) * 0.28 - 0.01,
                oy0 + iy * 0.273 + 0.01,
                oy0 + (iy + 1) * 0.273 - 0.01,
                0.30,
                0.40,
                "cream_boucle",
                "05_Furniture_Soft_Decor",
                uv_scale=0.50,
                bevel=0.04,
            )

    # SE Curved Glass Corner Lounge: Sculptural Cognac Saddle-Leather & Curved Walnut Armchair + Tall Black Olive Tree
    cx_chair, cy_chair = 14.35, 1.18
    ang_chair = math.radians(135.0)  # Angled gracefully toward the living cinema center
    for (part, lx, ly, lz, sx, sy, sz, mat_k, bev) in [
        ("WalnutShell", -0.10, 0.0, 0.44, 0.68, 0.76, 0.48, "black_walnut", 0.06),
        ("LeatherSeat", 0.04, 0.0, 0.34, 0.66, 0.68, 0.14, "cognac_leather", 0.045),
        ("LeatherBack", -0.18, 0.0, 0.58, 0.18, 0.64, 0.38, "cognac_leather", 0.05),
        ("BaseSwivel", 0.0, 0.0, 0.14, 0.42, 0.42, 0.24, "antique_bronze", 0.02),
    ]:
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bev, segments=3, affect='EDGES')
        mesh = bpy.data.meshes.new(f"LoungeChair_{part}")
        bm.to_mesh(mesh)
        bm.free()
        for p in mesh.polygons:
            p.use_smooth = True
        obj = bpy.data.objects.new(f"LoungeChair_{part}", mesh)
        rx = cx_chair + lx * math.cos(ang_chair) - ly * math.sin(ang_chair)
        ry = cy_chair + lx * math.sin(ang_chair) + ly * math.cos(ang_chair)
        obj.location = (rx, ry, lz)
        obj.rotation_euler = (0.0, 0.0, ang_chair)
        link_obj(obj, "05_Furniture_Soft_Decor")
        bpy.context.view_layer.update()
        assign_mat(obj, mat_k, uv_scale=0.7)

    # Tall sculptural Black Olive tree right inside the curved SE glass bay!
    build_olive_tree("Tree_Living_CurvedSE", 15.48, 1.02, scale=1.08)


def build_living_110_projection_wall():
    """
    West Wall Sculptural 110-Inch Cinema Feature Wall (x = 9.91 .. 10.42, y = 1.15 .. 6.55):
    - 360° 2700K halo-backlit beveled milky-white plaster floating monolith
    - True-scale 110-inch black-bezel ALR projection screen (2.44m wide × 1.37m tall)
    - Flanking 3D curved-fluted American Black Walnut vertical towers + backlit Calacatta Viola niches
    - Asymmetric two-tier cantilevered Nero Marquina marble & Black Walnut AV console
    """
    # 1) Recessed 360° 2700K LED halo strip behind floating plaster monolith
    make_box("TVWall_HaloLED_Back", 9.91, 9.96, 2.12, 5.58, 0.68, 2.48, "led_2700k", "04_Millwork_Walnut_Stone")
    # Floating beveled milky-white artistic plaster monolith
    make_box("TVWall_FloatingPlasterMonolith", 9.96, 10.07, 2.04, 5.66, 0.62, 2.54, "milky_plaster", "04_Millwork_Walnut_Stone", uv_scale=1.8, bevel=0.025)

    # 2) True-Scale 110-Inch ALR Projection Screen (diagonal 2.79m -> 2.44m × 1.37m)
    sy0, sy1 = 2.63, 5.07
    sz0, sz1 = 0.89, 2.26
    make_box("TVWall_110Screen_Bezel", 10.07, 10.105, sy0 - 0.025, sy1 + 0.025, sz0 - 0.025, sz1 + 0.025, "dark_bronze_frame", "04_Millwork_Walnut_Stone", bevel=0.004)
    make_box("TVWall_110Screen_ALR", 10.102, 10.114, sy0, sy1, sz0, sz1, "alr_screen", "04_Millwork_Walnut_Stone")

    # 3) Flanking 3D Curved-Fluted American Black Walnut Towers (South y=1.18..2.02 & North y=5.68..6.52)
    for (side, ty0, ty1) in [("South", 1.18, 2.02), ("North", 5.68, 6.52)]:
        # Solid walnut backing box
        make_box(f"TVWall_WalnutTowerBack_{side}", 9.91, 10.10, ty0, ty1, 0.0, 2.74, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.2)
        # 14 genuine 3D half-round vertical walnut flutes across each tower!
        n_flutes = 14
        step = (ty1 - ty0) / n_flutes
        for fi in range(n_flutes):
            fy = ty0 + (fi + 0.5) * step
            # Split around central illuminated sculpture niche (z = 1.05 .. 1.78)
            if 0.18 * (ty1 - ty0) < (fy - ty0) < 0.82 * (ty1 - ty0):
                make_cylinder(f"TVWall_FluteBot_{side}_{fi}", (10.10, fy, 0.52), step * 0.44, 1.04, "black_walnut", "04_Millwork_Walnut_Stone", segments=12, bevel=0.0)
                make_cylinder(f"TVWall_FluteTop_{side}_{fi}", (10.10, fy, 2.26), step * 0.44, 0.96, "black_walnut", "04_Millwork_Walnut_Stone", segments=12, bevel=0.0)
            else:
                make_cylinder(f"TVWall_FluteFull_{side}_{fi}", (10.10, fy, 1.37), step * 0.44, 2.74, "black_walnut", "04_Millwork_Walnut_Stone", segments=12, bevel=0.0)

        # Illuminated Calacatta Viola marble display niche inset into each walnut tower!
        ny0, ny1 = ty0 + 0.14, ty1 - 0.14
        make_box(f"TVWall_NicheViola_{side}", 9.95, 10.02, ny0, ny1, 1.04, 1.78, "calacatta_viola", "04_Millwork_Walnut_Stone", uv_scale=1.2)
        make_box(f"TVWall_NicheShelf_{side}", 9.95, 10.14, ny0, ny1, 1.02, 1.05, "antique_bronze", "04_Millwork_Walnut_Stone")
        make_box(f"TVWall_NicheLED_{side}", 10.02, 10.10, ny0 + 0.04, ny1 - 0.04, 1.75, 1.78, "led_2700k", "04_Millwork_Walnut_Stone")
        make_cylinder(f"TVWall_NicheArt_{side}", (10.06, (ny0 + ny1) * 0.5, 1.19), 0.075, 0.28, "travertine", "05_Furniture_Soft_Decor", segments=20)

    # 4) Asymmetric Two-Tier Cantilevered Nero Marquina Marble & Dark Walnut AV Console
    # Lower Nero Marquina marble floating hearth slab
    make_box("TVWall_Console_NeroSlab", 9.92, 10.48, 1.35, 5.15, 0.14, 0.24, "nero_marquina", "04_Millwork_Walnut_Stone", uv_scale=1.6, bevel=0.008)
    make_box("TVWall_Console_LED", 9.94, 10.32, 1.45, 6.20, 0.12, 0.14, "led_2700k", "04_Millwork_Walnut_Stone")
    # Upper overlapping cantilevered American Black Walnut media cabinet
    make_box("TVWall_Console_WalnutCabinet", 9.92, 10.44, 2.45, 6.32, 0.24, 0.46, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.2, bevel=0.008)
    make_box("TVWall_Console_BronzeTrim", 10.44, 10.45, 2.46, 6.31, 0.345, 0.355, "antique_bronze", "04_Millwork_Walnut_Stone")


def build_dining_and_open_kitchen():
    """
    - 1.80m Round Calacatta Viola Luxury Marble Dining Table + Sculptural Interlocking Walnut/Bronze Pedestal + 6 Sculpted Chairs
    - West Sideboard Credenza along the New Storage Room East Wall (x = 9.91 .. 10.32, y = 7.20 .. 8.70)
    - 5.40m × 4.20m Open Kitchen + Merged Balcony B Tall Walnut Appliance & Smoked-Glass Wine Wall
    """
    tx, ty = 13.15, 8.55
    # 1) 1.80m Diameter Round Calacatta Viola Dining Table (z = 0.75m, NO chandelier overhead!)
    make_cylinder("Dining_RoundTable_ViolaTop", (tx, ty, 0.745), 0.90, 0.045, "calacatta_viola", "04_Millwork_Walnut_Stone", segments=64, uv_scale=1.85, bevel=0.016)
    make_cylinder("Dining_RoundTable_WalnutUnder", (tx, ty, 0.71), 0.82, 0.025, "black_walnut", "04_Millwork_Walnut_Stone", segments=48)
    make_cylinder("Dining_LazySusan_Viola", (tx, ty, 0.78), 0.42, 0.022, "calacatta_viola", "04_Millwork_Walnut_Stone", segments=48, uv_scale=1.5, bevel=0.008)
    make_cylinder("Dining_Centerpiece_Bowl", (tx, ty, 0.83), 0.14, 0.08, "antique_bronze", "05_Furniture_Soft_Decor", segments=32)

    # Sculptural interlocking triple curved walnut fin & antique-bronze ring pedestal base
    make_cylinder("Dining_Pedestal_BronzeFoot", (tx, ty, 0.02), 0.44, 0.035, "antique_bronze", "04_Millwork_Walnut_Stone", segments=48)
    for fi in range(3):
        fang = fi * (2.0 * math.pi / 3.0) + 0.3
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(0.70, 0.09, 0.68), verts=bm.verts)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.03, segments=3, affect='EDGES')
        mesh = bpy.data.meshes.new(f"Dining_PedestalFin_{fi}")
        bm.to_mesh(mesh)
        bm.free()
        fin = bpy.data.objects.new(f"Dining_PedestalFin_{fi}", mesh)
        fin.location = (tx + math.cos(fang) * 0.08, ty + math.sin(fang) * 0.08, 0.36)
        fin.rotation_euler = (0.0, 0.0, fang)
        link_obj(fin, "04_Millwork_Walnut_Stone")
        bpy.context.view_layer.update()
        assign_mat(fin, "black_walnut", uv_scale=1.0)

    # 6 Designer Sculpted Walnut, Cognac Saddle-Leather & Bouclé Dining Chairs
    for ci in range(6):
        cang = ci * (math.pi / 3.0) + math.pi / 6.0
        cr = 1.18
        cx = tx + math.cos(cang) * cr
        cy = ty + math.sin(cang) * cr
        face_ang = cang + math.pi  # Facing table center

        def chair_box(sub, lx, ly, lz, sx, sy, sz, mat_k, bev=0.02):
            bm = bmesh.new()
            bmesh.ops.create_cube(bm, size=1.0)
            bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
            if bev > 0:
                bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bev, segments=2, affect='EDGES')
            mesh = bpy.data.meshes.new(f"DiningChair_{ci}_{sub}")
            bm.to_mesh(mesh)
            bm.free()
            for p in mesh.polygons:
                p.use_smooth = True
            obj = bpy.data.objects.new(f"DiningChair_{ci}_{sub}", mesh)
            obj.location = (
                cx + lx * math.cos(face_ang) - ly * math.sin(face_ang),
                cy + lx * math.sin(face_ang) + ly * math.cos(face_ang),
                lz,
            )
            obj.rotation_euler = (0.0, 0.0, face_ang)
            link_obj(obj, "05_Furniture_Soft_Decor")
            bpy.context.view_layer.update()
            assign_mat(obj, mat_k, uv_scale=0.6)

        chair_box("BoucleSeat", 0.02, 0.0, 0.45, 0.48, 0.50, 0.08, "cream_boucle", 0.03)
        chair_box("WalnutBack", -0.21, 0.0, 0.67, 0.08, 0.54, 0.26, "black_walnut", 0.035)
        chair_box("CognacInlay", -0.18, 0.0, 0.67, 0.05, 0.46, 0.20, "cognac_leather", 0.025)
        for (lx, ly) in [(0.19, 0.20), (0.19, -0.20), (-0.19, 0.20), (-0.19, -0.20)]:
            px = cx + lx * math.cos(face_ang) - ly * math.sin(face_ang)
            py = cy + lx * math.sin(face_ang) + ly * math.cos(face_ang)
            make_cylinder(f"DiningChair_{ci}_Leg_{lx:.1f}_{ly:.1f}", (px, py, 0.22), 0.018, 0.44, "black_walnut", "05_Furniture_Soft_Decor", segments=12)

    # West Dining Sideboard Credenza against New Storage Room East Wall (x = 9.91 .. 10.36, y = 7.15 .. 8.70)
    make_box("Dining_Sideboard_Walnut", 9.91, 10.36, 7.15, 8.70, 0.18, 0.84, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.1, bevel=0.008)
    make_box("Dining_Sideboard_ViolaTop", 9.91, 10.38, 7.14, 8.71, 0.84, 0.88, "calacatta_viola", "04_Millwork_Walnut_Stone", uv_scale=1.5, bevel=0.006)
    make_box("Dining_Sideboard_LED", 9.92, 10.25, 7.22, 8.62, 0.15, 0.18, "led_2700k", "04_Millwork_Walnut_Stone")
    build_olive_tree("Tree_Dining_EastWindow", 16.05, 9.80, scale=0.95)

    # --- 开放式厨房 + 合并阳台 B (x = 11.37 .. 16.62, y = 10.55 .. 14.68) ---
    # 2) Horizontal Calacatta Viola Waterfall Island + Cantilevered Black Walnut Breakfast Bar (x = 12.45 .. 15.35, y = 11.38 .. 12.38)
    ix0, ix1, iy0, iy1 = 12.45, 15.35, 11.45, 12.38
    make_box("Kitchen_Island_WalnutBase", ix0 + 0.08, ix1 - 0.08, iy0 + 0.18, iy1 - 0.04, 0.04, 0.86, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.2)
    make_box("Kitchen_Island_ToeLED", ix0 + 0.12, ix1 - 0.12, iy0 + 0.15, iy1 - 0.06, 0.01, 0.04, "led_2700k", "04_Millwork_Walnut_Stone")
    # Calacatta Viola top slab + East & West waterfall legs!
    make_box("Kitchen_Island_ViolaTop", ix0, ix1, iy0 + 0.12, iy1, 0.86, 0.92, "calacatta_viola", "04_Millwork_Walnut_Stone", uv_scale=1.8, bevel=0.008)
    make_box("Kitchen_Island_ViolaFallW", ix0, ix0 + 0.065, iy0 + 0.12, iy1, 0.002, 0.86, "calacatta_viola", "04_Millwork_Walnut_Stone", uv_scale=1.8, bevel=0.006)
    make_box("Kitchen_Island_ViolaFallE", ix1 - 0.065, ix1, iy0 + 0.12, iy1, 0.002, 0.86, "calacatta_viola", "04_Millwork_Walnut_Stone", uv_scale=1.8, bevel=0.006)
    # Cantilevered dark walnut bar counter on South side + 3 cognac-leather bar stools
    make_box("Kitchen_Island_WalnutBar", ix0 + 0.25, ix1 - 0.15, iy0 - 0.16, iy0 + 0.22, 0.74, 0.80, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.1, bevel=0.01)
    for si in range(3):
        sx = 12.98 + si * 0.82
        sy = iy0 - 0.28
        make_box(f"Kitchen_BarStool_Seat_{si}", sx - 0.19, sx + 0.19, sy - 0.18, sy + 0.18, 0.62, 0.69, "cognac_leather", "05_Furniture_Soft_Decor", uv_scale=0.5, bevel=0.03)
        make_box(f"Kitchen_BarStool_Back_{si}", sx - 0.18, sx + 0.18, sy - 0.21, sy - 0.13, 0.68, 0.83, "black_walnut", "05_Furniture_Soft_Decor", uv_scale=0.8, bevel=0.02)
        for (dx, dy) in [(-0.15, -0.14), (0.15, -0.14), (-0.15, 0.14), (0.15, 0.14)]:
            make_cylinder(f"Kitchen_BarStool_Leg_{si}_{dx:.2f}_{dy:.2f}", (sx + dx, sy + dy, 0.31), 0.014, 0.62, "black_walnut", "05_Furniture_Soft_Decor", segments=10)

    # 3) West Cooktop + North Window Sink L-Shaped Matte Milky-White Cabinetry
    make_box("Kitchen_WestBaseCab", 11.38, 12.02, 10.65, 13.84, 0.0, 0.86, "matte_cream_lacquer", "04_Millwork_Walnut_Stone", bevel=0.005)
    make_box("Kitchen_WestViolaCounter", 11.38, 12.05, 10.65, 13.84, 0.86, 0.90, "calacatta_viola", "04_Millwork_Walnut_Stone", uv_scale=1.6, bevel=0.005)
    make_box("Kitchen_WestUpperCab", 11.38, 11.76, 10.65, 13.84, 1.58, 2.75, "matte_cream_lacquer", "04_Millwork_Walnut_Stone", bevel=0.005)
    make_box("Kitchen_WestBacksplash", 11.38, 11.42, 10.65, 13.84, 0.90, 1.58, "calacatta_viola", "04_Millwork_Walnut_Stone", uv_scale=1.6)
    make_box("Kitchen_WestUnderLED", 11.68, 11.74, 10.70, 13.78, 1.56, 1.58, "led_2700k", "04_Millwork_Walnut_Stone")
    # Flush black induction cooktop
    make_box("Kitchen_InductionHob", 11.50, 11.94, 11.75, 12.55, 0.90, 0.908, "appliance_black_glass", "04_Millwork_Walnut_Stone")

    # North Sink Run under window (x = 12.02 .. 14.30, y = 13.22 .. 13.84)
    make_box("Kitchen_NorthSinkCab", 12.02, 14.30, 13.22, 13.84, 0.0, 0.86, "matte_cream_lacquer", "04_Millwork_Walnut_Stone", bevel=0.005)
    make_box("Kitchen_NorthSinkCounter", 12.02, 14.30, 13.20, 13.84, 0.86, 0.90, "calacatta_viola", "04_Millwork_Walnut_Stone", uv_scale=1.6)
    make_box("Kitchen_SinkBasin", 12.60, 13.35, 13.34, 13.72, 0.87, 0.904, "dark_bronze_frame", "04_Millwork_Walnut_Stone")
    make_cylinder("Kitchen_SinkFaucet", (12.98, 13.76, 1.04), 0.016, 0.28, "antique_bronze", "04_Millwork_Walnut_Stone", segments=14)

    # 4) Balcony B Recessed Full-Height American Black Walnut Appliance, Fridge & Smoked-Glass Wine Wall (x = 14.32 .. 16.58, y = 14.02 .. 14.64)
    make_box("Kitchen_TallWalnutBank", 14.32, 15.82, 14.02, 14.64, 0.0, 2.76, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.2, bevel=0.006)
    # Built-in double black-glass steam/bake ovens
    make_box("Kitchen_BuiltInOven_Top", 14.44, 15.04, 14.00, 14.04, 1.32, 1.78, "appliance_black_glass", "04_Millwork_Walnut_Stone")
    make_box("Kitchen_BuiltInOven_Bot", 14.44, 15.04, 14.00, 14.04, 0.78, 1.26, "appliance_black_glass", "04_Millwork_Walnut_Stone")
    # Smoked-glass backlit wine & glassware showcase on East end (x = 15.84 .. 16.56)
    make_box("Kitchen_WineCab_Case", 15.84, 16.56, 14.06, 14.64, 0.0, 2.76, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.2)
    for ws in range(4):
        wz = 0.65 + ws * 0.48
        make_box(f"Kitchen_WineShelf_{ws}", 15.88, 16.52, 14.10, 14.58, wz, wz + 0.025, "black_walnut", "04_Millwork_Walnut_Stone")
        make_box(f"Kitchen_WineLED_{ws}", 15.90, 16.50, 14.52, 14.57, wz + 0.025, wz + 0.04, "led_2700k", "04_Millwork_Walnut_Stone")
    make_box("Kitchen_WineGlassDoor", 15.85, 16.55, 14.02, 14.05, 0.08, 2.70, "smoked_glass", "03_Windows_Doors_Glass")


def build_foyer_and_dual_storage_rooms():
    """
    - 玄关 Foyer (x = 3.28 .. 5.80, y = 8.75 .. 10.55): Floating backlit walnut shoe cabinet + entry bench
    - 800 库 (x = 3.28 .. 6.12, y = 7.02 .. 8.68): Walk-in U-shaped walnut storage shelving + LED strips
    - [Image #3] 新建封闭储物间 (x = 8.08 .. 9.70, y = 7.42 .. 8.68): Multi-tier walnut storage shelving + LED strips
    """
    # Foyer South floating walnut shoe/coat cabinet (against 800库 North wall)
    make_box("Foyer_FloatingShoeCab", 3.45, 5.62, 8.83, 9.22, 0.20, 2.45, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.2, bevel=0.006)
    make_box("Foyer_ShoeCab_ViolaNiche", 3.95, 5.25, 8.86, 9.23, 0.96, 1.38, "calacatta_viola", "04_Millwork_Walnut_Stone", uv_scale=1.4)
    make_box("Foyer_ShoeCab_NicheLED", 3.98, 5.22, 9.14, 9.20, 1.35, 1.38, "led_2700k", "04_Millwork_Walnut_Stone")
    make_box("Foyer_ShoeCab_BotLED", 3.50, 5.58, 8.88, 9.16, 0.17, 0.20, "led_2700k", "04_Millwork_Walnut_Stone")
    # Foyer North upholstered bouclé shoe-changing bench
    make_box("Foyer_Bench_Walnut", 3.85, 5.15, 10.08, 10.45, 0.04, 0.36, "black_walnut", "05_Furniture_Soft_Decor", bevel=0.01)
    make_box("Foyer_Bench_Cushion", 3.87, 5.13, 10.10, 10.43, 0.36, 0.44, "cream_boucle", "05_Furniture_Soft_Decor", bevel=0.025)

    # 800 库 interior multi-tier walnut shelving (visible in cutaway dollhouse view!)
    for tier in range(4):
        tz = 0.45 + tier * 0.52
        make_box(f"Storage800_NorthShelf_{tier}", 3.32, 5.72, 8.28, 8.66, tz, tz + 0.03, "black_walnut", "04_Millwork_Walnut_Stone")
        make_box(f"Storage800_SouthShelf_{tier}", 3.32, 5.72, 7.04, 7.42, tz, tz + 0.03, "black_walnut", "04_Millwork_Walnut_Stone")
    make_box("Storage800_LED_N", 3.40, 5.65, 8.32, 8.38, 2.02, 2.05, "led_2700k", "04_Millwork_Walnut_Stone")

    # [Image #3] 卫生间 A 正北方新建储物间 interior multi-tier walnut shelving!
    for tier in range(4):
        tz = 0.45 + tier * 0.52
        make_box(f"NewStorage_EastShelf_{tier}", 9.24, 9.68, 7.44, 8.66, tz, tz + 0.03, "black_walnut", "04_Millwork_Walnut_Stone")
        make_box(f"NewStorage_NorthShelf_{tier}", 8.42, 9.24, 8.28, 8.66, tz, tz + 0.03, "black_walnut", "04_Millwork_Walnut_Stone")
    make_box("NewStorage_LED", 9.26, 9.32, 7.50, 8.60, 2.02, 2.05, "led_2700k", "04_Millwork_Walnut_Stone")


def build_esports_study_room():
    """
    Top-Left 10.4㎡ Room (x = 3.20 .. 6.20, y = 10.55 .. 14.75):
    Black Walnut Esports Gaming Room + Study (NO bed!):
    - West 3D fluted walnut acoustic slat wall + razor 2700K vertical LED slits + keyboard pegboard
    - West + North L-shaped cantilevered floating dark walnut desk with rear warm LED glow
    - 49-inch 32:9 curved ultrawide monitor + white panoramic glass water-cooled PC + cream ergonomic chair
    - East tall black walnut & smoked-glass collectible cabinet + cozy bouclé reading chair
    """
    # 1) West 3D Fluted Black Walnut Acoustic Slat Wall (x = 3.31 .. 3.37, y = 10.75 .. 14.55)
    make_box("Esports_WestBackPanel", 3.30, 3.33, 10.72, 14.58, 0.0, 2.75, "wall_cap", "04_Millwork_Walnut_Stone")
    n_slats = 24
    sy_step = (14.56 - 10.74) / n_slats
    for si in range(n_slats):
        sy = 10.74 + si * sy_step
        if si in (6, 17):
            make_box(f"Esports_RazorLED_{si}", 3.32, 3.36, sy + 0.01, sy + sy_step - 0.03, 0.78, 2.68, "led_2700k", "04_Millwork_Walnut_Stone")
        else:
            make_box(f"Esports_WalnutSlat_{si}", 3.33, 3.38, sy + 0.01, sy + sy_step - 0.04, 0.0, 2.74, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.1)

    # Custom dark walnut pegboard with displayed mechanical keyboards
    make_box("Esports_Pegboard", 3.38, 3.41, 11.45, 12.45, 1.25, 1.95, "black_walnut", "04_Millwork_Walnut_Stone", bevel=0.005)
    make_box("Esports_DisplayKB1", 3.41, 3.44, 11.60, 11.96, 1.62, 1.76, "ivory_linen", "05_Furniture_Soft_Decor", bevel=0.005)
    make_box("Esports_DisplayKB2", 3.41, 3.44, 11.98, 12.34, 1.40, 1.54, "cognac_leather", "05_Furniture_Soft_Decor", bevel=0.005)

    # 2) L-Shaped Cantilevered Floating Black Walnut Desk (West run + North window return)
    make_box("Esports_LDesk_West", 3.36, 4.08, 11.15, 14.60, 0.72, 0.77, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.2, bevel=0.008)
    make_box("Esports_LDesk_North", 4.08, 5.55, 13.92, 14.60, 0.72, 0.77, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.2, bevel=0.008)
    make_box("Esports_LDesk_DrawerUnit", 3.40, 4.04, 11.18, 11.68, 0.12, 0.72, "black_walnut", "04_Millwork_Walnut_Stone", bevel=0.006)
    make_box("Esports_DeskRearLED_W", 3.36, 3.40, 11.20, 14.55, 0.77, 0.79, "led_2700k", "04_Millwork_Walnut_Stone")
    make_box("Esports_DeskRearLED_N", 4.08, 5.50, 14.56, 14.60, 0.77, 0.79, "led_2700k", "04_Millwork_Walnut_Stone")

    # 3) 49-Inch 32:9 Curved Super-Ultrawide Gaming Monitor + Keyboard + White Glass Water-Cooled PC Tower
    mc_x, mc_y = 4.35, 12.82
    r_mon = 0.85
    for mi in range(10):
        a0 = math.pi - 0.62 + (1.24 * mi) / 10.0
        a1 = math.pi - 0.62 + (1.24 * (mi + 1)) / 10.0
        p0 = (mc_x + r_mon * math.cos(a0), mc_y + r_mon * math.sin(a0))
        p1 = (mc_x + r_mon * math.cos(a1), mc_y + r_mon * math.sin(a1))
        slen = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        sang = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=(slen + 0.002, 0.025, 0.36), verts=bm.verts)
        mesh = bpy.data.meshes.new(f"Esports_49Ultrawide_{mi}")
        bm.to_mesh(mesh)
        bm.free()
        mobj = bpy.data.objects.new(f"Esports_49Ultrawide_{mi}", mesh)
        mobj.location = ((p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5, 1.12)
        mobj.rotation_euler = (0.0, 0.0, sang)
        link_obj(mobj, "05_Furniture_Soft_Decor")
        bpy.context.view_layer.update()
        assign_mat(mobj, "monitor_screen", uv_scale=1.0)

    make_cylinder("Esports_MonitorArm", (3.46, 12.82, 0.94), 0.022, 0.36, "dark_bronze_frame", "05_Furniture_Soft_Decor", segments=14)
    make_box("Esports_DeskMat", 3.60, 4.02, 12.35, 13.30, 0.77, 0.775, "dark_bronze_frame", "05_Furniture_Soft_Decor")
    make_box("Esports_Keyboard", 3.72, 3.88, 12.58, 12.96, 0.775, 0.795, "ivory_linen", "05_Furniture_Soft_Decor", bevel=0.004)
    # White Panoramic Tempered-Glass Water-Cooled PC ("海景房主机") on North return
    make_box("Esports_PC_WhiteChassis", 4.18, 4.44, 14.08, 14.52, 0.77, 1.24, "matte_ceramic", "05_Furniture_Soft_Decor", bevel=0.006)
    make_box("Esports_PC_GlassSide", 4.44, 4.46, 14.10, 14.50, 0.79, 1.22, "river_glass", "03_Windows_Doors_Glass")
    make_cylinder("Esports_PC_WaterBlockGlow", (4.32, 14.32, 1.04), 0.048, 0.03, "led_2700k", "05_Furniture_Soft_Decor", segments=20, rot_euler=(0, math.pi * 0.5, 0))

    # Cream leather & dark walnut ergonomic chair
    make_cylinder("Esports_ChairBase", (4.42, 12.82, 0.06), 0.28, 0.08, "antique_bronze", "05_Furniture_Soft_Decor", segments=5)
    make_cylinder("Esports_ChairStem", (4.42, 12.82, 0.24), 0.026, 0.32, "dark_bronze_frame", "05_Furniture_Soft_Decor", segments=14)
    make_box("Esports_ChairSeat", 4.16, 4.66, 12.56, 13.08, 0.42, 0.50, "ivory_linen", "05_Furniture_Soft_Decor", bevel=0.035)
    make_box("Esports_ChairBack", 4.58, 4.70, 12.58, 13.06, 0.48, 1.18, "ivory_linen", "05_Furniture_Soft_Decor", bevel=0.035)
    make_box("Esports_ChairWalnutShell", 4.66, 4.73, 12.60, 13.04, 0.50, 1.14, "black_walnut", "05_Furniture_Soft_Decor", bevel=0.025)

    # 4) East Tall Black Walnut & Smoked-Glass Bookcase / Collectible Cabinet + Reading Chair
    make_box("Esports_EastBookcase", 5.68, 6.10, 12.30, 14.60, 0.0, 2.74, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.2)
    for bs in range(4):
        bz = 0.62 + bs * 0.48
        make_box(f"Esports_BookShelf_{bs}", 5.71, 6.06, 12.35, 14.55, bz, bz + 0.025, "black_walnut", "04_Millwork_Walnut_Stone")
        make_box(f"Esports_BookLED_{bs}", 5.73, 5.78, 12.40, 14.50, bz + 0.025, bz + 0.04, "led_2700k", "04_Millwork_Walnut_Stone")
    make_box("Esports_BookGlassDoor", 5.66, 5.685, 12.32, 14.58, 0.08, 2.68, "smoked_glass", "03_Windows_Doors_Glass")
    # Cozy arched bouclé reading chair & olive plant
    make_box("Esports_ReadChairSeat", 5.18, 5.78, 11.72, 12.26, 0.14, 0.40, "cream_boucle", "05_Furniture_Soft_Decor", bevel=0.05)
    make_box("Esports_ReadChairBack", 5.62, 5.84, 11.72, 12.26, 0.38, 0.76, "cream_boucle", "05_Furniture_Soft_Decor", bevel=0.05)
    build_olive_tree("Tree_Esports_North", 5.32, 13.55, scale=0.68)


def build_master_suite_and_bedrooms():
    """
    - 24.2㎡ Master Bedroom (x = 2.00 .. 6.20, y = 0.10 .. 4.95) with floating King bed + bring-over mattress + fluted walnut/plaster backlit headboard (NO pendants!)
    - 全敞开 L-Shaped Black Walnut & Smoked-Glass Walk-in Closet (x = 0.00 .. 4.65, y = 4.95 .. 6.95, ZERO dividing wall!)
    - 8.5㎡ Master Bathroom (x = 0.00 .. 2.00, y = 0.10 .. 4.95): Oval freestanding tub + fluted walnut & Calacatta Viola double vanity + rain shower
    - Secondary Bedroom A (14.4㎡) & Guest Bedroom B (11.5㎡) & Bathroom A (5.4㎡) & Public Bath (3.4㎡)
    """
    # --- 1) MASTER BEDROOM (24.2㎡) ---
    make_box("Master_WoolRug", 2.48, 5.95, 1.02, 3.92, 0.003, 0.016, "wool_rug", "05_Furniture_Soft_Decor", uv_scale=0.9, bevel=0.005)
    # East Headboard Feature Wall: Flanking fluted black walnut panels + backlit milky-white plaster center panel
    make_box("Master_Headboard_WalnutS", 6.04, 6.12, 0.35, 1.38, 0.0, 2.74, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.1)
    make_box("Master_Headboard_WalnutN", 6.04, 6.12, 3.58, 4.65, 0.0, 2.74, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.1)
    for side_y in [0.42, 0.56, 0.70, 0.84, 0.98, 1.12, 1.26, 3.68, 3.82, 3.96, 4.10, 4.24, 4.38, 4.52]:
        make_cylinder(f"Master_HBFlute_{side_y:.2f}", (6.03, side_y, 1.37), 0.032, 2.74, "black_walnut", "04_Millwork_Walnut_Stone", segments=10, bevel=0.0)
    make_box("Master_Headboard_LED", 6.05, 6.10, 1.36, 3.60, 1.12, 2.52, "led_2700k", "04_Millwork_Walnut_Stone")
    make_box("Master_Headboard_Plaster", 5.99, 6.06, 1.32, 3.64, 1.08, 2.56, "milky_plaster", "04_Millwork_Walnut_Stone", uv_scale=1.6, bevel=0.015)
    make_box("Master_Headboard_Cushion", 5.88, 6.02, 1.44, 3.52, 0.52, 1.16, "cream_boucle", "05_Furniture_Soft_Decor", uv_scale=0.55, bevel=0.04)

    # Floating King Platform Bed + Bring-Over Mattress (自带主卧床垫!)
    make_box("Master_Bed_RecessedBase", 4.10, 5.95, 1.60, 3.36, 0.016, 0.16, "dark_bronze_frame", "05_Furniture_Soft_Decor")
    make_box("Master_Bed_UnderLED", 4.02, 5.96, 1.54, 3.42, 0.14, 0.165, "led_2700k", "05_Furniture_Soft_Decor")
    make_box("Master_Bed_WalnutFrame", 3.82, 6.02, 1.40, 3.56, 0.165, 0.30, "black_walnut", "05_Furniture_Soft_Decor", uv_scale=1.1, bevel=0.02)
    make_box("Master_BringOverMattress", 3.90, 5.90, 1.48, 3.48, 0.30, 0.54, "ivory_linen", "05_Furniture_Soft_Decor", uv_scale=0.8, bevel=0.045)
    make_box("Master_Duvet", 3.86, 5.38, 1.45, 3.51, 0.48, 0.58, "ivory_linen", "05_Furniture_Soft_Decor", uv_scale=0.7, bevel=0.04)
    make_box("Master_CognacThrow", 3.85, 4.45, 1.44, 3.52, 0.50, 0.595, "cognac_leather", "05_Furniture_Soft_Decor", uv_scale=0.6, bevel=0.025)
    for py in (1.96, 3.00):
        make_box(f"Master_PillowBack_{py:.1f}", 5.56, 5.86, py - 0.38, py + 0.38, 0.54, 0.72, "ivory_linen", "05_Furniture_Soft_Decor", bevel=0.045)
        make_box(f"Master_PillowFront_{py:.1f}", 5.34, 5.60, py - 0.32, py + 0.32, 0.54, 0.68, "taupe_fabric", "05_Furniture_Soft_Decor", bevel=0.04)
    # Two cantilevered floating walnut nightstands (NO pendant lights!)
    make_box("Master_Nightstand_S", 5.55, 6.02, 0.78, 1.34, 0.34, 0.48, "black_walnut", "04_Millwork_Walnut_Stone", bevel=0.008)
    make_box("Master_Nightstand_N", 5.55, 6.02, 3.62, 4.18, 0.34, 0.48, "black_walnut", "04_Millwork_Walnut_Stone", bevel=0.008)
    # South Window Lounge Bench + Olive Tree
    make_box("Master_WindowBench", 3.25, 4.95, 0.30, 0.76, 0.14, 0.42, "cream_boucle", "05_Furniture_Soft_Decor", bevel=0.04)
    build_olive_tree("Tree_Master_South", 2.48, 0.65, scale=0.88)

    # --- 2) OPEN WALK-IN CLOSET (全敞开 L 型黑胡桃木 + 茶色玻璃发光衣帽间, x = 0.08 .. 4.65, y = 4.95 .. 6.86) ---
    # North full-height wardrobe wall (x = 0.10 .. 4.55, y = 6.26 .. 6.84)
    make_box("Closet_NorthCarcass", 0.10, 4.55, 6.26, 6.84, 0.0, 2.75, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.2)
    for wi in range(5):
        wx0 = 0.16 + wi * 0.87
        wx1 = wx0 + 0.83
        make_box(f"Closet_NorthLED_{wi}", wx0 + 0.02, wx0 + 0.05, 6.32, 6.38, 0.15, 2.62, "led_2700k", "04_Millwork_Walnut_Stone")
        make_cylinder(f"Closet_HangRail_{wi}", ((wx0 + wx1) * 0.5, 6.55, 2.08), 0.014, 0.80, "antique_bronze", "04_Millwork_Walnut_Stone", segments=12, rot_euler=(0, math.pi * 0.5, 0))
        make_box(f"Closet_Garments_{wi}", wx0 + 0.10, wx1 - 0.12, 6.36, 6.72, 1.18, 2.02, "ivory_linen" if wi % 2 == 0 else "taupe_fabric", "05_Furniture_Soft_Decor", bevel=0.02)
        make_box(f"Closet_MidShelf_{wi}", wx0, wx1, 6.28, 6.82, 0.96, 0.99, "black_walnut", "04_Millwork_Walnut_Stone")
        make_box(f"Closet_SmokedDoor_{wi}", wx0, wx1, 6.23, 6.255, 0.06, 2.68, "smoked_glass", "03_Windows_Doors_Glass")

    # West closet wardrobe return + Calacatta Viola backlit dressing vanity (x = 0.10 .. 0.68, y = 5.00 .. 6.26)
    make_box("Closet_WestVanityTop", 0.12, 0.66, 5.02, 6.22, 0.72, 0.78, "calacatta_viola", "04_Millwork_Walnut_Stone", uv_scale=1.5, bevel=0.008)
    make_box("Closet_WestVanityDrawer", 0.12, 0.64, 5.02, 6.22, 0.60, 0.72, "black_walnut", "04_Millwork_Walnut_Stone", bevel=0.006)
    make_cylinder("Closet_VanityMirrorGlow", (0.14, 5.62, 1.38), 0.38, 0.02, "led_2700k", "04_Millwork_Walnut_Stone", segments=36, rot_euler=(0, math.pi * 0.5, 0))
    make_cylinder("Closet_VanityMirror", (0.16, 5.62, 1.38), 0.36, 0.02, "mirror", "04_Millwork_Walnut_Stone", segments=36, rot_euler=(0, math.pi * 0.5, 0))
    make_cylinder("Closet_VanityStool", (0.86, 5.62, 0.23), 0.21, 0.46, "cream_boucle", "05_Furniture_Soft_Decor", segments=24, bevel=0.03)

    # --- 3) 8.5㎡ MASTER BATHROOM (x = 0.00 .. 2.00, y = 0.10 .. 4.95) ---
    # Sculptural Oval Freestanding Matte-White Stone Bathtub by South Window
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=48, radius1=0.38, radius2=0.43, depth=0.58)
    bmesh.ops.scale(bm, vec=(1.95, 1.0, 1.0), verts=bm.verts)
    mesh = bpy.data.meshes.new("MasterBath_FreestandingTub")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    tub = bpy.data.objects.new("MasterBath_FreestandingTub", mesh)
    tub.location = (1.02, 0.82, 0.29)
    link_obj(tub, "04_Millwork_Walnut_Stone")
    bpy.context.view_layer.update()
    assign_mat(tub, "matte_ceramic", uv_scale=1.0)
    make_cylinder("MasterBath_TubFiller", (1.72, 0.82, 0.46), 0.022, 0.92, "antique_bronze", "04_Millwork_Walnut_Stone", segments=16)

    # West Floating Fluted Black Walnut & Calacatta Viola Double Vanity + Halo Mirror
    make_box("MasterBath_DoubleVanity_Cab", 0.12, 0.66, 1.75, 3.65, 0.32, 0.78, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.1, bevel=0.008)
    make_box("MasterBath_DoubleVanity_Viola", 0.12, 0.68, 1.74, 3.66, 0.78, 0.85, "calacatta_viola", "04_Millwork_Walnut_Stone", uv_scale=1.6, bevel=0.006)
    make_box("MasterBath_DoubleVanity_LED", 0.14, 0.56, 1.80, 3.60, 0.29, 0.32, "led_2700k", "04_Millwork_Walnut_Stone")
    make_box("MasterBath_MirrorHalo", 0.12, 0.14, 1.86, 3.54, 1.06, 2.06, "led_2700k", "04_Millwork_Walnut_Stone")
    make_box("MasterBath_MirrorGlass", 0.14, 0.16, 1.90, 3.50, 1.10, 2.02, "mirror", "04_Millwork_Walnut_Stone")

    # East Walk-in Smoked-Glass Rain Shower & Wall-Hung Ceramic Toilet
    make_box("MasterBath_ShowerGlass", 1.18, 1.205, 2.55, 3.75, 0.0, 2.45, "smoked_glass", "03_Windows_Doors_Glass")
    make_cylinder("MasterBath_RainHead", (1.58, 3.25, 2.42), 0.16, 0.02, "antique_bronze", "04_Millwork_Walnut_Stone", segments=24)
    make_box("MasterBath_WallToilet", 1.38, 1.90, 1.75, 2.14, 0.14, 0.43, "matte_ceramic", "04_Millwork_Walnut_Stone", bevel=0.04)

    # --- 4) SECONDARY BEDROOM A (14.4㎡, x = 6.20 .. 9.80, y = 0.10 .. 4.45) ---
    make_box("BedA_WoolRug", 6.55, 9.35, 0.85, 3.25, 0.003, 0.015, "wool_rug", "05_Furniture_Soft_Decor", uv_scale=0.9)
    make_box("BedA_HeadboardWall", 9.62, 9.70, 0.70, 3.40, 0.0, 2.74, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.2)
    make_box("BedA_HeadboardCushion", 9.48, 9.62, 1.15, 2.95, 0.48, 1.12, "cream_boucle", "05_Furniture_Soft_Decor", bevel=0.035)
    make_box("BedA_UnderLED", 7.62, 9.56, 1.24, 2.86, 0.14, 0.17, "led_2700k", "05_Furniture_Soft_Decor")
    make_box("BedA_Frame", 7.48, 9.60, 1.15, 2.95, 0.17, 0.30, "black_walnut", "05_Furniture_Soft_Decor", bevel=0.02)
    make_box("BedA_Mattress", 7.55, 9.50, 1.20, 2.90, 0.30, 0.52, "ivory_linen", "05_Furniture_Soft_Decor", bevel=0.04)
    make_box("BedA_Throw", 7.52, 8.15, 1.18, 2.92, 0.46, 0.55, "taupe_fabric", "05_Furniture_Soft_Decor", bevel=0.025)
    make_box("BedA_Wardrobe", 6.28, 6.86, 0.45, 3.25, 0.0, 2.74, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.2)

    # --- 5) GUEST BEDROOM B (11.5㎡, x = 8.00 .. 11.30, y = 10.55 .. 14.75) ---
    make_box("BedB_WoolRug", 8.45, 10.95, 11.35, 13.75, 0.003, 0.015, "wool_rug", "05_Furniture_Soft_Decor", uv_scale=0.9)
    make_box("BedB_HeadboardWall", 11.14, 11.22, 11.20, 13.95, 0.0, 2.74, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.2)
    make_box("BedB_HeadboardCushion", 11.00, 11.14, 11.72, 13.48, 0.48, 1.12, "cream_boucle", "05_Furniture_Soft_Decor", bevel=0.035)
    make_box("BedB_UnderLED", 9.22, 11.08, 11.80, 13.40, 0.14, 0.17, "led_2700k", "05_Furniture_Soft_Decor")
    make_box("BedB_Frame", 9.08, 11.12, 11.72, 13.48, 0.17, 0.30, "black_walnut", "05_Furniture_Soft_Decor", bevel=0.02)
    make_box("BedB_Mattress", 9.15, 11.02, 11.77, 13.43, 0.30, 0.52, "ivory_linen", "05_Furniture_Soft_Decor", bevel=0.04)
    make_box("BedB_Wardrobe", 8.85, 11.18, 10.63, 11.18, 0.0, 2.74, "black_walnut", "04_Millwork_Walnut_Stone", uv_scale=1.2)

    # --- 6) BATHROOM A (5.4㎡) & NORTH PUBLIC BATH (3.4㎡) ---
    # Bathroom A (x = 8.00 .. 9.80, y = 4.45 .. 7.35)
    make_box("BathA_VanityCab", 9.18, 9.70, 4.65, 5.75, 0.32, 0.78, "black_walnut", "04_Millwork_Walnut_Stone", bevel=0.008)
    make_box("BathA_VanityTop", 9.16, 9.70, 4.64, 5.76, 0.78, 0.84, "calacatta_viola", "04_Millwork_Walnut_Stone", uv_scale=1.4)
    make_box("BathA_Mirror", 9.67, 9.70, 4.72, 5.68, 1.08, 1.98, "mirror", "04_Millwork_Walnut_Stone")
    make_box("BathA_ShowerGlass", 8.08, 9.70, 6.38, 6.405, 0.0, 2.40, "smoked_glass", "03_Windows_Doors_Glass")
    make_box("BathA_Toilet", 9.18, 9.70, 5.88, 6.26, 0.14, 0.43, "matte_ceramic", "04_Millwork_Walnut_Stone", bevel=0.035)

    # Public Bath (x = 6.20 .. 8.00, y = 12.45 .. 14.75)
    make_box("PubBath_VanityCab", 6.28, 6.78, 12.68, 13.55, 0.32, 0.78, "black_walnut", "04_Millwork_Walnut_Stone", bevel=0.008)
    make_box("PubBath_VanityTop", 6.28, 6.80, 12.67, 13.56, 0.78, 0.84, "calacatta_viola", "04_Millwork_Walnut_Stone", uv_scale=1.4)
    make_box("PubBath_ShowerGlass", 6.28, 7.92, 13.95, 13.975, 0.0, 2.40, "smoked_glass", "03_Windows_Doors_Glass")
    make_box("PubBath_Toilet", 7.40, 7.92, 13.15, 13.52, 0.14, 0.43, "matte_ceramic", "04_Millwork_Walnut_Stone", bevel=0.035)


# ==============================================================================
# 7. SCULPTED NO-MAIN-LIGHT CEILINGS + 2700K COVES + PROJECTOR + BOSE 950
#    (All prefixed `Ceiling_` in `07_Ceilings_LED_AV` for 1-click Cutaway Toggle!)
# ==============================================================================
def build_ceilings_and_av():
    def make_cove_room_ceiling(tag, x0, x1, y0, y1, margin=0.45):
        """Creates perimeter dropped ceiling soffit + recessed inner plaster deck + 2700K glowing linear LED cove!"""
        # Upper full deck at z = 2.84..2.92
        make_box(f"Ceiling_Deck_{tag}", x0, x1, y0, y1, 2.84, 2.91, "milky_plaster", "07_Ceilings_LED_AV", uv_scale=2.2)
        # Dropped perimeter soffit frames (z = 2.71..2.84)
        make_box(f"Ceiling_SoffitS_{tag}", x0, x1, y0, y0 + margin, 2.71, 2.84, "milky_plaster", "07_Ceilings_LED_AV", uv_scale=2.2)
        make_box(f"Ceiling_SoffitN_{tag}", x0, x1, y1 - margin, y1, 2.71, 2.84, "milky_plaster", "07_Ceilings_LED_AV", uv_scale=2.2)
        make_box(f"Ceiling_SoffitW_{tag}", x0, x0 + margin, y0 + margin, y1 - margin, 2.71, 2.84, "milky_plaster", "07_Ceilings_LED_AV", uv_scale=2.2)
        make_box(f"Ceiling_SoffitE_{tag}", x1 - margin, x1, y0 + margin, y1 - margin, 2.71, 2.84, "milky_plaster", "07_Ceilings_LED_AV", uv_scale=2.2)
        # Recessed 2700K warm LED cove perimeter strips!
        t = 0.035
        make_box(f"Ceiling_LED_S_{tag}", x0 + margin, x1 - margin, y0 + margin, y0 + margin + t, 2.74, 2.78, "led_2700k", "07_Ceilings_LED_AV")
        make_box(f"Ceiling_LED_N_{tag}", x0 + margin, x1 - margin, y1 - margin - t, y1 - margin, 2.74, 2.78, "led_2700k", "07_Ceilings_LED_AV")
        make_box(f"Ceiling_LED_W_{tag}", x0 + margin, x0 + margin + t, y0 + margin, y1 - margin, 2.74, 2.78, "led_2700k", "07_Ceilings_LED_AV")
        make_box(f"Ceiling_LED_E_{tag}", x1 - margin - t, x1 - margin, y0 + margin, y1 - margin, 2.74, 2.78, "led_2700k", "07_Ceilings_LED_AV")

    # Living Room Cinema Ceiling + Curved SE Deck
    make_cove_room_ceiling("Living", 9.85, 16.65, 0.05, 6.80, margin=0.58)
    # Dining Room Circular Sculpted Cove Ceiling (ZERO chandelier, r_outer=1.65 cleanly separated from y=6.80!)
    make_box("Ceiling_Deck_Dining", 9.85, 16.65, 6.80, 10.55, 2.84, 2.91, "milky_plaster", "07_Ceilings_LED_AV", uv_scale=2.2)
    make_ring_annulus("Ceiling_Dining_RoundCoveLED", 13.15, 8.55, 2.75, 2.81, 1.34, 1.29, "led_2700k", "07_Ceilings_LED_AV", segments=48)
    make_ring_annulus("Ceiling_Dining_RoundSoffit", 13.15, 8.55, 2.73, 2.84, 1.66, 1.34, "milky_plaster", "07_Ceilings_LED_AV", segments=48)

    # 1.8m Four-Bevel Crossroads Octagonal Cove Ceiling
    make_box("Ceiling_Deck_FoyerCorridor", 3.22, 9.85, 4.45, 12.45, 2.84, 2.91, "milky_plaster", "07_Ceilings_LED_AV", uv_scale=2.2)
    make_ring_annulus("Ceiling_Crossroads_OctagonLED", 7.10, 9.65, 2.74, 2.80, 0.68, 0.63, "led_2700k", "07_Ceilings_LED_AV", segments=8, rot_offset=math.pi / 8)

    # Kitchen, Master Suite, Esports Study, Bedrooms & Baths
    make_cove_room_ceiling("Kitchen", 11.32, 16.65, 10.55, 14.70, margin=0.42)
    make_cove_room_ceiling("MasterBed", 2.02, 6.18, 0.12, 4.95, margin=0.45)
    make_cove_room_ceiling("MasterClosetBath", 0.02, 4.65, 4.95, 6.92, margin=0.32)
    make_box("Ceiling_Deck_MasterBath", 0.02, 2.02, 0.12, 4.95, 2.76, 2.90, "milky_plaster", "07_Ceilings_LED_AV", uv_scale=2.0)
    make_cove_room_ceiling("Esports", 3.22, 6.18, 10.55, 14.72, margin=0.38)
    make_cove_room_ceiling("BedroomA", 6.22, 9.80, 0.12, 4.45, margin=0.40)
    make_cove_room_ceiling("BedroomB", 8.02, 11.30, 10.55, 14.72, margin=0.40)
    make_box("Ceiling_Deck_NorthBath", 6.20, 8.02, 12.45, 14.72, 2.76, 2.90, "milky_plaster", "07_Ceilings_LED_AV", uv_scale=2.0)

    # --- 自带设备：客厅顶部 4K 投影仪 + 4 只嵌入式 Bose 950 吸顶音箱 ---
    # White Ceiling-Mounted 4K Projector above Sofa aimed West at the 110" ALR Screen
    px, py, pz = 14.55, 3.85, 2.66
    make_cylinder("Ceiling_Projector_Mount", (px, py, 2.77), 0.032, 0.14, "matte_ceramic", "07_Ceilings_LED_AV", segments=16)
    make_box("Ceiling_Projector_Body", px - 0.21, px + 0.21, py - 0.19, py + 0.19, pz - 0.07, pz + 0.07, "matte_ceramic", "07_Ceilings_LED_AV", bevel=0.025)
    make_cylinder("Ceiling_Projector_Lens", (px - 0.215, py, pz), 0.045, 0.03, "appliance_black_glass", "07_Ceilings_LED_AV", segments=24, rot_euler=(0, math.pi * 0.5, 0))

    # 4 Flush Architectural Bose 950 Ceiling Speakers surrounding the Cinema Zone
    for idx, (bx, by) in enumerate([(11.15, 2.35), (11.15, 5.35), (15.10, 2.35), (15.10, 5.35)], start=1):
        make_cylinder(f"Ceiling_Bose950_Rim_{idx}", (bx, by, 2.835), 0.115, 0.015, "matte_ceramic", "07_Ceilings_LED_AV", segments=28)
        make_cylinder(f"Ceiling_Bose950_Grille_{idx}", (bx, by, 2.828), 0.095, 0.012, "dark_bronze_frame", "07_Ceilings_LED_AV", segments=28)


# ==============================================================================
# 8. ARCHITECTURAL LIGHTING & CAMERAS FOR BLENDER CYCLES/EEVEE VERIFICATION
# ==============================================================================
def setup_lights_and_cameras():
    # Warm golden-hour river daylight World + Sun
    world = bpy.data.worlds.new("Xiangjiangwan_Daylight")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.94, 0.91, 0.86, 1.0)
        bg.inputs["Strength"].default_value = 0.85

    sun_data = bpy.data.lights.new(name="Sun_RiverGoldenHour", type='SUN')
    sun_data.energy = 3.2
    sun_data.color = (1.0, 0.94, 0.84)
    sun_data.angle = math.radians(4.5)
    sun_obj = bpy.data.objects.new(name="Sun_RiverGoldenHour", object_data=sun_data)
    sun_obj.location = (22.0, -6.0, 16.0)
    sun_obj.rotation_euler = (math.radians(52.0), math.radians(18.0), math.radians(-58.0))
    link_obj(sun_obj, "08_Cameras_Lights")

    # Warm 2700K interior area fills so every room glows naturally in Cycles interior renders
    room_lights = [
        ("Area_Living", (13.10, 3.85, 2.55), 3.6, 160.0),
        ("Area_Dining", (13.15, 8.55, 2.55), 2.8, 120.0),
        ("Area_Crossroads", (7.10, 9.65, 2.55), 1.6, 65.0),
        ("Area_Kitchen", (13.85, 12.25, 2.55), 2.4, 95.0),
        ("Area_Esports", (4.70, 12.65, 2.55), 2.2, 75.0),
        ("Area_Master", (4.10, 2.65, 2.55), 2.8, 110.0),
        ("Area_Closet", (2.30, 5.85, 2.55), 1.8, 60.0),
        ("Area_MasterBath", (1.00, 2.50, 2.55), 1.5, 55.0),
    ]
    for (lname, loc, sz, eng) in room_lights:
        ld = bpy.data.lights.new(name=lname, type='AREA')
        ld.shape = 'SQUARE'
        ld.size = sz
        ld.energy = eng
        ld.color = (1.0, 0.90, 0.76)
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
        "Cam_00_BirdsEye_Cutaway": add_cam("Cam_00_BirdsEye_Cutaway", (10.8, -6.2, 18.8), (8.65, 7.20, 0.6), lens=26.0),
        "Cam_01_Living_110Cinema": add_cam("Cam_01_Living_110Cinema", (15.85, 1.55, 1.52), (10.20, 4.10, 1.25), lens=18.0),
        "Cam_02_Crossroads_Foyer": add_cam("Cam_02_Crossroads_Foyer", (4.15, 9.65, 1.55), (9.50, 9.30, 1.30), lens=17.0),
        "Cam_03_Dining_Fireplace_Glass": add_cam("Cam_03_Dining_Fireplace_Glass", (11.15, 9.80, 1.52), (15.40, 2.60, 1.15), lens=18.0),
        "Cam_04_MasterSuite_OpenCloset": add_cam("Cam_04_MasterSuite_OpenCloset", (2.45, 0.95, 1.52), (4.60, 5.40, 1.15), lens=18.0),
        "Cam_05_Esports_Study": add_cam("Cam_05_Esports_Study", (5.80, 11.05, 1.48), (3.65, 13.80, 1.15), lens=17.0),
    }
    scene.camera = cams["Cam_00_BirdsEye_Cutaway"]
    return cams


# ==============================================================================
# 9. BUILD SCENE, SAVE .BLEND, EXPORT .GLB, AND RENDER VERIFICATION PREVIEWS
# ==============================================================================
print(">>> Building Lucien & 拯 · 乾道湘江湾 232㎡ Full 3D Residence ...")
build_floors()
build_walls_and_windows()
build_camaleonda_sofa()
build_living_110_projection_wall()
build_dining_and_open_kitchen()
build_foyer_and_dual_storage_rooms()
build_esports_study_room()
build_master_suite_and_bedrooms()
build_ceilings_and_av()
CAMS = setup_lights_and_cameras()

mesh_objs = [o for o in bpy.data.objects if o.type == 'MESH']
total_polys = sum(len(o.data.polygons) for o in mesh_objs)
print(f">>> Geometry built: {len(mesh_objs)} mesh objects, {total_polys} polygons.")

# Pack all PBR textures into .blend so the user can open 乾道湘江湾_232平_全屋精细模型.blend directly in Blender!
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
print(f">>> Saved native Blender file: {BLEND_OUT} ({os.path.getsize(BLEND_OUT)//1024} KB)")

# Export WebGL-ready .glb (mesh objects only; lights/cameras omitted so Three.js drives dynamic lighting & cutaway toggle cleanly)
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
    export_jpeg_quality=88,
)
print(f">>> Exported WebGL GLB: {GLB_OUT} ({os.path.getsize(GLB_OUT)//1024} KB)")

# Render 4 native Blender Cycles verification previews (Apple Metal GPU accelerated!)
if "--render-previews" in sys.argv:
    scene.render.engine = 'CYCLES'
    prefs = bpy.context.preferences
    if 'cycles' in prefs.addons:
        cprefs = prefs.addons['cycles'].preferences
        try:
            cprefs.compute_device_type = 'METAL'
            cprefs.get_devices()
            for d in cprefs.devices:
                d.use = True
            scene.cycles.device = 'GPU'
            print(">>> Cycles Apple Metal GPU enabled!")
        except Exception as exc:
            print(f">>> Cycles fallback CPU: {exc}")

    scene.cycles.samples = 48
    scene.cycles.use_denoising = False
    try:
        scene.cycles.use_denoising = True
    except Exception:
        pass
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 960
    scene.render.image_settings.file_format = 'JPEG'
    scene.render.image_settings.quality = 92

    # 1) Cutaway Bird's-Eye Dollhouse Render (hide Ceiling_ collection so full 232㎡ floorplan + soft-matte porcelain shines!)
    COLLECTIONS["07_Ceilings_LED_AV"].hide_render = True
    scene.camera = CAMS["Cam_00_BirdsEye_Cutaway"]
    scene.render.filepath = os.path.join(RENDER_DIR, "blender_00_birdseye_cutaway.jpg")
    bpy.ops.render.render(write_still=True)

    # 2) Interior Renders WITH sculpted no-main-light ceilings, 2700K LED coves, projector & Bose 950 visible!
    COLLECTIONS["07_Ceilings_LED_AV"].hide_render = False
    for cam_key, fname in [
        ("Cam_01_Living_110Cinema", "blender_01_living_cinema.jpg"),
        ("Cam_02_Crossroads_Foyer", "blender_02_crossroads_foyer.jpg"),
        ("Cam_03_Dining_Fireplace_Glass", "blender_03_dining_curved_glass.jpg"),
    ]:
        scene.camera = CAMS[cam_key]
        scene.render.filepath = os.path.join(RENDER_DIR, fname)
        bpy.ops.render.render(write_still=True)

    # Re-save .blend with ceilings visible for normal editing, while setting default viewport camera to Bird's-Eye
    scene.camera = CAMS["Cam_00_BirdsEye_Cutaway"]
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    print(">>> All Blender Cycles verification renders completed!")
