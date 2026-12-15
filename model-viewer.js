import * as THREE from './vendor/three/three.module.min.js';
import { GLTFLoader } from './vendor/three/GLTFLoader.js';
import { OrbitControls } from './vendor/three/OrbitControls.js';

// Exact Blender (Z-up: +X East, +Y North, +Z Up) -> glTF/Three.js (Y-up: +X East, +Y Up, -Z North)
const b2t = (xb, yb, zb) => new THREE.Vector3(xb, zb, -yb);

export const LIGHTING_MOODS = [
  {
    id: 'golden',
    label: '暖阳暮色',
    bg: 0x1C1714,
    ground: 0x171210,
    exposure: 0.92,
    envIntensity: 0.42,
    hemiSky: 0xFFEAD2,
    hemiGround: 0x221914,
    hemiInt: 0.28,
    sunColor: 0xFFE2B8,
    sunIntCutaway: 2.35,
    sunIntInterior: 1.75,
    fillScaleCutaway: 0.65,
    fillScaleInterior: 1.25,
  },
  {
    id: 'night',
    label: '无主灯夜影',
    bg: 0x120F0D,
    ground: 0x0E0B0A,
    exposure: 0.96,
    envIntensity: 0.24,
    hemiSky: 0x7A8CA8,
    hemiGround: 0x1A130E,
    hemiInt: 0.16,
    sunColor: 0x8BA4C8,
    sunIntCutaway: 0.42,
    sunIntInterior: 0.25,
    fillScaleCutaway: 1.25,
    fillScaleInterior: 1.75,
  },
  {
    id: 'day',
    label: '自然日光',
    bg: 0x2B241F,
    ground: 0x231D19,
    exposure: 0.95,
    envIntensity: 0.50,
    hemiSky: 0xFFF7EC,
    hemiGround: 0x2F251E,
    hemiInt: 0.36,
    sunColor: 0xFFF1DC,
    sunIntCutaway: 2.45,
    sunIntInterior: 1.85,
    fillScaleCutaway: 0.50,
    fillScaleInterior: 1.05,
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
    caption: '1:1 设计师级全屋沙盘：公区通铺乳白色无缝哑光柔光砖（丝绒柔光漫反射），配内嵌黑古铜暗藏踢脚线、燕麦羊毛地毯与北美黑胡桃木。',
  },
  {
    id: 'living_closeup',
    label: '客厅与柔光砖细节',
    roomId: 'living',
    cutaway: false,
    pos: [15.45, 1.95, 1.44],
    target: [10.12, 4.10, 1.18],
    fov: 50,
    caption: '近看乳白无缝哑光柔光砖温润漫反射、意式 Camaleonda 连续曲面拉扣羊羔绒沙发（古铜扣环+羊绒搭毯）及 110 寸湘江暮色巨幕墙。',
  },
  {
    id: 'fireplace',
    label: '壁炉与大圆弧落地窗',
    roomId: 'living',
    cutaway: false,
    pos: [11.45, 3.60, 1.42],
    target: [15.75, 1.42, 1.08],
    fov: 50,
    caption: '东墙 1.1m 全包边无镂空雕塑壁炉柱（黑金花底座+立体琥珀火焰），衔接 90° 东南大圆弧落地窗、热弯胡桃木真皮休闲椅、钓鱼灯与真实叶片橄榄树。',
  },
  {
    id: 'crossroads',
    label: '1.8m 四斜角十字路口',
    roomId: 'foyer',
    cutaway: false,
    pos: [4.22, 9.65, 1.48],
    target: [8.65, 9.50, 1.26],
    fov: 52,
    caption: '入户直达 1.8m×1.8m 四面 45° 斜切十字路口：水刀奢石古铜八角罗盘地面拼花、四面双锥雪花石膏壁灯，右侧为新建封闭储物间。',
  },
  {
    id: 'dining',
    label: '紫金花圆桌餐厅',
    roomId: 'dining',
    cutaway: false,
    pos: [15.65, 6.80, 1.46],
    target: [12.35, 8.60, 1.00],
    fov: 48,
    caption: '1.8m 卡拉卡塔紫金花反斜切薄边圆桌（配完整西餐具与高脚杯）+ 6 把蒸汽热弯弧形扶手胡桃木真皮餐椅 + 西墙浮雕挂画餐边柜。',
  },
  {
    id: 'kitchen',
    label: '开放式岛台西厨',
    roomId: 'kitchen',
    cutaway: false,
    pos: [12.70, 9.85, 1.48],
    target: [14.35, 13.30, 1.08],
    fov: 50,
    caption: '5.4m 开放式中西厨：紫金花瀑布边岛台 + 3 把弧背真皮吧台椅 + 珐琅铸铁锅/高抛古铜龙头 + 阳台 B 茶色玻璃发光红酒柜。',
  },
  {
    id: 'esports',
    label: '黑胡桃木电竞书房',
    roomId: 'esports',
    cutaway: false,
    pos: [5.78, 11.08, 1.44],
    target: [3.65, 13.55, 1.08],
    fov: 52,
    caption: '10.4㎡ 电竞书房：3D 胡桃木吸音格栅嵌入竖向灯带、洞洞板机械键盘墙、49 寸曲面 OLED 带鱼屏、监听音箱与海景房水冷主机。',
  },
  {
    id: 'master',
    label: '主卧与敞开衣帽间',
    roomId: 'master',
    cutaway: false,
    pos: [2.52, 0.95, 1.46],
    target: [4.38, 5.25, 1.10],
    fov: 50,
    caption: '24.2㎡ 主卧与北侧 L 型极窄黑古铜茶色玻璃发光衣帽间全敞开连通：洞石格栅背光床头、悬浮大床、蛇形落地纱帘与天堂鸟绿植。',
  },
  {
    id: 'master_bath',
    label: '8.5㎡ 镂空浴缸主卫',
    roomId: 'master_bath',
    cutaway: true,
    pos: [2.75, 4.65, 3.85],
    target: [0.95, 1.95, 0.58],
    fov: 45,
    caption: '8.5㎡ 奢石主卫：真实内腔薄边椭圆形独立浴缸（含温润水体与胡桃木浴缸架）、落地古铜龙头、下沉式紫金花双台盆与步入式雨淋房。',
  },
  {
    id: 'topdown',
    label: '3D 垂直平面核对',
    roomId: null,
    cutaway: true,
    pos: [8.45, 6.95, 22.8],
    target: [8.45, 7.20, 0.40],
    fov: 36,
    caption: '1:1 垂直正交级 3D 俯视：逐一核对全屋墙体改造、1.8m 十字路口、新建储物间、800 库、全敞开衣帽间与家具真实比例尺。',
  },
];

