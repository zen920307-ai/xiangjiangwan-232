import * as THREE from './vendor/three/three.module.min.js';
import { GLTFLoader } from './vendor/three/GLTFLoader.js';
import { OrbitControls } from './vendor/three/OrbitControls.js';

// Exact Blender (Z-up: +X East, +Y North, +Z Up) -> glTF/Three.js (Y-up: +X East, +Y Up, -Z North)
const b2t = (xb, yb, zb) => new THREE.Vector3(xb, zb, -yb);
const t2b = (vec3) => ({ x: vec3.x, y: -vec3.z, z: vec3.y });

const EYE_HEIGHT = 1.56;

export const LIGHTING_MOODS = [
  {
    id: 'golden',
    label: '暖阳暮色',
    bg: 0x1A1512,
    ground: 0x15110E,
    exposure: 0.94,
    bloomStrength: 0.26,
    envIntensity: 0.44,
    hemiSky: 0xFFEAD2,
    hemiGround: 0x221914,
    hemiInt: 0.26,
    sunColor: 0xFFE2B8,
    sunIntCutaway: 2.35,
    sunIntInterior: 1.72,
    fillScaleCutaway: 0.65,
    fillScaleInterior: 1.32,
    screenBoost: 1.0,
  },
  {
    id: 'cinema',
    label: '巨幕观影',
    bg: 0x0E0C0B,
    ground: 0x0A0807,
    exposure: 0.92,
    bloomStrength: 0.36,
    envIntensity: 0.20,
    hemiSky: 0x6E809E,
    hemiGround: 0x16100C,
    hemiInt: 0.13,
    sunColor: 0x7E96BC,
    sunIntCutaway: 0.28,
    sunIntInterior: 0.16,
    fillScaleCutaway: 0.95,
    fillScaleInterior: 0.82,
    screenBoost: 1.65,
  },
  {
    id: 'night',
    label: '微醺夜影',
    bg: 0x110E0C,
    ground: 0x0D0A09,
    exposure: 0.97,
    bloomStrength: 0.34,
    envIntensity: 0.25,
    hemiSky: 0x7A8CA8,
    hemiGround: 0x1A130E,
    hemiInt: 0.15,
    sunColor: 0x8BA4C8,
    sunIntCutaway: 0.40,
    sunIntInterior: 0.22,
    fillScaleCutaway: 1.28,
    fillScaleInterior: 1.80,
    screenBoost: 1.25,
  },
  {
    id: 'day',
    label: '通透日光',
    bg: 0x2A231E,
    ground: 0x221C18,
    exposure: 0.96,
    bloomStrength: 0.18,
    envIntensity: 0.52,
    hemiSky: 0xFFF7EC,
    hemiGround: 0x2F251E,
    hemiInt: 0.36,
    sunColor: 0xFFF1DC,
    sunIntCutaway: 2.45,
    sunIntInterior: 1.88,
    fillScaleCutaway: 0.52,
    fillScaleInterior: 1.12,
    screenBoost: 0.9,
  },
];

export const HOME_WALK_TOUR = [
  {
    pos: [3.48, 9.65],
    look: [5.60, 9.85, 1.38],
    room: '入户玄关',
    note: '推门回家：左手墙面智能中控全面屏已点亮「回家模式」，挂衣区羊绒大衣、脚下双人拖鞋与洞石香薰壁龛温暖相迎。',
  },
  {
    pos: [5.45, 9.65],
    look: [7.45, 9.55, 1.55],
    room: '1.8m 四斜角十字路口',
    note: '步入 1.8m 四斜切面十字路口：脚下八层水刀奢石罗盘拼花，头顶圆弧八角穹顶灯槽与四面雪花石膏壁灯交相辉映。',
  },
  {
    pos: [7.10, 9.65],
    look: [13.15, 8.55, 1.65],
    room: '1.8m 四斜角十字路口',
    note: '望向公区：右侧为新建封闭储物间，正前方餐厅双层同心圆弧穹顶灯槽与客餐厅流线圆弧导光岛梁层层展开。',
  },
  {
    pos: [10.85, 8.85],
    look: [13.35, 8.48, 1.35],
    room: '紫金花圆桌餐厅',
    note: '来到餐厅：1.8m 卡拉卡塔紫金花圆桌烛光摇曳，头顶双层同心大圆弧内凹灯槽柔和洗亮顶部，毫无主灯压迫感。',
  },
  {
    pos: [12.95, 10.35],
    look: [14.20, 13.10, 1.25],
    room: '开放式岛台西厨',
    note: '转向开放式西厨：圆弧鹅颈灯槽吊顶嵌入黑金蜂窝防眩磁吸轨道灯，下方为意式咖啡角、电力轨道插座与茶色玻璃红酒柜。',
  },
  {
    pos: [13.35, 6.45],
    look: [13.15, 3.60, 1.85],
    room: '江景影院大客厅',
    note: '步入 6.9m 大客厅：抬头可见 R680 大圆弧鹅颈跌级灯槽、流线圆弧悬浮导光梁、8 格黑金防眩磁吸格栅灯与可调偏光折叠射灯。',
  },
  {
    pos: [12.85, 3.75],
    look: [10.12, 3.85, 1.42],
    room: '江景影院大客厅',
    note: '回望西墙：110 寸湘江暮色巨幕、360° 洞石发光背板、3D 胡桃木格栅塔，脚下乳白无缝哑光柔光砖泛着丝绒柔光。',
  },
  {
    pos: [12.95, 2.20],
    look: [15.55, 1.25, 1.18],
    room: '东南 90° 大圆弧江景角',
    note: '东墙 1.1m 全包边壁炉火光呼吸闪烁，东南 90° 连续大圆弧落地玻璃与顶部圆弧窗帘盒灯带完美呼应，窗外湘江远山灯火璀璨。',
  },
  {
    pos: [7.10, 6.30],
    look: [3.80, 5.80, 1.35],
    room: '走廊画廊与地脚夜灯',
    note: '穿过走廊磁吸洗墙画廊，墙角内嵌极简感应地脚夜灯与门口黄铜滚花拨杆开关细节满满。',
  },
  {
    pos: [4.35, 5.45],
    look: [1.50, 6.10, 1.38],
    room: '全敞开茶色玻璃衣帽间',
    note: '北侧 L 型茶色玻璃发光衣帽间顶部同样采用圆弧内角悬浮灯槽与无边框深防眩射灯，挂衣、皮包与梳妆台一览无余。',
  },
  {
    pos: [3.15, 3.65],
    look: [4.85, 1.85, 1.15],
    room: '24.2㎡ 主卧套房',
    note: '24.2㎡ 主卧：圆弧鹅颈灯槽吊顶、自然垂坠人字纹羊绒床尾毯，床头配备全屋智能中控屏与黄铜拨杆双控开关。',
  },
  {
    pos: [5.55, 11.35],
    look: [3.75, 13.45, 1.18],
    room: '10.4㎡ 黑胡桃木电竞书房',
    note: '回到电竞书房：圆弧灯槽顶下，49 寸曲面屏+屏幕挂灯+竖屏副屏、桌面电力轨道插座与海景房水冷主机氛围拉满。',
  },
];

