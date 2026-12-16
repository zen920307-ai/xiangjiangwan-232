import * as THREE from './vendor/three/three.module.min.js';
import { GLTFLoader } from './vendor/three/GLTFLoader.js';
import { OrbitControls } from './vendor/three/OrbitControls.js';

// Exact Blender (Z-up: +X East, +Y North, +Z Up) -> glTF/Three.js (Y-up: +X East, +Y Up, -Z North)
const b2t = (xb, yb, zb) => new THREE.Vector3(xb, zb, -yb);
// Reverse Three.js -> Blender XY meters (for room zone detection)
const t2b = (vec3) => ({ x: vec3.x, y: -vec3.z, z: vec3.y });

const EYE_HEIGHT = 1.56;

export const LIGHTING_MOODS = [
  {
    id: 'golden',
    label: '暖阳暮色',
    bg: 0x1C1714,
    ground: 0x171210,
    exposure: 0.94,
    envIntensity: 0.42,
    hemiSky: 0xFFEAD2,
    hemiGround: 0x221914,
    hemiInt: 0.28,
    sunColor: 0xFFE2B8,
    sunIntCutaway: 2.35,
    sunIntInterior: 1.75,
    fillScaleCutaway: 0.65,
    fillScaleInterior: 1.32,
  },
  {
    id: 'night',
    label: '无主灯夜影',
    bg: 0x110E0C,
    ground: 0x0D0A09,
    exposure: 0.98,
    envIntensity: 0.24,
    hemiSky: 0x7A8CA8,
    hemiGround: 0x1A130E,
    hemiInt: 0.16,
    sunColor: 0x8BA4C8,
    sunIntCutaway: 0.42,
    sunIntInterior: 0.24,
    fillScaleCutaway: 1.25,
    fillScaleInterior: 1.82,
  },
  {
    id: 'day',
    label: '自然日光',
    bg: 0x2B241F,
    ground: 0x231D19,
    exposure: 0.96,
    envIntensity: 0.50,
    hemiSky: 0xFFF7EC,
    hemiGround: 0x2F251E,
    hemiInt: 0.36,
    sunColor: 0xFFF1DC,
    sunIntCutaway: 2.45,
    sunIntInterior: 1.85,
    fillScaleCutaway: 0.50,
    fillScaleInterior: 1.10,
  },
];