export class ArchitecturalModelViewer {
  constructor(stageEl, opts = {}) {
    this.stage = stageEl;
    this.onPresetChange = opts.onPresetChange || (() => {});
    this.onMoodChange = opts.onMoodChange || (() => {});
    this.onLoadProgress = opts.onLoadProgress || (() => {});
    this.onLoaded = opts.onLoaded || (() => {});

    this.cutaway = true;
    this.autoRotate = false;
    this.loaded = false;
    this.ceilingMeshes = [];
    this.activePresetId = 'birdseye';
    this.moodIndex = 0;
    this.anim = null;

    this._initEngine();
    this._bindResize();
  }

  _buildDirectionalArchEnv() {
    /**
     * Custom Directional Architectural Studio Environment (Replaces flat white RoomEnvironment!).
     * Dark gallery dome + directional warm golden river window panels on East/South + 2700K cove accents:
     * produces rich contrast, deep crease shadows, and velvety satin reflections on the soft-matte porcelain floor!
     */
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

    // East & South warm golden river daylight panels (raking grazing reflections across the soft-matte tile floor!)
    addPanel(0xFFE0B5, 4.8, 0.4, 8.5, 16.0, 17.5, 4.5, 0.0);
    addPanel(0xFFD9A8, 4.0, 14.0, 8.0, 0.4, 3.0, 4.2, 17.5);
    // Subtle overhead warm-ivory softbox strip (restrained so whites never blow out!)
    addPanel(0xFFF3E2, 1.35, 10.0, 0.3, 10.0, 0.0, 11.2, 0.0);
    // West warm 2700K indirect cove accent
    addPanel(0xFFB86C, 2.2, 0.4, 3.5, 12.0, -17.0, 2.5, -2.0);

    return envScene;
  }