export const MODEL_CAMERA_PRESETS = [
  {
    id: 'birdseye',
    label: '全局高精沙盘',
    roomId: null,
    cutaway: true,
    pos: [11.0, -7.2, 19.2],
    target: [8.45, 7.05, 0.45],
    fov: 38,
    caption: '1:1 极致质感全屋沙盘：乳白无缝哑光柔光砖、设计师灯具、垂坠羊绒毯与全屋 16 处智能中控/黄铜拨杆面板全部精确建模。',
  },
  {
    id: 'walk_home',
    label: '🚶 推门回家漫步',
    roomId: 'foyer',
    cutaway: false,
    walkStart: true,
    pos: [3.48, 9.65, EYE_HEIGHT],
    target: [7.10, 9.62, 1.24],
    fov: 60,
    caption: '第一人称沉浸回家：推摇杆或轻点地面自由走动，走到墙边轻点任意「智能中控屏 / 黄铜开关 / 壁炉」可直接控灯切换全屋场景！',
  },
  {
    id: 'ceiling_art',
    label: '✨ 圆弧吊顶与无主灯',
    roomId: 'living',
    cutaway: false,
    pos: [14.78, 1.55, 1.38],
    target: [12.05, 6.95, 2.58],
    fov: 58,
    caption: '仰视客餐厅大圆弧鹅颈跌级悬浮吊顶、餐厅双层同心大圆弧鹅颈穹顶，以及内嵌 8 格黑金蜂窝防眩磁吸格栅灯、可调折叠偏光射灯与无边框深防眩小山丘射灯。',
  },
  {
    id: 'smart_switch',
    label: '🎛️ 智能面板与黄铜开关',
    roomId: 'foyer',
    cutaway: false,
    pos: [4.26, 9.76, 1.36],
    target: [3.82, 10.48, 1.33],
    fov: 40,
    caption: '微距细看入户墙面并排联装：左侧拉丝黑古铜智能中控全面屏+四联钢琴场景键，右侧黄铜滚花三联拨杆开关，旁侧紧邻洞石发光壁龛；直接点击面板即可切换全屋灯光场景！',
  },
  {
    id: 'living_closeup',
    label: '客厅毛毯与巨幕细节',
    roomId: 'living',
    cutaway: false,
    pos: [15.16, 2.16, 1.32],
    target: [11.75, 4.05, 0.96],
    fov: 58,
    caption: '近看乳白无缝哑光柔光砖丝绒漫反射、Camaleonda 沙发与脚踏垂坠人字纹羊绒毯、洞石茶歇香薰托盘、R680 圆弧悬浮灯槽柔光与 110 寸巨幕墙。',
  },
  {
    id: 'fireplace',
    label: '壁炉、圆弧窗与江景',
    roomId: 'living',
    cutaway: false,
    pos: [11.55, 3.55, 1.42],
    target: [15.75, 1.38, 1.12],
    fov: 52,
    caption: '东墙 1.1m 全包边壁炉动态呼吸火光、东南 90° 大圆弧落地窗与顶部圆弧窗帘盒洗墙灯带，窗外湘江远山暮色璀璨。',
  },
  {
    id: 'crossroads',
    label: '玄关与四斜角十字路口',
    roomId: 'foyer',
    cutaway: false,
    pos: [3.85, 9.65, 1.48],
    target: [8.65, 9.50, 1.32],
    fov: 54,
    caption: '入户归家视角：大衣挂钩、双人拖鞋、感应地脚夜灯，直望 1.8m 四斜切面十字路口水刀奢石拼花、四面壁灯与圆弧八角穹顶。',
  },
  {
    id: 'dining',
    label: '双层圆弧顶与烛光餐厅',
    roomId: 'dining',
    cutaway: false,
    pos: [15.55, 6.85, 1.44],
    target: [12.35, 8.58, 1.18],
    fov: 50,
    caption: '1.8m 紫金花奢石圆桌双烛台摇曳烛火，上方双层同心圆弧穹顶灯槽温润包裹，西墙餐边柜配电力轨道插座、Panthella 台灯与洗画灯。',
  },
  {
    id: 'kitchen',
    label: '西厨轨道插座与酒柜',
    roomId: 'kitchen',
    cutaway: false,
    pos: [12.70, 9.85, 1.48],
    target: [14.15, 13.30, 1.16],
    fov: 52,
    caption: '5.4m 开放式西厨：圆弧灯槽顶+黑金磁吸格栅射灯、台面黑古铜电力轨道插座（带金色通电光环）、意式咖啡机与茶色玻璃红酒柜。',
  },
  {
    id: 'esports',
    label: '电竞房双屏与轨道插座',
    roomId: 'esports',
    cutaway: false,
    pos: [5.76, 11.08, 1.44],
    target: [3.65, 13.45, 1.12],
    fov: 54,
    caption: '10.4㎡ 电竞书房：圆弧灯槽顶、门口智能中控屏、桌面黑古铜电力轨道插座、49 寸曲面屏+屏幕挂灯+竖屏副屏与水冷主机。',
  },
  {
    id: 'master',
    label: '主卧床头双控与衣帽间',
    roomId: 'master',
    cutaway: false,
    pos: [2.55, 1.05, 1.46],
    target: [4.38, 5.25, 1.15],
    fov: 52,
    caption: '24.2㎡ 主卧大圆弧鹅颈灯槽吊顶、床头智能面板与黄铜滚花拨杆双控开关、垂坠人字纹床尾毯及北侧全敞开发光衣帽间。',
  },
  {
    id: 'master_bath',
    label: '主卫烛光浴缸与毛巾架',
    roomId: 'master_bath',
    cutaway: true,
    pos: [2.70, 4.55, 3.70],
    target: [0.98, 1.85, 0.58],
    fov: 45,
    caption: '8.5㎡ 奢石主卫：镂空浴缸木托盘摆满卷巾红酒烛光、电热毛巾架垂挂浴巾、门口配拉丝黑古铜三联黄铜拨杆开关与感应夜灯。',
  },
];

function detectRoomName(bx, by) {
  if (bx < 2.02 && by < 4.96) return '8.5㎡ 奢石主卫';
  if (bx < 4.70 && by >= 4.95 && by <= 6.95) return '全敞开步入式衣帽间';
  if (bx <= 6.20 && by <= 6.95) return '24.2㎡ 主卧套房';
  if (bx <= 6.20 && by >= 6.95 && by <= 8.75) return '800 家政储物库';
  if (bx < 6.05 && by > 8.75 && by < 10.55) return '入户玄关';
  if (bx <= 6.20 && by >= 10.55) return '10.4㎡ 黑胡桃木电竞书房';
  if (bx >= 6.05 && bx <= 8.15 && by >= 8.60 && by <= 10.70) return '1.8m 四斜切面十字路口';
  if (bx >= 6.20 && bx <= 8.00 && by > 12.40) return '北侧公卫';
  if (bx >= 8.00 && bx <= 11.30 && by >= 10.55) return '北向次卧 B';
  if (bx >= 8.00 && bx <= 9.80 && by >= 7.35 && by <= 8.75) return '新建封闭储物间';
  if (bx >= 8.00 && bx <= 9.80 && by >= 4.45 && by < 7.35) return '次卫 A';
  if (bx >= 6.20 && bx <= 9.80 && by < 4.45) return '南向次卧 A';
  if (bx > 11.30 && by >= 10.55) return '5.4m 开放式岛台西厨';
  if (bx >= 9.80 && by >= 6.80 && by < 10.55) return '紫金花圆桌餐厅';
  if (bx >= 9.80 && by < 6.80) return '6.9m 江景影院大客厅';
  return '走廊画廊';
}