// Curated Guided Home Walkthrough Waypoints (Blender XY meters + look target XYZ + narrative caption)
export const HOME_WALK_TOUR = [
  {
    pos: [3.68, 9.65],
    look: [7.10, 9.65, 1.48],
    room: '入户玄关',
    note: '推门回家：脚下归家拖鞋与迎宾毯，右侧洞石壁龛香薰、台灯与挂衣区温暖亮起。',
  },
  {
    pos: [5.45, 9.65],
    look: [7.45, 9.55, 1.35],
    room: '1.8m 四斜角十字路口',
    note: '步入 1.8m 四斜切面十字路口：八层水刀奢石古铜罗盘拼花与四面双锥雪花石膏壁灯。',
  },
  {
    pos: [7.10, 9.65],
    look: [13.15, 8.55, 1.25],
    room: '1.8m 四斜角十字路口',
    note: '驻足十字路口中心：右侧为卫生间 A 正北新建封闭储物间，正前方豁然开朗直通餐客厅与湘江暮色。',
  },
  {
    pos: [10.85, 8.85],
    look: [13.45, 8.45, 1.08],
    room: '紫金花圆桌餐厅',
    note: '来到餐厅：1.8m 卡拉卡塔紫金花圆桌烛光摇曳，配 6 把蒸汽热弯胡桃木真皮餐椅与西墙 Panthella 台灯。',
  },
  {
    pos: [12.95, 10.35],
    look: [14.20, 13.10, 1.15],
    room: '开放式岛台西厨',
    note: '转向开放式西厨：紫金花瀑布边岛台、意式双锅炉咖啡角、珐琅铸铁锅与原阳台 B 发光红酒柜。',
  },
  {
    pos: [13.25, 6.25],
    look: [14.80, 3.60, 1.05],
    room: '江景影院大客厅',
    note: '步入 6.9m 江景大客厅：脚下乳白无缝哑光柔光砖温润如丝，野口勇和纸落地灯、Camaleonda 沙发与人字纹羊绒搭毯。',
  },
  {
    pos: [12.85, 3.75],
    look: [10.12, 3.85, 1.42],
    room: '江景影院大客厅',
    note: '回望西墙：110 寸湘江暮色巨幕、360° 洞石悬浮发光背板、3D 胡桃木格栅塔与手冲咖啡香薰茶歇托盘。',
  },
  {
    pos: [12.95, 2.20],
    look: [15.55, 1.25, 1.12],
    room: '东南 90° 大圆弧江景角',
    note: '望向东墙 1.1m 全包边壁炉跳跃火焰与东南 90° 连续大圆弧落地玻璃，窗外湘江暮色灯火璀璨。',
  },
  {
    pos: [7.10, 6.30],
    look: [3.80, 5.80, 1.35],
    room: '走廊与主卧门厅',
    note: '穿过走廊端景画廊，推门步入左下角主卧私密套房。',
  },
  {
    pos: [4.35, 5.45],
    look: [1.50, 6.10, 1.32],
    room: '全敞开茶色玻璃衣帽间',
    note: '北侧 L 型极窄黑古铜茶色玻璃发光衣帽间与主卧全敞开，挂衣、皮包、鞋履与紫金花梳妆台一目了然。',
  },
  {
    pos: [3.15, 3.65],
    look: [4.85, 1.85, 1.02],
    room: '24.2㎡ 主卧套房',
    note: '24.2㎡ 主卧：黑胡桃木宽板地板、洞石格栅背光床头、自然垂坠的人字纹羊绒床尾毯与南窗阅读卧榻。',
  },
  {
    pos: [5.55, 11.35],
    look: [3.75, 13.45, 1.14],
    room: '10.4㎡ 黑胡桃木电竞书房',
    note: '回到左上角电竞书房：49 寸曲面 OLED 带鱼屏配屏幕挂灯、竖屏副屏、海景房水冷主机与羊羔绒阅读角。',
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
    caption: '1:1 设计师级全屋沙盘：公区通铺乳白色无缝哑光柔光砖，全屋配齐设计师灯具、垂坠羊绒毛毯与归家生活小装饰。',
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
    caption: '第一人称沉浸式回家：左下方推摇杆（或键盘 WASD / 轻点地面）自由走遍全屋，单指滑动 360° 环顾四周细节与窗外湘江暮色。',
  },
  {
    id: 'living_closeup',
    label: '客厅毛毯与巨幕细节',
    roomId: 'living',
    cutaway: false,
    pos: [15.35, 2.05, 1.42],
    target: [10.12, 4.10, 1.15],
    fov: 52,
    caption: '近看乳白无缝哑光柔光砖、Camaleonda 沙发垂坠人字纹羊绒毯、手冲咖啡香薰茶歇托盘、野口勇和纸灯与 110 寸巨幕墙。',
  },
  {
    id: 'fireplace',
    label: '壁炉、圆弧窗与江景',
    roomId: 'living',
    cutaway: false,
    pos: [11.55, 3.55, 1.42],
    target: [15.75, 1.38, 1.08],
    fov: 52,
    caption: '东墙 1.1m 全包边壁炉琥珀火焰、东南 90° 大圆弧落地窗外湘江暮色灯火、真实叶片橄榄树、热弯胡桃木躺椅与双设计师灯具。',
  },
  {
    id: 'crossroads',
    label: '玄关拖鞋与十字路口',
    roomId: 'foyer',
    cutaway: false,
    pos: [3.85, 9.65, 1.48],
    target: [8.65, 9.50, 1.24],
    fov: 54,
    caption: '推门归家视角：迎宾毯与双人拖鞋、洞石香薰壁龛、挂衣区大衣托特包，直望 1.8m 四斜切面十字路口奢石拼花与四面壁灯。',
  },
  {
    id: 'dining',
    label: '烛光紫金花圆桌餐厅',
    roomId: 'dining',
    cutaway: false,
    pos: [15.55, 6.85, 1.44],
    target: [12.35, 8.58, 0.98],
    fov: 49,
    caption: '1.8m 紫金花奢石圆桌配齐亚麻餐垫、双黄铜烛台摇曳烛火、醒酒器与高脚杯，西墙餐边柜设 Panthella 黄铜台灯与挂画灯。',
  },
  {
    id: 'kitchen',
    label: '西厨咖啡角与酒柜',
    roomId: 'kitchen',
    cutaway: false,
    pos: [12.70, 9.85, 1.48],
    target: [14.25, 13.30, 1.08],
    fov: 52,
    caption: '5.4m 开放式中西厨：紫金花瀑布边岛台胡桃木砧板、意式双锅炉咖啡机与磨豆机、珐琅铸铁锅及原阳台 B 茶色玻璃红酒柜。',
  },
  {
    id: 'esports',
    label: '电竞书房双屏与阅读角',
    roomId: 'esports',
    cutaway: false,
    pos: [5.76, 11.08, 1.44],
    target: [3.65, 13.45, 1.08],
    fov: 54,
    caption: '10.4㎡ 电竞书房：49 寸曲面屏+屏幕挂灯+竖屏副屏、耳机架、海景房水冷主机，旁设搭着羊绒毯的羊羔绒阅读椅与黄铜阅读灯。',
  },
  {
    id: 'master',
    label: '主卧毛毯与敞开衣帽间',
    roomId: 'master',
    cutaway: false,
    pos: [2.55, 1.05, 1.46],
    target: [4.38, 5.25, 1.08],
    fov: 52,
    caption: '24.2㎡ 主卧垂坠人字纹床尾毯、全身穿衣镜、挂画灯与南窗阅读卧榻，北侧全敞开衣帽间陈列大衣、皮包、鞋履与香薰梳妆台。',
  },
  {
    id: 'master_bath',
    label: '主卫烛光浴缸与毛巾架',
    roomId: 'master_bath',
    cutaway: true,
    pos: [2.70, 4.55, 3.70],
    target: [0.98, 1.85, 0.58],
    fov: 45,
    caption: '8.5㎡ 奢石主卫：镂空浴缸胡桃木托盘摆满卷巾、红酒杯与烛光，配胡桃木浴凳、古铜电热毛巾架垂挂浴巾及双台盆香薰。',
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
  return '走廊过道';
}

export class ArchitecturalModelViewer {
  constructor(stageEl, opts = {}) {
    this.stage = stageEl;
    this.onPresetChange = opts.onPresetChange || (() => {});
    this.onMoodChange = opts.onMoodChange || (() => {});
    this.onWalkModeChange = opts.onWalkModeChange || (() => {});
    this.onWalkLocation = opts.onWalkLocation || (() => {});
    this.onLoadProgress = opts.onLoadProgress || (() => {});
    this.onLoaded = opts.onLoaded || (() => {});

    this.cutaway = true;
    this.autoRotate = false;
    this.loaded = false;
    this.ceilingMeshes = [];
    this.floorMeshes = [];
    this.wallColliderMeshes = [];
    this.activePresetId = 'birdseye';
    this.moodIndex = 0;
    this.anim = null;

    // First-Person Immersive Walkthrough State
    this.walkMode = false;
    this.walkTourActive = false;
    this.walkTourT = 0;
    this.walkYaw = -Math.PI * 0.5; // Facing +X (East into home from entry door!)
    this.walkPitch = -0.03;
    this.walkTargetYaw = this.walkYaw;
    this.walkTargetPitch = this.walkPitch;
    this.joyVec = { x: 0, y: 0 }; // x: strafe (-1..1), y: forward (-1..1)
    this.keyState = {};
    this.walkGlideTarget = null;
    this.walkStepPhase = 0;
    this.lastFrameTime = performance.now();
    this.raycaster = new THREE.Raycaster();

    this._initEngine();
    this._initWalkControls();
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
    const envScene = new THREE.Scene();
    const dome = new THREE.Mesh(
      new THREE.BoxGeometry(40, 24, 40),
      new THREE.MeshBasicMaterial({ color: 0x1A1512, side: THREE.BackSide })
    );
    envScene.add(dome);

    const addPanel = (color, intensity, sx, sy, sz, px, py, pz) => {
      const m = new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(intensity) });
      const mesh = new THREE.Mesh(new THREE.BoxGeometry(sx, sy, sz), m);
      mesh.position.set(px, py, pz);
      envScene.add(mesh);
    };

    addPanel(0xFFE0B5, 4.8, 0.4, 8.5, 16.0, 17.5, 4.5, 0.0);
    addPanel(0xFFD9A8, 4.0, 14.0, 8.0, 0.4, 3.0, 4.2, 17.5);
    addPanel(0xFFF3E2, 1.35, 10.0, 0.3, 10.0, 0.0, 11.2, 0.0);
    addPanel(0xFFB86C, 2.2, 0.4, 3.5, 12.0, -17.0, 2.5, -2.0);
    return envScene;
  }

  _initEngine() {
    const w = Math.max(300, this.stage.clientWidth || 360);
    const h = Math.max(260, this.stage.clientHeight || 390);
    const mood = LIGHTING_MOODS[this.moodIndex];

    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(mood.bg);

    this.camera = new THREE.PerspectiveCamera(this._effectiveFov(38), w / h, 0.06, 120);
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
    this.envRT = pmrem.fromScene(archEnv, 0.035);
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

    // Glowing antique-bronze target ring for Tap-on-Floor Glide Walk!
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
    const pools = [
      [13.00, 3.85, 2.45, 5.2, 11.0, 0xFFD29B],
      [15.05, 6.10, 0.95, 2.4, 4.8, 0xFFB870],  // Noguchi Akari Washi Floor Lantern warm pool!
      [16.05, 1.98, 0.55, 3.4, 4.8, 0xFF9642],  // 3D Fireplace warm hearth glow
      [13.15, 8.55, 2.35, 4.8, 9.5, 0xFFD096],  // Candlelit Round Dining Table
      [7.10, 9.65, 2.25, 4.0, 6.4, 0xFFCA8A],   // 1.8m Four-Bevel Crossroads
      [4.55, 9.65, 2.15, 3.0, 5.2, 0xFFCA8A],   // Welcome Foyer Niche & Slippers
      [14.05, 12.25, 2.42, 4.2, 8.5, 0xFFD5A2], // Open Kitchen Island & Espresso Bar
      [4.45, 12.80, 2.38, 3.6, 6.8, 0xFFC98C],  // Esports Gaming Study
      [4.15, 2.60, 2.42, 4.2, 8.5, 0xFFCE94],   // Master Bedroom Suite
      [2.25, 5.85, 2.35, 3.0, 5.8, 0xFFCA8A],   // Open Walk-in Closet
      [1.00, 2.25, 2.35, 2.8, 5.5, 0xFFD6A4],   // 8.5㎡ Spa Master Bath
    ];
    for (const [xb, yb, zb, baseInt, dist, col] of pools) {
      const pt = new THREE.PointLight(col, baseInt * mood.fillScaleCutaway, dist, 2.0);
      pt.userData.baseIntensity = baseInt;
      pt.position.copy(b2t(xb, yb, zb));
      this.scene.add(pt);
      this.interiorLights.push(pt);
    }

    this.controls = new OrbitControls(this.camera, this.renderer.domElement);
    this.controls.target.copy(b2t(...p0.target));
    this.controls.enableDamping = true;
    this.controls.dampingFactor = 0.07;
    this.controls.rotateSpeed = 0.72;
    this.controls.zoomSpeed = 0.92;
    this.controls.panSpeed = 0.85;
    this.controls.minDistance = 0.45;
    this.controls.maxDistance = 34.0;
    this.controls.maxPolarAngle = Math.PI * 0.92;
    this.controls.update();

    this.controls.addEventListener('start', () => {
      this.anim = null;
      if (this.autoRotate) {
        this.controls.autoRotate = false;
      }
    });

    // Build Tour Catmull-Rom Spline in Three.js coordinates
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

  _initWalkControls() {
    const canvas = this.renderer.domElement;
    let dragging = false;
    let pointerId = null;
    let startX = 0;
    let startY = 0;
    let lastX = 0;
    let lastY = 0;
    let movedDist = 0;

    canvas.addEventListener('pointerdown', (e) => {
      if (!this.walkMode) return;
      dragging = true;
      pointerId = e.pointerId;
      startX = lastX = e.clientX;
      startY = lastY = e.clientY;
      movedDist = 0;
      canvas.setPointerCapture?.(e.pointerId);
    });

    canvas.addEventListener('pointermove', (e) => {
      if (!this.walkMode || !dragging || e.pointerId !== pointerId) return;
      const dx = e.clientX - lastX;
      const dy = e.clientY - lastY;
      lastX = e.clientX;
      lastY = e.clientY;
      movedDist += Math.hypot(dx, dy);

      if (movedDist > 4) {
        this.stopAutoWalkTour();
      }
      const lookSens = 0.0042;
      this.walkTargetYaw += dx * lookSens;
      this.walkTargetPitch = Math.max(-1.15, Math.min(1.05, this.walkTargetPitch + dy * lookSens));
    });

    const onUp = (e) => {
      if (!this.walkMode || !dragging || e.pointerId !== pointerId) return;
      dragging = false;
      canvas.releasePointerCapture?.(e.pointerId);

      // Short tap (< 9px) on the floor -> glide-walk smoothly to that spot!
      if (movedDist < 9 && this.floorMeshes.length) {
        const rect = canvas.getBoundingClientRect();
        const ndc = new THREE.Vector2(
          ((e.clientX - rect.left) / rect.width) * 2 - 1,
          -((e.clientY - rect.top) / rect.height) * 2 + 1
        );
        this.raycaster.setFromCamera(ndc, this.camera);
        const hits = this.raycaster.intersectObjects(this.floorMeshes, false);
        if (hits.length > 0) {
          const pt = hits[0].point;
          this.stopAutoWalkTour();
          this.walkGlideTarget = new THREE.Vector3(pt.x, EYE_HEIGHT, pt.z);
          this.walkMarker.position.set(pt.x, 0.022, pt.z);
          this.walkMarker.visible = true;
        }
      }
    };
    canvas.addEventListener('pointerup', onUp);
    canvas.addEventListener('pointercancel', onUp);

    // Desktop keyboard WASD / Arrows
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

  enterWalkMode(startBlenderXY = [3.68, 9.65], lookBlenderXYZ = [7.10, 9.65, 1.48], autoTour = false) {
    this.anim = null;
    this.walkMode = true;
    this.controls.enabled = false;
    this.setCutaway(false);

    const startPos = b2t(startBlenderXY[0], startBlenderXY[1], EYE_HEIGHT);
    const lookPt = b2t(lookBlenderXYZ[0], lookBlenderXYZ[1], lookBlenderXYZ[2]);
    this.camera.position.copy(startPos);
    this.camera.fov = this._effectiveFov(58);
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
      this.enterWalkMode([3.68, 9.65], [7.10, 9.65, 1.48], true);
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
    // Three.js camera looks down local -Z with YXZ Euler order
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

    // Test X & Z axes independently so the player slides smoothly along walls & beveled corners!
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
    // Keep strictly inside outer 232㎡ apartment envelope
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
              m.envMapIntensity = 1.15;
            }
            if (m.name && (m.name.includes('BlackWalnut') || m.name.includes('Calacatta') || m.name.includes('Nero'))) {
              m.envMapIntensity = 1.25;
            }
          }
        });

        this.scene.add(this.modelRoot);
        this._applyLightingState();
        this.loaded = true;
        this.onLoaded({ meshCount: this._countMeshes() });
        this.controls.update();
        this.renderer.render(this.scene, this.camera);
      },
      (xhr) => {
        if (xhr && xhr.total) {
          this.onLoadProgress(Math.min(99, Math.round((xhr.loaded / xhr.total) * 100)));
        }
      },
      (err) => {
        console.error('Failed to load v3 3D GLB model:', err);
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
      pt.intensity = (pt.userData.baseIntensity || 3.0) * fillScale;
    }
  }

  setCutaway(enabled) {
    if (this.walkMode && enabled) {
      // Exiting interior while walking exits walkMode gracefully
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
      this.renderer.render(this.scene, this.camera);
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
      this.renderer.render(this.scene, this.camera);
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
      living: 'living_closeup',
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
      this.camera.fov = this._effectiveFov(58);
    } else {
      const curPreset = MODEL_CAMERA_PRESETS.find((p) => p.id === this.activePresetId);
      if (curPreset && !this.anim) {
        this.camera.fov = this._effectiveFov(curPreset.fov || 45);
      }
    }
    this.camera.updateProjectionMatrix();
    this.renderer.setSize(w, h);
  }

  _bindResize() {
    window.addEventListener('resize', () => this.resize());
    if (typeof ResizeObserver !== 'undefined') {
      const ro = new ResizeObserver(() => this.resize());
      ro.observe(this.stage);
    }
  }

  _updateWalkFrame(dt) {
    // 1) Auto Guided Welcome-Home Spline Tour
    if (this.walkTourActive) {
      const tourDurationSec = 52.0; // Gentle cinematic 52-second home walk!
      this.walkTourT = Math.min(1.0, this.walkTourT + dt / tourDurationSec);
      const pos = this.tourPosCurve.getPointAt(this.walkTourT);
      const look = this.tourLookCurve.getPointAt(this.walkTourT);
      this.walkStepPhase += dt * 7.2;
      this.camera.position.set(pos.x, EYE_HEIGHT + Math.sin(this.walkStepPhase) * 0.011, pos.z);

      this._orientWalkCameraToward(look, false);
      // Smooth yaw angle wrap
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

    // 2) Smooth Manual Look Damping
    let dyaw = this.walkTargetYaw - this.walkYaw;
    while (dyaw > Math.PI) dyaw -= Math.PI * 2;
    while (dyaw < -Math.PI) dyaw += Math.PI * 2;
    this.walkYaw += dyaw * Math.min(1, dt * 16.0);
    this.walkPitch += (this.walkTargetPitch - this.walkPitch) * Math.min(1, dt * 16.0);
    this.camera.rotation.set(this.walkPitch, this.walkYaw, 0, 'YXZ');

    // 3) Keyboard + Virtual Thumb Joystick Walking
    let fwd = this.joyVec.y;
    let str = this.joyVec.x;
    if (this.keyState['KeyW'] || this.keyState['ArrowUp']) fwd += 1;
    if (this.keyState['KeyS'] || this.keyState['ArrowDown']) fwd -= 1;
    if (this.keyState['KeyD'] || this.keyState['ArrowRight']) str += 1;
    if (this.keyState['KeyA'] || this.keyState['ArrowLeft']) str -= 1;

    const mag = Math.hypot(fwd, str);
    const speed = (this.keyState['ShiftLeft'] || this.keyState['ShiftRight'] ? 3.1 : 1.95);

    if (mag > 0.04) {
      const nf = fwd / Math.max(1, mag);
      const ns = str / Math.max(1, mag);
      // Camera forward horizontal vector (-sin(yaw), 0, -cos(yaw)) & right vector (cos(yaw), 0, -sin(yaw))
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
      // 4) Tap-on-Floor Smooth Glide Walk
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

  _tick(now) {
    requestAnimationFrame(this._tick);
    const dt = Math.min(0.05, Math.max(0.001, (now - this.lastFrameTime) * 0.001));
    this.lastFrameTime = now;

    if (this.walkMode) {
      this._updateWalkFrame(dt);
      this.renderer.render(this.scene, this.camera);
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
    this.renderer.render(this.scene, this.camera);
  }
}
