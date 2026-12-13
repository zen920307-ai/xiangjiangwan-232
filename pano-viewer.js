// Pure zero-dependency WebGL 360° Panorama Viewer (Calibrated Natural Touch Drag + True Proportional Elevation Mapping)
// Fixed vertical drag polarity (1:1 finger tracking), distortion-free ±62° elevation mapping, inertia, pinch zoom, gyro & 3D hotspots

export class PanoViewer {
  constructor(container, hotspotLayer, options = {}) {
    this.container = container;
    this.hotspotLayer = hotspotLayer;
    this.onHotspotClick = options.onHotspotClick || (() => {});
    this.onViewChange = options.onViewChange || (() => {});

    this.canvas = document.createElement('canvas');
    this.canvas.className = 'pano-canvas';
    this.container.appendChild(this.canvas);

    this.yaw = 0;       // radians, 0 = center of panorama (u=0.5)
    this.pitch = 0;     // radians, clamped [-0.48, 0.48]
    this.fov = 72;      // degrees, clamped [46, 94]
    this.velYaw = 0;
    this.velPitch = 0;
    this.autoRotate = false; // Default calm steady view until user taps Auto or drags
    this.isDragging = false;
    this.lastX = 0;
    this.lastY = 0;
    this.pinchDist = 0;
    this.pinchStartFov = 72;
    this.hotspots = [];
    this.gyroEnabled = false;
    this.gyroBaseAlpha = null;
    this.currentImageUrl = null;
    this.textureReady = false;
    this.rafId = null;

    this.initGL();
    this.bindEvents();
    this.resize();
    this.startLoop();
  }

  initGL() {
    const gl = this.canvas.getContext('webgl', { antialias: true, alpha: false, preserveDrawingBuffer: false });
    if (!gl) {
      this.gl = null;
      return;
    }
    this.gl = gl;

    const vsSource = `
      attribute vec3 aPos;
      attribute vec2 aUv;
      uniform mat4 uProj;
      uniform mat4 uView;
      varying vec2 vUv;
      void main() {
        vUv = aUv;
        gl_Position = uProj * uView * vec4(aPos, 1.0);
      }
    `;
    const fsSource = `
      precision highp float;
      uniform sampler2D uTex;
      varying vec2 vUv;
      void main() {
        gl_FragColor = texture2D(uTex, vUv);
      }
    `;

    const compile = (type, src) => {
      const sh = gl.createShader(type);
      gl.shaderSource(sh, src);
      gl.compileShader(sh);
      return sh;
    };

    const prog = gl.createProgram();
    gl.attachShader(prog, compile(gl.VERTEX_SHADER, vsSource));
    gl.attachShader(prog, compile(gl.FRAGMENT_SHADER, fsSource));
    gl.linkProgram(prog);
    gl.useProgram(prog);
    this.program = prog;

    // Build inverted high-tessellation UV sphere with calibrated vertical elevation band (±62° -> v in [0,1])
    // This prevents vertical stretching of 16:9 panoramic captures while preserving smooth zenith/nadir continuity
    const latBands = 56;
    const lonBands = 72;
    const positions = [];
    const uvs = [];
    const indices = [];

    const elevHalfRad = (62 * Math.PI) / 180; // image spans [-62°, +62°] elevation around horizon
    const thetaMin = Math.PI / 2 - elevHalfRad;
    const thetaMax = Math.PI / 2 + elevHalfRad;

    for (let lat = 0; lat <= latBands; lat++) {
      const theta = (lat * Math.PI) / latBands; // 0 (zenith) -> PI (nadir)
      const sinT = Math.sin(theta);
      const cosT = Math.cos(theta);
      let v = (theta - thetaMin) / (thetaMax - thetaMin);
      v = Math.max(0.002, Math.min(0.998, v));

      for (let lon = 0; lon <= lonBands; lon++) {
        const phi = (lon / lonBands) * 2 * Math.PI - Math.PI; // -PI (+Z) -> 0 (-Z front) -> +PI (+Z)
        const x = Math.sin(phi) * sinT;
        const y = cosT;
        const z = -Math.cos(phi) * sinT;
        positions.push(x, y, z);
        uvs.push(lon / lonBands, v);
      }
    }

    for (let lat = 0; lat < latBands; lat++) {
      for (let lon = 0; lon < lonBands; lon++) {
        const a = lat * (lonBands + 1) + lon;
        const b = a + lonBands + 1;
        indices.push(a, a + 1, b);
        indices.push(b, a + 1, b + 1);
      }
    }

    const posBuf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, posBuf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(positions), gl.STATIC_DRAW);
    const aPos = gl.getAttribLocation(prog, 'aPos');
    gl.enableVertexAttribArray(aPos);
    gl.vertexAttribPointer(aPos, 3, gl.FLOAT, false, 0, 0);