// Custom High-Craft Warm 2700K Optical Bloom & Micro-Contrast Filmic Post-Processing Shaders
const FULLSCREEN_VERT = `
  varying vec2 vUv;
  void main() {
    vUv = uv;
    gl_Position = vec4(position.xy, 0.0, 1.0);
  }
`;

const BLOOM_EXTRACT_FRAG = `
  uniform sampler2D tDiffuse;
  varying vec2 vUv;
  void main() {
    vec3 c = texture2D(tDiffuse, vUv).rgb;
    float lum = dot(c, vec3(0.2126, 0.7152, 0.0722));
    // Soft knee highlight extraction: only glowing 2700K coves, downlights, flames & OLED screens bloom!
    float knee = smoothstep(0.82, 1.85, lum);
    gl_FragColor = vec4(c * knee, 1.0);
  }
`;

const GAUSS_BLUR_FRAG = `
  uniform sampler2D tDiffuse;
  uniform vec2 uDir;
  varying vec2 vUv;
  void main() {
    vec3 sum = texture2D(tDiffuse, vUv).rgb * 0.227027;
    vec2 off1 = uDir * 1.384615;
    vec2 off2 = uDir * 3.230769;
    sum += texture2D(tDiffuse, vUv + off1).rgb * 0.316216;
    sum += texture2D(tDiffuse, vUv - off1).rgb * 0.316216;
    sum += texture2D(tDiffuse, vUv + off2).rgb * 0.070270;
    sum += texture2D(tDiffuse, vUv - off2).rgb * 0.070270;
    gl_FragColor = vec4(sum, 1.0);
  }
`;

const COMPOSITE_FRAG = `
  uniform sampler2D tScene;
  uniform sampler2D tBloom;
  uniform vec2 uTexel;
  uniform float uBloomStrength;
  uniform float uExposure;
  varying vec2 vUv;

  // Filmic ACES/AgX-like curve preserving warm highlight saturation without chalky clipping
  vec3 filmicTone(vec3 x) {
    x *= uExposure;
    vec3 a = x * (x + 0.0245786) - 0.000090537;
    vec3 b = x * (0.983729 * x + 0.4329510) + 0.238081;
    return clamp(a / b, 0.0, 1.0);
  }

  void main() {
    vec3 center = texture2D(tScene, vUv).rgb;
    // Tactile micro-contrast unsharp detail (makes walnut grain, bouclé yarn & soft-matte tile pop!)
    vec3 nbr = 0.25 * (
      texture2D(tScene, vUv + vec2(uTexel.x, 0.0)).rgb +
      texture2D(tScene, vUv - vec2(uTexel.x, 0.0)).rgb +
      texture2D(tScene, vUv + vec2(0.0, uTexel.y)).rgb +
      texture2D(tScene, vUv - vec2(0.0, uTexel.y)).rgb
    );
    vec3 crisp = max(vec3(0.0), center + (center - nbr) * 0.22);

    // Add warm 2700K optical bloom halo
    vec3 bloom = texture2D(tBloom, vUv).rgb * vec3(1.04, 0.96, 0.88);
    vec3 hdr = crisp + bloom * uBloomStrength;

    vec3 mapped = filmicTone(hdr);
    // Subtle architectural gallery lens vignette (7%)
    float d = length(vUv - 0.5);
    mapped *= (1.0 - 0.11 * smoothstep(0.28, 0.78, d));

    // Linear -> sRGB output encoding
    vec3 srgb = pow(mapped, vec3(1.0 / 2.2));
    gl_FragColor = vec4(srgb, 1.0);
  }
`;

export class ArchitecturalModelViewer {
  constructor(stageEl, opts = {}) {
    this.stage = stageEl;
    this.onPresetChange = opts.onPresetChange || (() => {});
    this.onMoodChange = opts.onMoodChange || (() => {});
    this.onWalkModeChange = opts.onWalkModeChange || (() => {});
    this.onWalkLocation = opts.onWalkLocation || (() => {});
    this.onSmartInteract = opts.onSmartInteract || (() => {});
    this.onLoadProgress = opts.onLoadProgress || (() => {});
    this.onLoaded = opts.onLoaded || (() => {});

    this.cutaway = true;
    this.autoRotate = false;
    this.loaded = false;
    this.ceilingMeshes = [];
    this.floorMeshes = [];
    this.wallColliderMeshes = [];
    this.interactiveMeshes = [];
    this.flameMaterials = [];
    this.screenMaterial = null;
    this.fireplaceBoost = 1.0;

    this.activePresetId = 'birdseye';
    this.moodIndex = 0;
    this.anim = null;

    this.walkMode = false;
    this.walkTourActive = false;
    this.walkTourT = 0;
    this.walkYaw = -Math.PI * 0.5;
    this.walkPitch = -0.05;
    this.walkTargetYaw = this.walkYaw;
    this.walkTargetPitch = this.walkPitch;
    this.joyVec = { x: 0, y: 0 };
    this.keyState = {};
    this.walkGlideTarget = null;
    this.walkStepPhase = 0;
    this.lastFrameTime = performance.now();
    this.raycaster = new THREE.Raycaster();
    this.postReady = false;

    this._initEngine();
    this._initPostProcessing();
    this._initPointerAndWalkControls();
    this._bindResize();
  }

  _effectiveFov(baseFov) {
    const aspect = (this.stage.clientWidth || 360) / Math.max(1, this.stage.clientHeight || 390);
    if (aspect < 1.25) {
      const rad = THREE.MathUtils.degToRad(baseFov);
      const targetAspect = this.walkMode ? 1.18 : 1.42;
      const adjusted = 2 * Math.atan(Math.tan(rad * 0.5) * (targetAspect / Math.max(0.72, aspect)));
      return Math.min(74, THREE.MathUtils.radToDeg(adjusted));
    }
    return baseFov;
  }