  _initEngine() {
    const w = Math.max(300, this.stage.clientWidth || 360);
    const h = Math.max(260, this.stage.clientHeight || 360);
    const mood = LIGHTING_MOODS[this.moodIndex];

    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(mood.bg);

    this.camera = new THREE.PerspectiveCamera(this._effectiveFov(38), w / h, 0.08, 120);
    const p0 = MODEL_CAMERA_PRESETS[0];
    this.camera.position.copy(b2t(...p0.pos));

    this.renderer = new THREE.WebGLRenderer({
      antialias: true,
      powerPreference: 'high-performance',
    });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.setSize(w, h);
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    // Prefer Blender 4.5 AgXToneMapping (prevents highlight desaturation & chalkiness!) with ACESFilmic fallback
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

    // Deep gallery dark architectural presentation plinth plane (receives exterior sun shadow cleanly)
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

    // Restrained high-contrast hemisphere fill (dark espresso ground bounce prevents chalky shadow wash!)
    this.hemiLight = new THREE.HemisphereLight(mood.hemiSky, mood.hemiGround, mood.hemiInt);
    this.scene.add(this.hemiLight);

    // Low-angle raking golden-hour river sun casting crisp soft architectural shadows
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

    // Physically decaying 2700K warm architectural pools (decay = 2.0 inverse-square!)
    this.interiorLights = [];
    const pools = [
      [13.00, 3.85, 2.45, 5.2, 11.0, 0xFFD29B], // Living Cinema Cove
      [16.05, 1.98, 0.55, 3.2, 4.5, 0xFF9642],  // 3D Fireplace warm amber hearth glow
      [13.15, 8.55, 2.45, 4.6, 9.5, 0xFFD29B],  // Round Table Dining Cove
      [7.10, 9.65, 2.25, 3.8, 6.2, 0xFFCA8A],   // 1.8m Four-Bevel Crossroads 4 Alabaster Sconces
      [4.55, 9.65, 2.25, 2.4, 5.0, 0xFFCA8A],   // Boutique Foyer Niche & Halo Mirror
      [14.05, 12.25, 2.42, 4.0, 8.5, 0xFFD5A2], // Open Kitchen Waterfall Island
      [4.45, 12.80, 2.38, 3.4, 6.8, 0xFFC98C],  // Esports Gaming Study
      [4.15, 2.60, 2.42, 4.0, 8.5, 0xFFCE94],   // Master Bedroom Suite
      [2.25, 5.85, 2.35, 2.8, 5.8, 0xFFCA8A],   // Open Smoked-Glass Walk-in Closet
      [1.00, 2.25, 2.35, 2.6, 5.5, 0xFFD6A4],   // 8.5㎡ Master Bathroom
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

    this._tick = this._tick.bind(this);
    requestAnimationFrame(this._tick);
  }

  loadModel(url = './assets/xiangjiangwan_232.glb') {
    const loader = new GLTFLoader();
    const maxAniso = Math.min(16, this.renderer.capabilities.getMaxAnisotropy());

    loader.load(
      url,
      (gltf) => {
        this.modelRoot = gltf.scene;
        this.ceilingMeshes = [];

        this.modelRoot.traverse((node) => {
          if (!node.isMesh) return;
          const isCeiling = node.name.startsWith('Ceiling_');
          const isAO = node.name.startsWith('AO_');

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
            if (m.transparent) {
              m.depthWrite = false;
              m.side = THREE.DoubleSide;
              if (m.name && m.name.includes('ContactShadowAO')) {
                m.polygonOffset = true;
                m.polygonOffsetFactor = -1;
              }
            }
            // Enhance silky grazing reflection on the milky-white soft-matte porcelain floor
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
        console.error('Failed to load v2 3D GLB model:', err);
        this.onLoadProgress(-1);
      }
    );
  }

  _effectiveFov(baseFov) {
    const aspect = (this.stage.clientWidth || 360) / Math.max(1, this.stage.clientHeight || 390);
    if (aspect < 1.25) {
      // Preserve full horizontal framing on narrow mobile portrait screens!
      const rad = THREE.MathUtils.degToRad(baseFov);
      const targetAspect = 1.42;
      const adjusted = 2 * Math.atan(Math.tan(rad * 0.5) * (targetAspect / Math.max(0.72, aspect)));
      return Math.min(68, THREE.MathUtils.radToDeg(adjusted));
    }
    return baseFov;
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
    this.autoRotate = Boolean(enabled);
    this.controls.autoRotate = this.autoRotate;
    this.controls.autoRotateSpeed = 0.85;
  }

  goToPreset(presetId, durationMs = 780) {
    const preset = MODEL_CAMERA_PRESETS.find((p) => p.id === presetId) || MODEL_CAMERA_PRESETS[0];
    this.activePresetId = preset.id;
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
    const curPreset = MODEL_CAMERA_PRESETS.find((p) => p.id === this.activePresetId);
    if (curPreset && !this.anim) {
      this.camera.fov = this._effectiveFov(curPreset.fov || 45);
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

  _tick(now) {
    requestAnimationFrame(this._tick);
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