    const uvBuf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, uvBuf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(uvs), gl.STATIC_DRAW);
    const aUv = gl.getAttribLocation(prog, 'aUv');
    gl.enableVertexAttribArray(aUv);
    gl.vertexAttribPointer(aUv, 2, gl.FLOAT, false, 0, 0);

    const idxBuf = gl.createBuffer();
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, idxBuf);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(indices), gl.STATIC_DRAW);
    this.indexCount = indices.length;

    this.uProj = gl.getUniformLocation(prog, 'uProj');
    this.uView = gl.getUniformLocation(prog, 'uView');

    const tex = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, tex);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([238, 233, 226, 255]));
    this.texture = tex;
  }

  loadScene(scene) {
    this.hotspots = scene.hotspots || [];
    this.yaw = ((scene.initialYaw || 0) * Math.PI) / 180;
    this.pitch = ((scene.initialPitch || 0) * Math.PI) / 180;
    this.fov = scene.initialFov || 72;
    this.velYaw = 0;
    this.velPitch = 0;
    this.renderHotspotNodes();

    if (this.currentImageUrl === scene.image && this.textureReady) return Promise.resolve();
    this.currentImageUrl = scene.image;

    return new Promise((resolve) => {
      const img = new Image();
      img.crossOrigin = 'anonymous';
      img.onload = () => {
        if (this.gl && this.currentImageUrl === scene.image) {
          const gl = this.gl;
          gl.bindTexture(gl.TEXTURE_2D, this.texture);
          gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
          gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
          const isPot = (v) => (v & (v - 1)) === 0;
          if (isPot(img.width) && isPot(img.height)) {
            gl.generateMipmap(gl.TEXTURE_2D);
            gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
          } else {
            gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
            gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
          }
          this.textureReady = true;
        }
        resolve();
      };
      img.onerror = () => resolve();
      img.src = scene.image;
    });
  }

  renderHotspotNodes() {
    if (!this.hotspotLayer) return;
    this.hotspotLayer.innerHTML = '';
    this.hotspotEls = this.hotspots.map((hs) => {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'pano-hotspot';
      btn.innerHTML = `<span class="pano-hotspot-dot"></span><span class="pano-hotspot-label">${hs.label}</span>`;
      btn.addEventListener('click', (e) => {
        e.stopPropagation();
        this.onHotspotClick(hs);
      });
      this.hotspotLayer.appendChild(btn);
      return { hs, el: btn };
    });
  }

  setAutoRotate(flag) {
    this.autoRotate = flag;
  }

  async toggleGyro() {
    if (this.gyroEnabled) {
      this.gyroEnabled = false;
      window.removeEventListener('deviceorientation', this._onGyro);
      return false;
    }
    if (typeof DeviceOrientationEvent !== 'undefined' && typeof DeviceOrientationEvent.requestPermission === 'function') {
      try {
        const perm = await DeviceOrientationEvent.requestPermission();
        if (perm !== 'granted') return false;
      } catch {
        return false;
      }
    }
    this.gyroBaseAlpha = null;
    this.gyroEnabled = true;
    this.autoRotate = false;
    window.addEventListener('deviceorientation', this._onGyro, true);
    return true;
  }

  resize() {
    const rect = this.container.getBoundingClientRect();
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = Math.max(1, Math.floor(rect.width * dpr));
    const h = Math.max(1, Math.floor(rect.height * dpr));
    if (this.canvas.width !== w || this.canvas.height !== h) {
      this.canvas.width = w;
      this.canvas.height = h;
      if (this.gl) this.gl.viewport(0, 0, w, h);
    }
  }

  bindEvents() {
    const el = this.container;
    const clampPitch = (p) => Math.max(-0.46, Math.min(0.46, p));

    const onDown = (clientX, clientY) => {
      this.isDragging = true;
      this.autoRotate = false;
      this.lastX = clientX;
      this.lastY = clientY;
      this.velYaw = 0;
      this.velPitch = 0;
    };

    // Natural 1:1 grab-the-world gesture:
    // Drag RIGHT (dx > 0) -> scene slides RIGHT -> yaw decreases
    // Drag DOWN  (dy > 0) -> scene slides DOWN (ceiling pulls down) -> pitch decreases
    // Drag UP    (dy < 0) -> scene slides UP (floor pulls up) -> pitch increases
    const onMove = (clientX, clientY) => {
      if (!this.isDragging) return;
      const dx = clientX - this.lastX;
      const dy = clientY - this.lastY;
      this.lastX = clientX;
      this.lastY = clientY;
      const scale = (this.fov / 72) * 0.0042;
      this.yaw -= dx * scale;
      this.pitch = clampPitch(this.pitch - dy * scale);
      this.velYaw = -dx * scale * 0.6;
      this.velPitch = -dy * scale * 0.6;
    };

    const onUp = () => {
      this.isDragging = false;
    };

    el.addEventListener('mousedown', (e) => {
      if (e.target.closest('.pano-hotspot, .pano-minimap, .pano-tools')) return;
      onDown(e.clientX, e.clientY);
    });
    window.addEventListener('mousemove', (e) => onMove(e.clientX, e.clientY));
    window.addEventListener('mouseup', onUp);

    el.addEventListener('wheel', (e) => {
      e.preventDefault();
      this.fov = Math.max(46, Math.min(94, this.fov + e.deltaY * 0.04));
    }, { passive: false });

    el.addEventListener('touchstart', (e) => {
      if (e.target.closest('.pano-hotspot, .pano-minimap, .pano-tools')) return;
      if (e.touches.length === 1) {
        onDown(e.touches[0].clientX, e.touches[0].clientY);
      } else if (e.touches.length === 2) {
        this.isDragging = false;
        const dx = e.touches[0].clientX - e.touches[1].clientX;
        const dy = e.touches[0].clientY - e.touches[1].clientY;
        this.pinchDist = Math.hypot(dx, dy);
        this.pinchStartFov = this.fov;
      }
    }, { passive: true });

    el.addEventListener('touchmove', (e) => {
      if (e.touches.length === 1 && this.isDragging) {
        e.preventDefault();
        onMove(e.touches[0].clientX, e.touches[0].clientY);
      } else if (e.touches.length === 2 && this.pinchDist > 0) {
        e.preventDefault();
        const dx = e.touches[0].clientX - e.touches[1].clientX;
        const dy = e.touches[0].clientY - e.touches[1].clientY;
        const dist = Math.hypot(dx, dy);
        const ratio = this.pinchDist / Math.max(10, dist);
        this.fov = Math.max(46, Math.min(94, this.pinchStartFov * ratio));
      }
    }, { passive: false });

    el.addEventListener('touchend', () => {
      this.isDragging = false;
      this.pinchDist = 0;
    });

    this._onGyro = (e) => {
      if (!this.gyroEnabled || e.alpha == null || e.beta == null) return;
      if (this.gyroBaseAlpha === null) this.gyroBaseAlpha = e.alpha;
      const dAlpha = ((e.alpha - this.gyroBaseAlpha) * Math.PI) / 180;
      const targetPitch = clampPitch(-((e.beta - 72) * Math.PI) / 180 * 0.55);
      this.yaw = -dAlpha;
      this.pitch = this.pitch * 0.85 + targetPitch * 0.15;
    };

    window.addEventListener('resize', () => this.resize());
  }

  buildPerspective(fovDeg, aspect, near, far) {
    const f = 1.0 / Math.tan((fovDeg * Math.PI) / 360);
    const nf = 1 / (near - far);
    return new Float32Array([
      f / aspect, 0, 0, 0,
      0, f, 0, 0,
      0, 0, (far + near) * nf, -1,
      0, 0, 2 * far * near * nf, 0,
    ]);
  }

  buildViewMatrix(yaw, pitch) {
    // View = Rx(-pitch) * Ry(-yaw), column-major
    const cy = Math.cos(-yaw);
    const sy = Math.sin(-yaw);
    const cp = Math.cos(-pitch);
    const sp = Math.sin(-pitch);

    return new Float32Array([
      cy,   sp * sy,  cp * sy, 0,
      0,    cp,      -sp,      0,
      -sy,  sp * cy,  cp * cy, 0,
      0,    0,        0,       1,
    ]);
  }

  projectPoint(yawDeg, pitchDeg, proj, view, width, height) {
    const phi = (yawDeg * Math.PI) / 180;
    const theta = (pitchDeg * Math.PI) / 180;
    const x = Math.sin(phi) * Math.cos(theta);
    const y = Math.sin(theta);
    const z = -Math.cos(phi) * Math.cos(theta);

    const vx = view[0] * x + view[4] * y + view[8] * z;
    const vy = view[1] * x + view[5] * y + view[9] * z;
    const vz = view[2] * x + view[6] * y + view[10] * z;
    if (vz >= -0.05) return null;

    const cx = proj[0] * vx;
    const cy = proj[5] * vy;
    const cw = -vz;

    const ndcX = cx / cw;
    const ndcY = cy / cw;
    if (Math.abs(ndcX) > 1.08 || Math.abs(ndcY) > 1.08) return null;

    return {
      x: (ndcX * 0.5 + 0.5) * width,
      y: (0.5 - ndcY * 0.5) * height,
    };
  }

  startLoop() {
    const frame = () => {
      this.rafId = requestAnimationFrame(frame);
      this.resize();

      if (!this.isDragging && !this.gyroEnabled) {
        if (this.autoRotate) {
          this.yaw += 0.0009;
        } else {
          this.yaw += this.velYaw;
          this.pitch = Math.max(-0.46, Math.min(0.46, this.pitch + this.velPitch));
          this.velYaw *= 0.9;
          this.velPitch *= 0.9;
        }
      }

      if (!this.gl) return;
      const gl = this.gl;
      const w = this.canvas.width;
      const h = this.canvas.height;
      const proj = this.buildPerspective(this.fov, w / h, 0.1, 100);
      const view = this.buildViewMatrix(this.yaw, this.pitch);

      gl.clearColor(0.95, 0.93, 0.90, 1);
      gl.clear(gl.COLOR_BUFFER_BIT);
      gl.uniformMatrix4fv(this.uProj, false, proj);
      gl.uniformMatrix4fv(this.uView, false, view);
      gl.drawElements(gl.TRIANGLES, this.indexCount, gl.UNSIGNED_SHORT, 0);

      if (this.hotspotEls && this.hotspotEls.length) {
        const rect = this.container.getBoundingClientRect();
        for (const item of this.hotspotEls) {
          const p = this.projectPoint(item.hs.yaw, item.hs.pitch, proj, view, rect.width, rect.height);
          if (!p) {
            item.el.style.opacity = '0';
            item.el.style.pointerEvents = 'none';
          } else {
            item.el.style.opacity = '1';
            item.el.style.pointerEvents = 'auto';
            item.el.style.transform = `translate3d(${p.x}px, ${p.y}px, 0) translate(-50%, -50%)`;
          }
        }
      }

      const yawDeg = (((this.yaw * 180) / Math.PI) % 360 + 360) % 360;
      this.onViewChange(yawDeg);
    };
    this.rafId = requestAnimationFrame(frame);
  }
}