  _buildDirectionalArchEnv() {
    /**
     * Multi-Layered 360° Interior Architectural Light-Probe Studio:
     * Gives brushed brass toggles, dark-bronze smart panel bezels, smoked glass, Calacatta Viola marble,
     * and the 35° satin soft-matte porcelain floor rich, lifelike multi-bar specular reflections!
     */
    const envScene = new THREE.Scene();
    const dome = new THREE.Mesh(
      new THREE.BoxGeometry(40, 24, 40),
      new THREE.MeshBasicMaterial({ color: 0x181310, side: THREE.BackSide })
    );
    envScene.add(dome);

    const addPanel = (color, intensity, sx, sy, sz, px, py, pz) => {
      const m = new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(intensity) });
      const mesh = new THREE.Mesh(new THREE.BoxGeometry(sx, sy, sz), m);
      mesh.position.set(px, py, pz);
      envScene.add(mesh);
    };

    // Segmented East & South river window light bays (creates realistic window-mullion reflection bands on floor & marble!)
    for (let i = -2; i <= 2; i++) {
      addPanel(0xFFE1B8, 5.2, 0.35, 8.2, 2.4, 17.6, 4.2, i * 3.4);
    }
    for (let i = -1; i <= 1; i++) {
      addPanel(0xFFD9A8, 4.2, 3.6, 7.8, 0.35, 2.5 + i * 4.5, 4.0, 17.6);
    }
    // Overhead warm 2700K curved cove strips (reflects silky linear highlight bands across soft-matte porcelain & walnut!)
    addPanel(0xFFCC92, 3.4, 12.0, 0.25, 0.55, 0.0, 11.0, -5.5);
    addPanel(0xFFCC92, 3.4, 12.0, 0.25, 0.55, 0.0, 11.0, 5.5);
    addPanel(0xFFF3E2, 1.15, 8.0, 0.25, 8.0, 0.0, 11.4, 0.0);
    // Warm floor bounce & West 2700K wall-wash strip
    addPanel(0x423328, 1.0, 24.0, 0.3, 24.0, 0.0, -10.5, 0.0);
    addPanel(0xFFB86C, 2.5, 0.35, 3.2, 11.0, -17.2, 2.4, -1.5);

    return envScene;
  }

  _initEngine() {
    const w = Math.max(300, this.stage.clientWidth || 360);
    const h = Math.max(260, this.stage.clientHeight || 390);
    const mood = LIGHTING_MOODS[this.moodIndex];

    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(mood.bg);

    this.camera = new THREE.PerspectiveCamera(this._effectiveFov(38), w / h, 0.05, 120);
    this.camera.rotation.order = 'YXZ';
    const p0 = MODEL_CAMERA_PRESETS[0];
    this.camera.position.copy(b2t(...p0.pos));

    this.renderer = new THREE.WebGLRenderer({
      antialias: true,
      powerPreference: 'high-performance',
    });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.setSize(w, h);
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.renderer.toneMapping = THREE.AgXToneMapping || THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = mood.exposure;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.renderer.domElement.className = 'model3d-canvas';
    this.stage.prepend(this.renderer.domElement);

    const pmrem = new THREE.PMREMGenerator(this.renderer);
    const archEnv = this._buildDirectionalArchEnv();
    this.envRT = pmrem.fromScene(archEnv, 0.032);
    this.scene.environment = this.envRT.texture;
    if ('environmentIntensity' in this.scene) {
      this.scene.environmentIntensity = mood.envIntensity;
    }
    pmrem.dispose();

    const groundGeo = new THREE.PlaneGeometry(56, 56);
    this.groundMat = new THREE.MeshStandardMaterial({
      color: mood.ground,
      roughness: 0.92,
      metalness: 0.05,
    });
    const ground = new THREE.Mesh(groundGeo, this.groundMat);
    ground.rotation.x = -Math.PI / 2;
    ground.position.set(8.35, -0.165, -7.35);
    ground.receiveShadow = true;
    this.scene.add(ground);

    const ringGeo = new THREE.RingGeometry(0.14, 0.21, 32);
    ringGeo.rotateX(-Math.PI / 2);
    this.walkMarker = new THREE.Mesh(
      ringGeo,
      new THREE.MeshBasicMaterial({ color: 0xE8B982, transparent: true, opacity: 0.88, side: THREE.DoubleSide })
    );
    this.walkMarker.visible = false;
    this.scene.add(this.walkMarker);

    this.hemiLight = new THREE.HemisphereLight(mood.hemiSky, mood.hemiGround, mood.hemiInt);
    this.scene.add(this.hemiLight);

    this.sunLight = new THREE.DirectionalLight(mood.sunColor, mood.sunIntCutaway);
    this.sunLight.position.copy(b2t(25.0, -7.5, 13.5));
    this.sunLight.target.position.copy(b2t(8.4, 7.2, 0.5));
    this.sunLight.castShadow = true;
    this.sunLight.shadow.mapSize.set(2048, 2048);
    this.sunLight.shadow.camera.near = 2;
    this.sunLight.shadow.camera.far = 52;
    this.sunLight.shadow.camera.left = -12.5;
    this.sunLight.shadow.camera.right = 12.5;
    this.sunLight.shadow.camera.top = 12.5;
    this.sunLight.shadow.camera.bottom = -12.5;
    this.sunLight.shadow.bias = -0.00028;
    this.sunLight.shadow.normalBias = 0.016;
    this.scene.add(this.sunLight);
    this.scene.add(this.sunLight.target);

    this.interiorLights = [];
    this.fireplaceLight = null;
    const pools = [
      [13.05, 3.85, 1.98, 4.6, 13.5, 0xFFD29B, 'cove'],
      [15.05, 6.10, 0.95, 2.5, 4.8, 0xFFB870, 'lamp'],
      [16.05, 1.98, 0.55, 3.6, 5.0, 0xFF943D, 'fire'],
      [13.15, 8.58, 1.98, 4.4, 11.5, 0xFFD096, 'cove'],
      [7.10, 9.65, 2.05, 3.8, 6.8, 0xFFCA8A, 'cove'],
      [4.55, 9.65, 2.02, 3.0, 5.6, 0xFFCA8A, 'cove'],
      [3.78, 10.18, 1.68, 1.6, 2.4, 0xFFD8A6, 'cove'],
      [14.05, 12.25, 2.05, 3.9, 9.2, 0xFFD5A2, 'cove'],
      [4.45, 12.80, 2.05, 3.4, 7.2, 0xFFC98C, 'cove'],
      [4.15, 2.60, 2.02, 3.9, 9.5, 0xFFCE94, 'cove'],
      [2.25, 5.85, 2.08, 2.8, 6.2, 0xFFCA8A, 'cove'],
      [1.00, 2.25, 2.08, 2.6, 5.8, 0xFFD6A4, 'cove'],
    ];
    for (const [xb, yb, zb, baseInt, dist, col, role] of pools) {
      const pt = new THREE.PointLight(col, baseInt * mood.fillScaleCutaway, dist, 2.0);
      pt.userData.baseIntensity = baseInt;
      pt.userData.role = role;
      pt.position.copy(b2t(xb, yb, zb));
      this.scene.add(pt);
      this.interiorLights.push(pt);
      if (role === 'fire') this.fireplaceLight = pt;
    }

    this.controls = new OrbitControls(this.camera, this.renderer.domElement);
    this.controls.target.copy(b2t(...p0.target));
    this.controls.enableDamping = true;
    this.controls.dampingFactor = 0.07;
    this.controls.rotateSpeed = 0.72;
    this.controls.zoomSpeed = 0.92;
    this.controls.panSpeed = 0.85;
    this.controls.minDistance = 0.30;
    this.controls.maxDistance = 34.0;
    this.controls.maxPolarAngle = Math.PI * 0.94;
    this.controls.update();

    this.controls.addEventListener('start', () => {
      this.anim = null;
      if (this.autoRotate) {
        this.controls.autoRotate = false;
      }
    });

    this.tourPosCurve = new THREE.CatmullRomCurve3(
      HOME_WALK_TOUR.map((w) => b2t(w.pos[0], w.pos[1], EYE_HEIGHT)),
      false,
      'catmullrom',
      0.35
    );
    this.tourLookCurve = new THREE.CatmullRomCurve3(
      HOME_WALK_TOUR.map((w) => b2t(w.look[0], w.look[1], w.look[2])),
      false,
      'catmullrom',
      0.35
    );

    this._tick = this._tick.bind(this);
    requestAnimationFrame(this._tick);
  }

  _initPostProcessing() {
    try {
      const dpr = this.renderer.getPixelRatio();
      const pw = Math.max(256, Math.round((this.stage.clientWidth || 360) * dpr));
      const ph = Math.max(256, Math.round((this.stage.clientHeight || 390) * dpr));
      const bw = Math.max(128, Math.round(pw * 0.36));
      const bh = Math.max(128, Math.round(ph * 0.36));

      this.sceneRT = new THREE.WebGLRenderTarget(pw, ph, {
        type: THREE.HalfFloatType,
        samples: 4,
        depthBuffer: true,
      });
      this.bloomRTA = new THREE.WebGLRenderTarget(bw, bh, {
        type: THREE.HalfFloatType,
        depthBuffer: false,
      });
      this.bloomRTB = new THREE.WebGLRenderTarget(bw, bh, {
        type: THREE.HalfFloatType,
        depthBuffer: false,
      });

      this.postCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
      this.postGeo = new THREE.PlaneGeometry(2, 2);

      this.extractMat = new THREE.ShaderMaterial({
        uniforms: { tDiffuse: { value: null } },
        vertexShader: FULLSCREEN_VERT,
        fragmentShader: BLOOM_EXTRACT_FRAG,
        depthTest: false,
        depthWrite: false,
      });
      this.blurMat = new THREE.ShaderMaterial({
        uniforms: {
          tDiffuse: { value: null },
          uDir: { value: new THREE.Vector2(1 / bw, 0) },
        },
        vertexShader: FULLSCREEN_VERT,
        fragmentShader: GAUSS_BLUR_FRAG,
        depthTest: false,
        depthWrite: false,
      });
      this.compositeMat = new THREE.ShaderMaterial({
        uniforms: {
          tScene: { value: this.sceneRT.texture },
          tBloom: { value: this.bloomRTA.texture },
          uTexel: { value: new THREE.Vector2(1 / pw, 1 / ph) },
          uBloomStrength: { value: LIGHTING_MOODS[this.moodIndex].bloomStrength },
          uExposure: { value: LIGHTING_MOODS[this.moodIndex].exposure },
        },
        vertexShader: FULLSCREEN_VERT,
        fragmentShader: COMPOSITE_FRAG,
        depthTest: false,
        depthWrite: false,
      });

      this.postQuad = new THREE.Mesh(this.postGeo, this.extractMat);
      this.postScene = new THREE.Scene();
      this.postScene.add(this.postQuad);
      this.postReady = true;
    } catch (e) {
      console.warn('Post-processing fallback to direct AgX render:', e);
      this.postReady = false;
    }
  }

  _renderFrame() {
    if (!this.postReady) {
      this.renderer.render(this.scene, this.camera);
      return;
    }
    const prevTone = this.renderer.toneMapping;
    const prevSpace = this.renderer.outputColorSpace;

    // 1) Render linear HDR scene into 4x MSAA HalfFloat FBO
    this.renderer.toneMapping = THREE.NoToneMapping;
    this.renderer.outputColorSpace = THREE.LinearSRGBColorSpace;
    this.renderer.setRenderTarget(this.sceneRT);
    this.renderer.render(this.scene, this.camera);

    // 2) Extract 2700K emissive highlights -> bloomRTA
    this.postQuad.material = this.extractMat;
    this.extractMat.uniforms.tDiffuse.value = this.sceneRT.texture;
    this.renderer.setRenderTarget(this.bloomRTA);
    this.renderer.render(this.postScene, this.postCam);

    // 3) Separable 2-pass wide Gaussian optical bloom (H -> B, V -> A)
    const bw = this.bloomRTA.width;
    const bh = this.bloomRTA.height;
    this.postQuad.material = this.blurMat;
    this.blurMat.uniforms.tDiffuse.value = this.bloomRTA.texture;
    this.blurMat.uniforms.uDir.value.set(1.35 / bw, 0.0);
    this.renderer.setRenderTarget(this.bloomRTB);
    this.renderer.render(this.postScene, this.postCam);

    this.blurMat.uniforms.tDiffuse.value = this.bloomRTB.texture;
    this.blurMat.uniforms.uDir.value.set(0.0, 1.35 / bh);
    this.renderer.setRenderTarget(this.bloomRTA);
    this.renderer.render(this.postScene, this.postCam);

    // 4) Tactile micro-contrast + warm bloom + filmic tone map + vignette to canvas!
    this.postQuad.material = this.compositeMat;
    this.compositeMat.uniforms.tScene.value = this.sceneRT.texture;
    this.compositeMat.uniforms.tBloom.value = this.bloomRTA.texture;
    this.renderer.setRenderTarget(null);
    this.renderer.render(this.postScene, this.postCam);

    this.renderer.toneMapping = prevTone;
    this.renderer.outputColorSpace = prevSpace;
  }

  _initPointerAndWalkControls() {
    const canvas = this.renderer.domElement;
    let dragging = false;
    let pointerId = null;
    let lastX = 0;
    let lastY = 0;
    let movedDist = 0;

    canvas.addEventListener('pointerdown', (e) => {
      dragging = true;
      pointerId = e.pointerId;
      lastX = e.clientX;
      lastY = e.clientY;
      movedDist = 0;
      if (this.walkMode) {
        canvas.setPointerCapture?.(e.pointerId);
      }
    });

    canvas.addEventListener('pointermove', (e) => {
      if (!dragging || e.pointerId !== pointerId) return;
      const dx = e.clientX - lastX;
      const dy = e.clientY - lastY;
      lastX = e.clientX;
      lastY = e.clientY;
      movedDist += Math.hypot(dx, dy);

      if (!this.walkMode) return;
      if (movedDist > 4) {
        this.stopAutoWalkTour();
      }
      const lookSens = 0.0042;
      this.walkTargetYaw += dx * lookSens;
      this.walkTargetPitch = Math.max(-1.18, Math.min(1.12, this.walkTargetPitch + dy * lookSens));
    });

    const onUp = (e) => {
      if (!dragging || e.pointerId !== pointerId) return;
      dragging = false;
      if (this.walkMode) {
        canvas.releasePointerCapture?.(e.pointerId);
      }

      // Short tap (< 9px) -> check interactive Smart Wall Switches, Fireplace, or Floor Glide!
      if (movedDist < 9) {
        const rect = canvas.getBoundingClientRect();
        const ndc = new THREE.Vector2(
          ((e.clientX - rect.left) / rect.width) * 2 - 1,
          -((e.clientY - rect.top) / rect.height) * 2 + 1
        );
        this.raycaster.setFromCamera(ndc, this.camera);
        this.raycaster.far = 30.0;

        // 1) Interactive Smart Home Switches, Fireplace & Cinema Screen!
        if (this.interactiveMeshes.length) {
          const ihits = this.raycaster.intersectObjects(this.interactiveMeshes, false);
          if (ihits.length > 0 && ihits[0].distance < 8.5) {
            const nm = ihits[0].object.name || '';
            if (nm.startsWith('Switch_') || nm.startsWith('PowerTrack_')) {
              const mood = this.cycleLightingMood();
              this.onSmartInteract(`🎛️ 已触控墙面智能面板：全屋灯光切换至「${mood.label}」`);
              return;
            }
            if (nm.startsWith('Fireplace_')) {
              this.fireplaceBoost = this.fireplaceBoost > 1.3 ? 0.65 : 1.75;
              this.onSmartInteract(this.fireplaceBoost > 1.3 ? '🔥 壁炉已调至温暖满焰模式' : '🕯️ 壁炉已调至静谧微火模式');
              return;
            }
            if (nm.startsWith('TVWall_110Screen')) {
              // Jump straight to Cinema mood!
              while (this.getCurrentMood().id !== 'cinema') {
                this.cycleLightingMood();
              }
              this.onSmartInteract('🎬 已开启 110 寸巨幕影院沉浸观影场景');
              return;
            }
          }
        }

        // 2) In Walkthrough Mode: Tap on Floor -> Glide Walk smoothly to that spot!
        if (this.walkMode && this.floorMeshes.length) {
          const hits = this.raycaster.intersectObjects(this.floorMeshes, false);
          if (hits.length > 0) {
            const pt = hits[0].point;
            this.stopAutoWalkTour();
            this.walkGlideTarget = new THREE.Vector3(pt.x, EYE_HEIGHT, pt.z);
            this.walkMarker.position.set(pt.x, 0.022, pt.z);
            this.walkMarker.visible = true;
          }
        }
      }
    };
    canvas.addEventListener('pointerup', onUp);
    canvas.addEventListener('pointercancel', onUp);

    window.addEventListener('keydown', (e) => {
      if (!this.walkMode) return;
      const tag = document.activeElement?.tagName;
      if (tag === 'INPUT' || tag === 'TEXTAREA') return;
      const k = e.code;
      if (['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'ShiftLeft', 'ShiftRight'].includes(k)) {
        this.keyState[k] = true;
        this.stopAutoWalkTour();
        this.walkGlideTarget = null;
        this.walkMarker.visible = false;
        if (k.startsWith('Arrow')) e.preventDefault();
      }
    });
    window.addEventListener('keyup', (e) => {
      this.keyState[e.code] = false;
    });
  }

  setJoystickInput(jx, jy) {
    this.joyVec.x = jx;
    this.joyVec.y = jy;
    if (Math.hypot(jx, jy) > 0.06) {
      this.stopAutoWalkTour();
      this.walkGlideTarget = null;
      this.walkMarker.visible = false;
    }
  }

  enterWalkMode(startBlenderXY = [3.48, 9.65], lookBlenderXYZ = [7.10, 9.62, 1.24], autoTour = false) {
    this.anim = null;
    this.walkMode = true;
    this.controls.enabled = false;
    this.setCutaway(false);

    const startPos = b2t(startBlenderXY[0], startBlenderXY[1], EYE_HEIGHT);
    const lookPt = b2t(lookBlenderXYZ[0], lookBlenderXYZ[1], lookBlenderXYZ[2]);
    this.camera.position.copy(startPos);
    this.camera.fov = this._effectiveFov(60);
    this.camera.updateProjectionMatrix();

    this._orientWalkCameraToward(lookPt, true);
    this.walkGlideTarget = null;
    this.walkMarker.visible = false;

    if (autoTour) {
      this.startAutoWalkTour();
    } else {
      this.stopAutoWalkTour();
    }
    this.onWalkModeChange(true, this.walkTourActive);
    this._emitWalkRoom();
  }

  exitWalkMode(toPresetId = 'birdseye') {
    if (!this.walkMode) return;
    this.stopAutoWalkTour();
    this.walkMode = false;
    this.walkGlideTarget = null;
    this.walkMarker.visible = false;
    this.joyVec = { x: 0, y: 0 };
    this.controls.enabled = true;
    this.onWalkModeChange(false, false);
    if (toPresetId) {
      this.goToPreset(toPresetId, 750);
    }
  }

  startAutoWalkTour() {
    if (!this.walkMode) {
      this.enterWalkMode([3.48, 9.65], [7.10, 9.62, 1.24], true);
      return;
    }
    this.walkTourActive = true;
    this.walkTourT = 0.0;
    this.walkGlideTarget = null;
    this.walkMarker.visible = false;
    this.onWalkModeChange(true, true);
  }

  stopAutoWalkTour() {
    if (this.walkTourActive) {
      this.walkTourActive = false;
      this.onWalkModeChange(this.walkMode, false);
    }
  }

  _orientWalkCameraToward(targetVec3, instant = false) {
    const dir = new THREE.Vector3().subVectors(targetVec3, this.camera.position).normalize();
    const yaw = Math.atan2(-dir.x, -dir.z);
    const pitch = Math.asin(Math.max(-0.95, Math.min(0.95, dir.y)));
    this.walkTargetYaw = yaw;
    this.walkTargetPitch = pitch;
    if (instant) {
      this.walkYaw = yaw;
      this.walkPitch = pitch;
      this.camera.rotation.set(pitch, yaw, 0, 'YXZ');
    }
  }

  _emitWalkRoom(customNote = null) {
    const b = t2b(this.camera.position);
    const room = detectRoomName(b.x, b.y);
    this.onWalkLocation({ room, note: customNote, bx: b.x, by: b.y });
  }

  _tryMoveWalk(deltaVec) {
    if (deltaVec.lengthSq() < 1e-8) return false;
    const cur = this.camera.position;
    const personalR = 0.36;

    let moved = false;
    for (const axis of ['x', 'z']) {
      const stepVal = deltaVec[axis];
      if (Math.abs(stepVal) < 1e-5) continue;
      const dir = new THREE.Vector3(axis === 'x' ? Math.sign(stepVal) : 0, 0, axis === 'z' ? Math.sign(stepVal) : 0);
      const origin = new THREE.Vector3(cur.x, 1.05, cur.z);
      this.raycaster.set(origin, dir);
      this.raycaster.far = Math.abs(stepVal) + personalR;
      const hits = this.wallColliderMeshes.length ? this.raycaster.intersectObjects(this.wallColliderMeshes, false) : [];
      if (hits.length === 0) {
        cur[axis] += stepVal;
        moved = true;
      }
    }
    cur.x = Math.max(0.28, Math.min(16.42, cur.x));
    cur.z = Math.max(-14.48, Math.min(-0.28, cur.z));
    return moved;
  }

  loadModel(url = './assets/xiangjiangwan_232.glb') {
    const loader = new GLTFLoader();
    const maxAniso = Math.min(16, this.renderer.capabilities.getMaxAnisotropy());

    loader.load(
      url,
      (gltf) => {
        this.modelRoot = gltf.scene;
        this.ceilingMeshes = [];
        this.floorMeshes = [];
        this.wallColliderMeshes = [];
        this.interactiveMeshes = [];
        this.flameMaterials = [];

        this.modelRoot.traverse((node) => {
          if (!node.isMesh) return;
          const nm = node.name || '';
          const isCeiling = nm.startsWith('Ceiling_');
          const isVista = nm.startsWith('Ceiling_Vista_');
          const isAO = nm.startsWith('AO_');

          if (nm.startsWith('Floor_') || nm.startsWith('Inlay_') || nm.includes('Rug_')) {
            this.floorMeshes.push(node);
          }
          if (
            nm.startsWith('Switch_') ||
            nm.startsWith('PowerTrack_') ||
            nm.startsWith('Fireplace_') ||
            nm.startsWith('TVWall_110Screen')
          ) {
            this.interactiveMeshes.push(node);
          }
          if (
            nm.startsWith('Wall_') ||
            nm.startsWith('Win_') ||
            nm.startsWith('CurvedSE_Glass') ||
            nm.startsWith('Fireplace_') ||
            nm.startsWith('Closet_NorthCarcass') ||
            nm.startsWith('Kitchen_TallWalnut') ||
            nm.startsWith('Kitchen_WestBaseCab') ||
            nm.startsWith('Kitchen_Island_Core')
          ) {
            this.wallColliderMeshes.push(node);
          }

          if (isCeiling) {
            this.ceilingMeshes.push(node);
            node.castShadow = false;
            node.receiveShadow = false;
          } else if (isAO) {
            node.castShadow = false;
            node.receiveShadow = false;
            node.renderOrder = 1;
          } else {
            const isTrans = node.material && node.material.transparent;
            node.castShadow = !isTrans;
            node.receiveShadow = true;
          }

          const mats = Array.isArray(node.material) ? node.material : [node.material];
          for (const m of mats) {
            if (!m) continue;
            for (const key of ['map', 'roughnessMap', 'normalMap', 'metalnessMap', 'emissiveMap']) {
              if (m[key]) {
                m[key].anisotropy = maxAniso;
                m[key].needsUpdate = true;
              }
            }
            if (isVista) {
              m.side = THREE.DoubleSide;
              m.fog = false;
            }
            if (m.transparent) {
              m.depthWrite = false;
              m.side = THREE.DoubleSide;
              if (m.name && m.name.includes('ContactShadowAO')) {
                m.polygonOffset = true;
                m.polygonOffsetFactor = -1;
              }
            }
            if (m.name && m.name.includes('SoftMattePorcelain')) {
              m.envMapIntensity = 1.22;
            }
            if (m.name && (m.name.includes('BlackWalnut') || m.name.includes('Calacatta') || m.name.includes('Nero'))) {
              m.envMapIntensity = 1.30;
            }
            if (m.name && (m.name.includes('Bronze') || m.name.includes('SmartHomeOLED'))) {
              m.envMapIntensity = 1.45;
            }
            if (m.name && (m.name.includes('FireplaceFlame') || m.name.includes('CandleFlame'))) {
              if (!this.flameMaterials.includes(m)) {
                m.userData.baseEmissive = m.emissiveIntensity || 8.0;
                this.flameMaterials.push(m);
              }
            }
            if (m.name && m.name.includes('110Inch_ALR')) {
              this.screenMaterial = m;
              if (!m.userData.baseEmissive) m.userData.baseEmissive = m.emissiveIntensity || 0.72;
            }
          }
        });

        this.scene.add(this.modelRoot);
        this._applyLightingState();
        this.loaded = true;
        this.onLoaded({ meshCount: this._countMeshes() });
        this.controls.update();
        this._renderFrame();
      },
      (xhr) => {
        if (xhr && xhr.total) {
          this.onLoadProgress(Math.min(99, Math.round((xhr.loaded / xhr.total) * 100)));
        }
      },
      (err) => {
        console.error('Failed to load v4 3D GLB model:', err);
        this.onLoadProgress(-1);
      }
    );
  }

  _countMeshes() {
    let n = 0;
    if (this.modelRoot) {
      this.modelRoot.traverse((o) => {
        if (o.isMesh) n++;
      });
    }
    return n;
  }

  _applyLightingState() {
    const mood = LIGHTING_MOODS[this.moodIndex];
    for (const m of this.ceilingMeshes) {
      m.visible = !this.cutaway;
    }
    this.scene.background.setHex(mood.bg);
    this.groundMat.color.setHex(mood.ground);
    this.renderer.toneMappingExposure = mood.exposure;
    if (this.compositeMat) {
      this.compositeMat.uniforms.uExposure.value = mood.exposure;
      this.compositeMat.uniforms.uBloomStrength.value = mood.bloomStrength;
    }
    if ('environmentIntensity' in this.scene) {
      this.scene.environmentIntensity = mood.envIntensity;
    }
    this.hemiLight.color.setHex(mood.hemiSky);
    this.hemiLight.groundColor.setHex(mood.hemiGround);
    this.hemiLight.intensity = mood.hemiInt;
    this.sunLight.color.setHex(mood.sunColor);
    this.sunLight.intensity = this.cutaway ? mood.sunIntCutaway : mood.sunIntInterior;

    const fillScale = this.cutaway ? mood.fillScaleCutaway : mood.fillScaleInterior;
    for (const pt of this.interiorLights) {
      const boost = pt.userData.role === 'fire' ? this.fireplaceBoost : 1.0;
      pt.intensity = (pt.userData.baseIntensity || 3.0) * fillScale * boost;
    }
    if (this.screenMaterial) {
      this.screenMaterial.emissiveIntensity = (this.screenMaterial.userData.baseEmissive || 0.72) * (mood.screenBoost || 1.0);
    }
  }

  setCutaway(enabled) {
    if (this.walkMode && enabled) {
      this.exitWalkMode('birdseye');
      return;
    }
    this.cutaway = Boolean(enabled);
    this._applyLightingState();
  }

  cycleLightingMood() {
    this.moodIndex = (this.moodIndex + 1) % LIGHTING_MOODS.length;
    this._applyLightingState();
    const mood = LIGHTING_MOODS[this.moodIndex];
    this.onMoodChange(mood);
    return mood;
  }

  getCurrentMood() {
    return LIGHTING_MOODS[this.moodIndex];
  }

  setAutoRotate(enabled) {
    if (this.walkMode) return;
    this.autoRotate = Boolean(enabled);
    this.controls.autoRotate = this.autoRotate;
    this.controls.autoRotateSpeed = 0.85;
  }

  goToPreset(presetId, durationMs = 780) {
    const preset = MODEL_CAMERA_PRESETS.find((p) => p.id === presetId) || MODEL_CAMERA_PRESETS[0];
    this.activePresetId = preset.id;

    if (preset.walkStart) {
      this.enterWalkMode([preset.pos[0], preset.pos[1]], preset.target, false);
      this.onPresetChange(preset);
      this._renderFrame();
      return preset;
    }

    if (this.walkMode) {
      this.stopAutoWalkTour();
      this.walkMode = false;
      this.walkGlideTarget = null;
      this.walkMarker.visible = false;
      this.controls.enabled = true;
      this.onWalkModeChange(false, false);
    }

    this.setCutaway(preset.cutaway);

    const endPos = b2t(...preset.pos);
    const endTarget = b2t(...preset.target);
    const endFov = this._effectiveFov(preset.fov || 45);

    if (!durationMs || durationMs <= 0) {
      this.anim = null;
      this.camera.position.copy(endPos);
      this.controls.target.copy(endTarget);
      this.camera.fov = endFov;
      this.camera.updateProjectionMatrix();
      this.controls.update();
      this.onPresetChange(preset);
      this._renderFrame();
      return preset;
    }

    this.anim = {
      t0: performance.now(),
      dur: durationMs,
      startPos: this.camera.position.clone(),
      endPos,
      startTarget: this.controls.target.clone(),
      endTarget,
      startFov: this.camera.fov,
      endFov,
    };
    this.onPresetChange(preset);
    return preset;
  }

  goToRoomId(roomId) {
    const map = {
      foyer: 'crossroads',
      storage_800: 'crossroads',
      living: 'ceiling_art',
      dining: 'dining',
      kitchen: 'kitchen',
      esports: 'esports',
      master: 'master',
      master_bath: 'master_bath',
      bedroom_a: 'birdseye',
      bedroom_b: 'birdseye',
      bath_a: 'crossroads',
    };
    return this.goToPreset(map[roomId] || 'birdseye');
  }

  resize() {
    if (!this.stage || !this.renderer) return;
    const w = Math.max(260, this.stage.clientWidth);
    const h = Math.max(240, this.stage.clientHeight);
    this.camera.aspect = w / h;
    if (this.walkMode) {
      this.camera.fov = this._effectiveFov(60);
    } else {
      const curPreset = MODEL_CAMERA_PRESETS.find((p) => p.id === this.activePresetId);
      if (curPreset && !this.anim) {
        this.camera.fov = this._effectiveFov(curPreset.fov || 45);
      }
    }
    this.camera.updateProjectionMatrix();
    this.renderer.setSize(w, h);

    if (this.postReady) {
      const dpr = this.renderer.getPixelRatio();
      const pw = Math.max(256, Math.round(w * dpr));
      const ph = Math.max(256, Math.round(h * dpr));
      const bw = Math.max(128, Math.round(pw * 0.36));
      const bh = Math.max(128, Math.round(ph * 0.36));
      this.sceneRT.setSize(pw, ph);
      this.bloomRTA.setSize(bw, bh);
      this.bloomRTB.setSize(bw, bh);
      this.compositeMat.uniforms.uTexel.value.set(1 / pw, 1 / ph);
    }
  }

  _bindResize() {
    window.addEventListener('resize', () => this.resize());
    if (typeof ResizeObserver !== 'undefined') {
      const ro = new ResizeObserver(() => this.resize());
      ro.observe(this.stage);
    }
  }

  _updateWalkFrame(dt) {
    if (this.walkTourActive) {
      const tourDurationSec = 54.0;
      this.walkTourT = Math.min(1.0, this.walkTourT + dt / tourDurationSec);
      const pos = this.tourPosCurve.getPointAt(this.walkTourT);
      const look = this.tourLookCurve.getPointAt(this.walkTourT);
      this.walkStepPhase += dt * 7.2;
      this.camera.position.set(pos.x, EYE_HEIGHT + Math.sin(this.walkStepPhase) * 0.011, pos.z);

      this._orientWalkCameraToward(look, false);
      let dyaw = this.walkTargetYaw - this.walkYaw;
      while (dyaw > Math.PI) dyaw -= Math.PI * 2;
      while (dyaw < -Math.PI) dyaw += Math.PI * 2;
      this.walkYaw += dyaw * Math.min(1, dt * 4.5);
      this.walkPitch += (this.walkTargetPitch - this.walkPitch) * Math.min(1, dt * 4.5);
      this.camera.rotation.set(this.walkPitch, this.walkYaw, 0, 'YXZ');

      const segIdx = Math.min(HOME_WALK_TOUR.length - 1, Math.floor(this.walkTourT * HOME_WALK_TOUR.length));
      this._emitWalkRoom(HOME_WALK_TOUR[segIdx].note);

      if (this.walkTourT >= 1.0) {
        this.stopAutoWalkTour();
      }
      return;
    }

    let dyaw = this.walkTargetYaw - this.walkYaw;
    while (dyaw > Math.PI) dyaw -= Math.PI * 2;
    while (dyaw < -Math.PI) dyaw += Math.PI * 2;
    this.walkYaw += dyaw * Math.min(1, dt * 16.0);
    this.walkPitch += (this.walkTargetPitch - this.walkPitch) * Math.min(1, dt * 16.0);
    this.camera.rotation.set(this.walkPitch, this.walkYaw, 0, 'YXZ');

    let fwd = this.joyVec.y;
    let str = this.joyVec.x;
    if (this.keyState['KeyW'] || this.keyState['ArrowUp']) fwd += 1;
    if (this.keyState['KeyS'] || this.keyState['ArrowDown']) fwd -= 1;
    if (this.keyState['KeyD'] || this.keyState['ArrowRight']) str += 1;
    if (this.keyState['KeyA'] || this.keyState['ArrowLeft']) str -= 1;

    const mag = Math.hypot(fwd, str);
    const speed = this.keyState['ShiftLeft'] || this.keyState['ShiftRight'] ? 3.1 : 1.95;

    if (mag > 0.04) {
      const nf = fwd / Math.max(1, mag);
      const ns = str / Math.max(1, mag);
      const fx = -Math.sin(this.walkYaw);
      const fz = -Math.cos(this.walkYaw);
      const rx = Math.cos(this.walkYaw);
      const rz = -Math.sin(this.walkYaw);

      const moveDelta = new THREE.Vector3((fx * nf + rx * ns) * speed * dt, 0, (fz * nf + rz * ns) * speed * dt);
      if (this._tryMoveWalk(moveDelta)) {
        this.walkStepPhase += dt * 8.5 * Math.min(1, mag);
        this.camera.position.y = EYE_HEIGHT + Math.sin(this.walkStepPhase) * 0.012;
        this._emitWalkRoom();
      }
    } else if (this.walkGlideTarget) {
      const toTgt = new THREE.Vector3(
        this.walkGlideTarget.x - this.camera.position.x,
        0,
        this.walkGlideTarget.z - this.camera.position.z
      );
      const dist = toTgt.length();
      this.walkMarker.scale.setScalar(0.9 + 0.15 * Math.sin(performance.now() * 0.008));
      if (dist < 0.08) {
        this.walkGlideTarget = null;
        this.walkMarker.visible = false;
        this._emitWalkRoom();
      } else {
        const step = Math.min(dist, 2.25 * dt);
        toTgt.normalize().multiplyScalar(step);
        if (!this._tryMoveWalk(toTgt)) {
          this.walkGlideTarget = null;
          this.walkMarker.visible = false;
        } else {
          this.walkStepPhase += dt * 8.0;
          this.camera.position.y = EYE_HEIGHT + Math.sin(this.walkStepPhase) * 0.010;
          this._emitWalkRoom();
        }
      }
    } else {
      this.camera.position.y += (EYE_HEIGHT - this.camera.position.y) * Math.min(1, dt * 8.0);
    }
  }

  _updateLivingFlames(now) {
    const t = now * 0.001;
    // Organic warm breathing flicker for 3D fireplace hearth & candle flames
    const flicker = 1.0 + 0.10 * Math.sin(t * 4.3) + 0.06 * Math.sin(t * 9.7 + 1.2);
    if (this.fireplaceLight) {
      const mood = LIGHTING_MOODS[this.moodIndex];
      const fillScale = this.cutaway ? mood.fillScaleCutaway : mood.fillScaleInterior;
      this.fireplaceLight.intensity =
        (this.fireplaceLight.userData.baseIntensity || 3.6) * fillScale * this.fireplaceBoost * flicker;
    }
    for (const fm of this.flameMaterials) {
      fm.emissiveIntensity = (fm.userData.baseEmissive || 8.0) * this.fireplaceBoost * flicker;
    }
  }

  _tick(now) {
    requestAnimationFrame(this._tick);
    const dt = Math.min(0.05, Math.max(0.001, (now - this.lastFrameTime) * 0.001));
    this.lastFrameTime = now;

    this._updateLivingFlames(now);

    if (this.walkMode) {
      this._updateWalkFrame(dt);
      this._renderFrame();
      return;
    }

    if (this.anim) {
      const u = Math.min(1, (now - this.anim.t0) / this.anim.dur);
      const e = u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
      this.camera.position.lerpVectors(this.anim.startPos, this.anim.endPos, e);
      this.controls.target.lerpVectors(this.anim.startTarget, this.anim.endTarget, e);
      this.camera.fov = this.anim.startFov + (this.anim.endFov - this.anim.startFov) * e;
      this.camera.updateProjectionMatrix();
      if (u >= 1) this.anim = null;
    }
    this.controls.update();
    this._renderFrame();
  }
}
