import * as THREE from './vendor/three/three.module.min.js';
import { GLTFLoader } from './vendor/three/GLTFLoader.js';
import { OrbitControls } from './vendor/three/OrbitControls.js';
import { RoomEnvironment } from './vendor/three/RoomEnvironment.js';

// Exact Blender (Z-up: +X East, +Y North, +Z Up) -> glTF/Three.js (Y-up: +X East, +Y Up, -Z North) mapping
const b2t = (xb, yb, zb) => new THREE.Vector3(xb, zb, -yb);

export const MODEL_CAMERA_PRESETS = [
  {
    id: 'birdseye',
    label: '全局鸟瞰沙盘',
    roomId: null,
    cutaway: true,
    pos: [11.0, -7.4, 19.6],
    target: [8.45, 7.05, 0.45],
    fov: 38,
    caption: '1:1 毫米级全屋开顶鸟瞰：公区通铺乳白色无缝哑光柔光砖，卧室通铺北美黑胡桃木地板，空间结构与平面图严丝合缝。',
  },
  {
    id: 'topdown',
    label: '3D 俯视平面',
    roomId: null,
    cutaway: true,
    pos: [8.45, 6.95, 22.8],
    target: [8.45, 7.25, 0.40],
    fov: 36,
    caption: '正交级 3D 垂直俯视：清晰核对 1.8m 四斜切面十字路口、卫生间 A 正北新建储物间、东南大圆弧落地窗及各房动线。',
  },
  {
    id: 'crossroads',
    label: '1.8m 四斜角十字路口',
    roomId: 'foyer',
    cutaway: false,
    pos: [4.25, 9.65, 1.52],
    target: [8.60, 9.52, 1.32],
    fov: 54,
    caption: '入户直达 1.8m×1.8m 四面 45° 斜切十字路口：八角星钻奢石古铜地面拼花、四面雪花石膏壁灯，右侧为新建储物间。',
  },
  {
    id: 'living',
    label: '江景 110 寸大客厅',
    roomId: 'living',
    cutaway: false,
    pos: [15.55, 2.05, 1.48],
    target: [10.10, 4.15, 1.24],
    fov: 52,
    caption: '6.9m 阔景影院客厅：乳白无缝哑光柔光砖丝绒漫反射，西墙 110 寸悬浮巨幕 + 两侧 3D 半圆胡桃木格栅塔，无茶几开阔格局。',
  },
  {
    id: 'fireplace',
    label: '壁炉与大圆弧落地窗',
    roomId: 'living',
    cutaway: false,
    pos: [11.35, 3.65, 1.46],
    target: [15.85, 1.45, 1.18],
    fov: 52,
    caption: '东墙 1.1m 全包边无镂空壁炉柱体（黑金花奢石底座+3D火焰），过了壁炉衔接 90° 东南大圆弧落地玻璃、Camaleonda 沙发与橄榄树。',
  },
  {
    id: 'dining',
    label: '紫金花圆桌餐厅',
    roomId: 'dining',
    cutaway: false,
    pos: [15.65, 6.75, 1.50],
    target: [12.30, 8.65, 1.05],
    fov: 50,
    caption: '1.8m 卡拉卡塔紫金花奢石圆桌 + 胡桃木干邑真皮餐椅，顶部环形无主灯暗藏灯带，西墙平齐延伸并设胡桃木餐边柜。',
  },
  {
    id: 'kitchen',
    label: '开放式岛台西厨',
    roomId: 'kitchen',
    cutaway: false,
    pos: [12.65, 9.75, 1.52],
    target: [14.35, 13.25, 1.12],
    fov: 52,
    caption: '5.4m 开放式中西厨：紫金花瀑布边岛台 + 胡桃木悬挑吧台，北窗水槽与原阳台 B 整墙黑胡桃木蒸烤/冰箱/茶色玻璃酒柜。',
  },
  {
    id: 'esports',
    label: '黑胡桃木电竞书房',
    roomId: 'esports',
    cutaway: false,
    pos: [5.75, 11.05, 1.48],
    target: [3.65, 13.55, 1.12],
    fov: 54,
    caption: '左上角 10.4㎡ 电竞房+书房：西墙 3D 胡桃木吸音格栅嵌入 2700K 竖向灯带，L 型悬浮长桌、49 寸带鱼屏与海景房水冷主机。',
  },
  {
    id: 'master',
    label: '主卧与敞开衣帽间',
    roomId: 'master',
    cutaway: false,
    pos: [2.55, 0.95, 1.50],
    target: [4.35, 5.20, 1.15],
    fov: 52,
    caption: '24.2㎡ 主卧与北侧 L 型茶色玻璃发光衣帽间全敞开连通：黑胡桃木宽板地板、悬浮大床配自带床垫与无主灯格栅背景墙。',
  },
  {
    id: 'master_bath',
    label: '8.5㎡ 奢石主卫',
    roomId: 'master_bath',
    cutaway: true,
    pos: [2.85, 4.75, 4.15],
    target: [0.95, 2.05, 0.65],
    fov: 46,
    caption: '8.5㎡ 奢华主卫：微水泥柔光石材、南窗独立椭圆形人造石浴缸、西墙胡桃木格栅+紫金花双台盆与茶色玻璃雨淋房。',
  },
];

export class ArchitecturalModelViewer {
  constructor(stageEl, opts = {}) {
    this.stage = stageEl;
    this.onPresetChange = opts.onPresetChange || (() => {});
    this.onLoadProgress = opts.onLoadProgress || (() => {});
    this.onLoaded = opts.onLoaded || (() => {});

    this.cutaway = true;
    this.autoRotate = false;
    this.loaded = false;
    this.ceilingMeshes = [];
    this.activePresetId = 'birdseye';
    this.anim = null;

    this._initEngine();
    this._bindResize();
  }

  _initEngine() {
    const w = Math.max(300, this.stage.clientWidth || 360);
    const h = Math.max(260, this.stage.clientHeight || 340);

    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(0xEDE7DD);

    this.camera = new THREE.PerspectiveCamera(38, w / h, 0.08, 120);
    const p0 = MODEL_CAMERA_PRESETS[0];
    this.camera.position.copy(b2t(...p0.pos));

    this.renderer = new THREE.WebGLRenderer({
      antialias: true,
      powerPreference: 'high-performance',
    });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.setSize(w, h);
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.08;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.renderer.domElement.className = 'model3d-canvas';
    this.stage.prepend(this.renderer.domElement);

    // Studio RoomEnvironment PMREM so soft-matte porcelain floor (Roughness ~0.37), walnut & marble have authentic velvety sheen!
    const pmrem = new THREE.PMREMGenerator(this.renderer);
    const roomEnv = new RoomEnvironment();
    this.envRT = pmrem.fromScene(roomEnv, 0.04);
    this.scene.environment = this.envRT.texture;
    if ('environmentIntensity' in this.scene) {
      this.scene.environmentIntensity = 0.68;
    }
    roomEnv.dispose();
    pmrem.dispose();

    // Soft architectural studio ground shadow plane
    const groundGeo = new THREE.PlaneGeometry(48, 48);
    const groundMat = new THREE.MeshStandardMaterial({
      color: 0xE6DFD3,
      roughness: 0.94,
      metalness: 0.0,
    });
    const ground = new THREE.Mesh(groundGeo, groundMat);
    ground.rotation.x = -Math.PI / 2;
    ground.position.set(8.35, -0.145, -7.35);
    ground.receiveShadow = true;
    this.scene.add(ground);

    // Warm golden-hour river sun + hemisphere daylight + 2700K interior warm fills
    const hemi = new THREE.HemisphereLight(0xFFF9F0, 0xD7C7B2, 0.72);
    this.scene.add(hemi);

    this.sunLight = new THREE.DirectionalLight(0xFFF0D6, 2.25);
    this.sunLight.position.copy(b2t(23.5, -5.5, 16.5));
    this.sunLight.target.position.copy(b2t(8.5, 7.2, 0.5));
    this.sunLight.castShadow = true;
    this.sunLight.shadow.mapSize.set(2048, 2048);
    this.sunLight.shadow.camera.near = 2;
    this.sunLight.shadow.camera.far = 48;
    this.sunLight.shadow.camera.left = -13;
    this.sunLight.shadow.camera.right = 13;
    this.sunLight.shadow.camera.top = 13;
    this.sunLight.shadow.camera.bottom = -13;
    this.sunLight.shadow.bias = -0.00035;
    this.sunLight.shadow.normalBias = 0.018;
    this.scene.add(this.sunLight);
    this.scene.add(this.sunLight.target);

    // Warm 2700K interior architectural fill lights (makes interior mode glow like real indirect cove lighting!)
    this.interiorLights = [];
    const interiorPoints = [
      [13.10, 3.85, 2.48, 4.5, 12], // Living Cinema
      [15.65, 1.95, 0.65, 2.2, 5],  // 3D Fireplace warm amber glow
      [13.15, 8.55, 2.48, 3.8, 10], // Round Table Dining
      [7.10, 9.65, 2.35, 3.0, 6.5], // 1.8m Four-Bevel Crossroads sconces
      [14.10, 12.35, 2.45, 3.2, 9], // Open Kitchen Island
      [4.55, 12.75, 2.42, 2.8, 7],  // Esports Study
      [4.15, 2.65, 2.48, 3.4, 9],   // Master Bedroom
      [2.25, 5.85, 2.42, 2.2, 6],   // Open Walk-in Closet
      [1.00, 2.35, 2.40, 2.0, 6],   // Master Bath
    ];
    for (const [xb, yb, zb, intensity, dist] of interiorPoints) {
      const pt = new THREE.PointLight(0xFFD9A6, intensity, dist, 1.6);
      pt.position.copy(b2t(xb, yb, zb));
      this.scene.add(pt);
      this.interiorLights.push(pt);
    }

    // Smooth OrbitControls (1-finger orbit, 2-finger zoom & pan)
    this.controls = new OrbitControls(this.camera, this.renderer.domElement);
    this.controls.target.copy(b2t(...p0.target));
    this.controls.enableDamping = true;
    this.controls.dampingFactor = 0.07;
    this.controls.rotateSpeed = 0.72;
    this.controls.zoomSpeed = 0.9;
    this.controls.panSpeed = 0.85;
    this.controls.minDistance = 0.6;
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
    const maxAniso = Math.min(8, this.renderer.capabilities.getMaxAnisotropy());

    loader.load(
      url,
      (gltf) => {
        this.modelRoot = gltf.scene;
        this.ceilingMeshes = [];

        this.modelRoot.traverse((node) => {
          if (!node.isMesh) return;
          const isCeiling = node.name.startsWith('Ceiling_');
          if (isCeiling) {
            this.ceilingMeshes.push(node);
            node.castShadow = false;
            node.receiveShadow = false;
          } else {
            const isGlass = node.material && node.material.transparent;
            node.castShadow = !isGlass;
            node.receiveShadow = true;
          }

          const mats = Array.isArray(node.material) ? node.material : [node.material];
          for (const m of mats) {
            if (!m) continue;
            for (const key of ['map', 'roughnessMap', 'normalMap', 'metalnessMap']) {
              if (m[key]) {
                m[key].anisotropy = maxAniso;
                m[key].needsUpdate = true;
              }
            }
            // Refine architectural river & smoked glass transparency in WebGL
            if (m.transparent) {
              m.depthWrite = false;
              m.side = THREE.DoubleSide;
            }
            // Ensure soft-matte porcelain floor exhibits authentic velvety satin sheen
            if (m.name && m.name.includes('SoftMattePorcelain')) {
              m.envMapIntensity = 0.85;
            }
          }
        });

        this.scene.add(this.modelRoot);
        this.setCutaway(this.cutaway);
        this.loaded = true;
        this.onLoaded({
          meshCount: this._countMeshes(),
        });
      },
      (xhr) => {
        if (xhr && xhr.total) {
          this.onLoadProgress(Math.min(99, Math.round((xhr.loaded / xhr.total) * 100)));
        }
      },
      (err) => {
        console.error('Failed to load 3D GLB model:', err);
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

  setCutaway(enabled) {
    this.cutaway = Boolean(enabled);
    for (const m of this.ceilingMeshes) {
      m.visible = !this.cutaway;
    }
    // Adjust sun vs interior cove intensity between open-top dollhouse & enclosed no-main-light interior
    this.sunLight.intensity = this.cutaway ? 2.35 : 1.55;
    for (const pt of this.interiorLights) {
      pt.intensity = pt.userData.baseIntensity || pt.intensity;
      if (!pt.userData.baseIntensity) pt.userData.baseIntensity = pt.intensity;
      pt.intensity = pt.userData.baseIntensity * (this.cutaway ? 0.55 : 1.15);
    }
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
    const endFov = preset.fov || 45;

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
      living: 'living',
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
      // Cubic ease-in-out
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
