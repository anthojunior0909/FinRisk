import * as THREE from "three";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import type { SlideScenePreset } from "../data/slidesData";

export type CameraMode = "auto" | "orbit" | "paused";

const _targetCamPos = new THREE.Vector3(0, 2.2, 10.2);
const _targetLookAt = new THREE.Vector3(0, 0.2, 0);
const _currentLookAt = new THREE.Vector3(0, 0.2, 0);
const _targetAccent = new THREE.Color("#22c55e");
const _currentAccent = new THREE.Color("#22c55e");
const _targetSecondary = new THREE.Color("#38bdf8");
const _currentSecondary = new THREE.Color("#38bdf8");
const _dummyObj = new THREE.Object3D();
const _tmpColor = new THREE.Color();

function detectSoftwareWebGL(): boolean {
  try {
    const probeCanvas = document.createElement("canvas");
    const gl = probeCanvas.getContext("webgl2");
    if (!gl) return true;
    const ext = gl.getExtension("WEBGL_debug_renderer_info");
    const param = ext ? ext.UNMASKED_RENDERER_WEBGL : gl.RENDERER;
    const gpu = String(gl.getParameter(param) ?? "");
    gl.getExtension("WEBGL_lose_context")?.loseContext();
    return /SwiftShader|llvmpipe|softpipe|Software|Basic Render/i.test(gpu);
  } catch {
    return true;
  }
}

const SURFACE_VERTEX_SHADER = /* glsl */ `
  uniform float uTime;
  uniform float uTurbulence;
  uniform float uCrisisMix;
  varying vec2 vUv;
  varying float vElevation;
  varying float vDist;

  void main() {
    vUv = uv;
    vec3 pos = position;

    float waveA = sin(pos.x * 0.42 + uTime * 0.65) * cos(pos.z * 0.36 - uTime * 0.45);
    float waveB = sin((pos.x * 0.85 - pos.z * 0.72) + uTime * 1.1) * 0.42;
    float shock = sin(length(pos.xz) * 0.9 - uTime * 1.8) * uCrisisMix * 0.65;

    float elev = (waveA * 0.68 + waveB * 0.38 + shock) * uTurbulence;
    pos.y += elev;

    vElevation = elev;
    vDist = length(pos.xz);

    gl_Position = projectionMatrix * modelViewMatrix * vec4(pos, 1.0);
  }
`;

const SURFACE_FRAGMENT_SHADER = /* glsl */ `
  uniform vec3 uAccent;
  uniform vec3 uSecondary;
  uniform float uCrisisMix;
  varying vec2 vUv;
  varying float vElevation;
  varying float vDist;

  void main() {
    // Crisp mathematical grid lines
    vec2 gridUv = vUv * 36.0;
    vec2 grid = abs(fract(gridUv - 0.5) - 0.5) / fwidth(gridUv);
    float line = 1.0 - min(min(grid.x, grid.y), 1.0);

    // Topographic height contour bands
    float contour = smoothstep(0.08, 0.0, abs(fract(vElevation * 1.8) - 0.5));

    float heightFactor = clamp((vElevation + 0.9) * 0.55, 0.0, 1.0);
    vec3 baseCol = mix(vec3(0.03, 0.07, 0.16), uSecondary * 0.55, heightFactor * 0.65);
    vec3 peakCol = mix(uAccent, vec3(0.94, 0.27, 0.27), uCrisisMix * 0.75);

    vec3 col = mix(baseCol, peakCol, smoothstep(0.32, 0.92, heightFactor));
    col += peakCol * line * 0.65;
    col += uAccent * contour * 0.34;

    // Smooth radial fade into horizon fog
    float radialFade = 1.0 - smoothstep(6.5, 18.5, vDist);
    float alpha = clamp((0.26 + line * 0.58 + contour * 0.24) * radialFade, 0.0, 0.88);

    gl_FragColor = vec4(col, alpha);
  }
`;

const PARTICLE_VERTEX_SHADER = /* glsl */ `
  uniform float uTime;
  uniform float uSpread;
  uniform float uPixelRatio;
  attribute float aScale;
  attribute float aPhase;
  varying float vPhase;

  void main() {
    vPhase = aPhase;
    vec3 pos = position * uSpread;
    float angle = uTime * 0.14 + aPhase * 6.2831;
    pos.x += cos(angle) * 0.28;
    pos.y += sin(uTime * 0.35 + aPhase * 12.0) * 0.24;
    pos.z += sin(angle) * 0.28;

    vec4 mvPos = modelViewMatrix * vec4(pos, 1.0);
    gl_PointSize = aScale * uPixelRatio * (52.0 / max(-mvPos.z, 2.0));
    gl_Position = projectionMatrix * mvPos;
  }
`;

const PARTICLE_FRAGMENT_SHADER = /* glsl */ `
  uniform vec3 uAccent;
  uniform vec3 uSecondary;
  varying float vPhase;

  void main() {
    float d = length(gl_PointCoord - vec2(0.5));
    if (d > 0.5) discard;
    float core = smoothstep(0.5, 0.06, d);
    vec3 col = mix(uAccent, uSecondary, fract(vPhase * 3.7));
    gl_FragColor = vec4(col, core * 0.68);
  }
`;

export class RiskStage {
  private container: HTMLElement;
  private renderer: THREE.WebGLRenderer | null = null;
  private scene: THREE.Scene;
  private camera: THREE.PerspectiveCamera;
  private isSoftwareGl: boolean;
  private reducedMotion: boolean;

  private surfaceMat: THREE.ShaderMaterial | null = null;
  private particleMat: THREE.ShaderMaterial | null = null;
  private coreWireMat: THREE.LineBasicMaterial | null = null;
  private accentRingMat: THREE.MeshStandardMaterial | null = null;
  private accentPointLight: THREE.PointLight | null = null;

  private gyroGroup: THREE.Group;
  private ringPrimary: THREE.Mesh | null = null;
  private ringSecondary: THREE.Mesh | null = null;
  private ringOuter: THREE.Mesh | null = null;
  private coreMesh: THREE.Mesh | null = null;
  private orbitalNodes: THREE.InstancedMesh | null = null;

  private frameId = 0;
  private disposed = false;
  private lastTickTime = 0;
  private elapsed = 0;

  private cameraMode: CameraMode = "auto";
  private pointerX = 0;
  private pointerY = 0;

  private targetTurbulence = 0.45;
  private currentTurbulence = 0.45;
  private targetSpread = 1.0;
  private currentSpread = 1.0;
  private targetGyroScale = 1.12;
  private currentGyroScale = 1.12;
  private targetGyroSpeed = 0.35;
  private currentGyroSpeed = 0.35;
  private targetCrisisMix = 0.0;
  private currentCrisisMix = 0.0;

  private readonly handleResizeBound: () => void;
  private readonly handlePointerMoveBound: (e: PointerEvent) => void;
  private readonly handleContextLostBound: (e: Event) => void;
  private readonly handleContextRestoredBound: () => void;

  constructor(container: HTMLElement, initialPreset: SlideScenePreset) {
    this.container = container;
    this.isSoftwareGl = detectSoftwareWebGL();
    this.reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    this.scene = new THREE.Scene();
    this.scene.background = new THREE.Color(0x020617);
    this.scene.fog = new THREE.FogExp2(0x020617, 0.036);

    const width = container.clientWidth || window.innerWidth;
    const height = container.clientHeight || window.innerHeight;
    this.camera = new THREE.PerspectiveCamera(44, width / height, 0.1, 100);
    this.camera.position.set(...initialPreset.cameraPos);
    _targetCamPos.set(...initialPreset.cameraPos);
    _targetLookAt.set(...initialPreset.lookAt);
    _currentLookAt.set(...initialPreset.lookAt);
    this.camera.lookAt(_currentLookAt);

    this.gyroGroup = new THREE.Group();
    this.gyroGroup.position.set(2.4, 0.35, -1.6);

    this.handleResizeBound = this.onResize.bind(this);
    this.handlePointerMoveBound = this.onPointerMove.bind(this);
    this.handleContextLostBound = (e: Event) => {
      e.preventDefault();
      this.stopLoop();
      this.container.dataset.webglReady = "lost";
    };
    this.handleContextRestoredBound = () => {
      this.container.dataset.webglReady = "true";
      this.startLoop();
    };

    this.applyPresetImmediate(initialPreset);
    this.initRendererAndScene();
  }

  private applyPresetImmediate(preset: SlideScenePreset): void {
    _targetAccent.set(preset.accentHex);
    _currentAccent.set(preset.accentHex);
    _targetSecondary.set(preset.secondaryHex);
    _currentSecondary.set(preset.secondaryHex);
    this.targetTurbulence = preset.turbulence;
    this.currentTurbulence = preset.turbulence;
    this.targetSpread = preset.particleSpread;
    this.currentSpread = preset.particleSpread;
    this.targetGyroScale = preset.gyroScale;
    this.currentGyroScale = preset.gyroScale;
    this.targetGyroSpeed = preset.gyroSpeed;
    this.currentGyroSpeed = preset.gyroSpeed;
    this.targetCrisisMix = preset.crisisMix;
    this.currentCrisisMix = preset.crisisMix;
  }

  private initRendererAndScene(): void {
    try {
      const renderer = new THREE.WebGLRenderer({
        antialias: !this.isSoftwareGl,
        powerPreference: "high-performance",
        alpha: false,
      });
      renderer.outputColorSpace = THREE.SRGBColorSpace;
      renderer.toneMapping = THREE.ACESFilmicToneMapping;
      renderer.toneMappingExposure = 1.12;
      renderer.setPixelRatio(
        this.isSoftwareGl ? 1 : Math.min(window.devicePixelRatio, 2),
      );
      renderer.shadowMap.enabled = !this.isSoftwareGl;
      renderer.shadowMap.type = THREE.PCFSoftShadowMap;
      renderer.setSize(
        this.container.clientWidth || window.innerWidth,
        this.container.clientHeight || window.innerHeight,
      );

      this.renderer = renderer;
      renderer.domElement.setAttribute("aria-hidden", "true");
      renderer.domElement.dataset.testid = "finrisk-3d-canvas";
      this.container.innerHTML = "";
      this.container.appendChild(renderer.domElement);
      this.container.dataset.webglReady = "true";
      this.container.dataset.softwareGl = String(this.isSoftwareGl);

      renderer.domElement.addEventListener(
        "webglcontextlost",
        this.handleContextLostBound,
      );
      renderer.domElement.addEventListener(
        "webglcontextrestored",
        this.handleContextRestoredBound,
      );

      // Studio environment reflections (PMREM + RoomEnvironment) on every device
      const pmrem = new THREE.PMREMGenerator(renderer);
      this.scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
      pmrem.dispose();

      this.buildLights();
      this.buildVolatilityManifold();
      this.buildCompositeGyroscope();
      this.buildStochasticParticles();

      if (!this.isSoftwareGl) {
        renderer.compile(this.scene, this.camera);
      }

      window.addEventListener("resize", this.handleResizeBound);
      window.addEventListener("pointermove", this.handlePointerMoveBound, {
        passive: true,
      });

      this.lastTickTime = performance.now();
      this.renderOnce();
      if (!this.reducedMotion) {
        this.startLoop();
      }
    } catch {
      this.container.dataset.webglReady = "fallback";
    }
  }

  private buildLights(): void {
    // Warm directional key light + cool sky/ground HemisphereLight contrast
    const keyLight = new THREE.DirectionalLight(0xfff1dc, 1.75);
    keyLight.position.set(7, 9, 6);
    if (!this.isSoftwareGl) {
      keyLight.castShadow = true;
      keyLight.shadow.mapSize.set(1024, 1024);
      keyLight.shadow.bias = -0.0005;
      keyLight.shadow.normalBias = 0.02;
      const d = 10;
      keyLight.shadow.camera.left = -d;
      keyLight.shadow.camera.right = d;
      keyLight.shadow.camera.top = d;
      keyLight.shadow.camera.bottom = -d;
    }
    this.scene.add(keyLight);

    const hemiFill = new THREE.HemisphereLight(0x38bdf8, 0x090f1f, 0.85);
    this.scene.add(hemiFill);

    const rimLight = new THREE.DirectionalLight(0x60a5fa, 0.9);
    rimLight.position.set(-7, 4, -8);
    this.scene.add(rimLight);

    this.accentPointLight = new THREE.PointLight(_currentAccent.getHex(), 4.2, 18, 1.8);
    this.accentPointLight.position.set(2.8, 1.5, 2.2);
    this.scene.add(this.accentPointLight);
  }

  private buildVolatilityManifold(): void {
    const planeGeo = new THREE.PlaneGeometry(34, 28, 72, 56);
    planeGeo.rotateX(-Math.PI / 2);

    this.surfaceMat = new THREE.ShaderMaterial({
      uniforms: {
        uTime: { value: 0 },
        uTurbulence: { value: this.currentTurbulence },
        uCrisisMix: { value: this.currentCrisisMix },
        uAccent: { value: _currentAccent.clone() },
        uSecondary: { value: _currentSecondary.clone() },
      },
      vertexShader: SURFACE_VERTEX_SHADER,
      fragmentShader: SURFACE_FRAGMENT_SHADER,
      transparent: true,
      depthWrite: false,
      side: THREE.DoubleSide,
    });

    const manifoldMesh = new THREE.Mesh(planeGeo, this.surfaceMat);
    manifoldMesh.position.set(0, -2.85, -1.5);
    this.scene.add(manifoldMesh);
  }

  private buildCompositeGyroscope(): void {
    // 1. Primary core silhouette: Faceted dark brushed titanium icosahedron
    const coreGeo = new THREE.IcosahedronGeometry(1.05, 0);
    const coreMat = new THREE.MeshStandardMaterial({
      color: 0x0f172a,
      metalness: 0.92,
      roughness: 0.2,
    });
    this.coreMesh = new THREE.Mesh(coreGeo, coreMat);
    this.gyroGroup.add(this.coreMesh);

    // 2. Luminous wireframe cage around core
    const wireGeo = new THREE.EdgesGeometry(new THREE.IcosahedronGeometry(1.18, 0));
    this.coreWireMat = new THREE.LineBasicMaterial({
      color: _currentAccent.clone(),
      transparent: true,
      opacity: 0.72,
    });
    const wireSegments = new THREE.LineSegments(wireGeo, this.coreWireMat);
    this.gyroGroup.add(wireSegments);

    // 3. Equatorial brushed platinum precision ring (roughness 0.16)
    const ring1Geo = new THREE.TorusGeometry(1.78, 0.036, 16, 72);
    const ring1Mat = new THREE.MeshStandardMaterial({
      color: 0x94a3b8,
      metalness: 0.94,
      roughness: 0.16,
    });
    this.ringPrimary = new THREE.Mesh(ring1Geo, ring1Mat);
    this.ringPrimary.rotation.x = Math.PI * 0.34;
    this.gyroGroup.add(this.ringPrimary);

    // 4. Orthogonal satin slate gimbal ring (roughness 0.48 -> delta >= 0.25)
    const ring2Geo = new THREE.TorusGeometry(2.18, 0.026, 16, 72);
    const ring2Mat = new THREE.MeshStandardMaterial({
      color: 0x334155,
      metalness: 0.52,
      roughness: 0.48,
    });
    this.ringSecondary = new THREE.Mesh(ring2Geo, ring2Mat);
    this.ringSecondary.rotation.y = Math.PI * 0.28;
    this.ringSecondary.rotation.x = -Math.PI * 0.22;
    this.gyroGroup.add(this.ringSecondary);

    // 5. Outer accent calibration ring
    const ring3Geo = new THREE.TorusGeometry(2.68, 0.015, 12, 84);
    this.accentRingMat = new THREE.MeshStandardMaterial({
      color: _currentAccent.clone(),
      emissive: _currentAccent.clone(),
      emissiveIntensity: 0.45,
      metalness: 0.78,
      roughness: 0.24,
    });
    this.ringOuter = new THREE.Mesh(ring3Geo, this.accentRingMat);
    this.ringOuter.rotation.x = Math.PI * 0.46;
    this.gyroGroup.add(this.ringOuter);

    // 6. Polar machined finial caps via LatheGeometry
    const finialProfile = [
      new THREE.Vector2(0.01, 0),
      new THREE.Vector2(0.24, 0.05),
      new THREE.Vector2(0.16, 0.18),
      new THREE.Vector2(0.04, 0.34),
      new THREE.Vector2(0.0, 0.38),
    ];
    const finialGeo = new THREE.LatheGeometry(finialProfile, 20);
    const finialMat = new THREE.MeshStandardMaterial({
      color: 0x64748b,
      metalness: 0.88,
      roughness: 0.22,
    });
    const northCap = new THREE.Mesh(finialGeo, finialMat);
    northCap.position.y = 1.18;
    const southCap = new THREE.Mesh(finialGeo, finialMat);
    southCap.position.y = -1.18;
    southCap.rotation.x = Math.PI;
    this.gyroGroup.add(northCap, southCap);

    // 7. 42 Instanced orbital asset nodes with per-instance scale & tint variation
    const nodeCount = 42;
    const nodeGeo = new THREE.OctahedronGeometry(0.055, 0);
    const nodeMat = new THREE.MeshStandardMaterial({
      color: 0xffffff,
      metalness: 0.65,
      roughness: 0.25,
    });
    const instanced = new THREE.InstancedMesh(nodeGeo, nodeMat, nodeCount);
    const palette = [0x22c55e, 0x38bdf8, 0xf59e0b, 0xe2e8f0];

    for (let i = 0; i < nodeCount; i++) {
      const phi = Math.acos(1 - (2 * (i + 0.5)) / nodeCount);
      const theta = Math.PI * (1 + Math.sqrt(5)) * i;
      const radius = 2.05 + (i % 3) * 0.34;
      _dummyObj.position.set(
        radius * Math.sin(phi) * Math.cos(theta),
        radius * Math.cos(phi) * 0.72,
        radius * Math.sin(phi) * Math.sin(theta),
      );
      const s = 0.85 + ((i * 19) % 30) / 100;
      _dummyObj.scale.setScalar(s);
      _dummyObj.rotation.set(i * 0.4, i * 0.7, 0);
      _dummyObj.updateMatrix();
      instanced.setMatrixAt(i, _dummyObj.matrix);
      _tmpColor.setHex(palette[i % palette.length]);
      instanced.setColorAt(i, _tmpColor);
    }
    instanced.instanceMatrix.needsUpdate = true;
    if (instanced.instanceColor) instanced.instanceColor.needsUpdate = true;
    instanced.computeBoundingSphere();
    instanced.frustumCulled = false;
    this.orbitalNodes = instanced;
    this.gyroGroup.add(instanced);

    // 8. Soft radial contact shadow/glow disc grounding the sculpture over the manifold
    const discCanvas = document.createElement("canvas");
    discCanvas.width = 128;
    discCanvas.height = 128;
    const ctx = discCanvas.getContext("2d");
    if (ctx) {
      const grad = ctx.createRadialGradient(64, 64, 4, 64, 64, 62);
      grad.addColorStop(0, "rgba(34, 197, 94, 0.28)");
      grad.addColorStop(0.55, "rgba(15, 23, 42, 0.16)");
      grad.addColorStop(1, "rgba(2, 6, 23, 0)");
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, 128, 128);
    }
    const discTex = new THREE.CanvasTexture(discCanvas);
    discTex.colorSpace = THREE.SRGBColorSpace;
    const discMat = new THREE.MeshBasicMaterial({
      map: discTex,
      transparent: true,
      depthWrite: false,
    });
    const disc = new THREE.Mesh(new THREE.CircleGeometry(2.6, 36), discMat);
    disc.rotation.x = -Math.PI / 2;
    disc.position.set(2.4, -2.72, -1.6);
    this.scene.add(disc);

    this.scene.add(this.gyroGroup);
  }

  private buildStochasticParticles(): void {
    const count = 640;
    const positions = new Float32Array(count * 3);
    const scales = new Float32Array(count);
    const phases = new Float32Array(count);

    // Deterministic seeded PRNG (mulberry32) so 3D starfield is repeatable
    let seed = 202602;
    const rand = () => {
      seed |= 0;
      seed = (seed + 0x6d2b79f5) | 0;
      let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };

    for (let i = 0; i < count; i++) {
      const r = 3.2 + rand() * 11.5;
      const theta = rand() * Math.PI * 2;
      const y = (rand() - 0.42) * 8.5;
      positions[i * 3] = Math.cos(theta) * r;
      positions[i * 3 + 1] = y;
      positions[i * 3 + 2] = Math.sin(theta) * r - 2.0;
      scales[i] = 0.7 + rand() * 2.1;
      phases[i] = rand();
    }

    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(positions, 3));
    geo.setAttribute("aScale", new THREE.BufferAttribute(scales, 1));
    geo.setAttribute("aPhase", new THREE.BufferAttribute(phases, 1));

    this.particleMat = new THREE.ShaderMaterial({
      uniforms: {
        uTime: { value: 0 },
        uSpread: { value: this.currentSpread },
        uPixelRatio: {
          value: this.isSoftwareGl ? 1 : Math.min(window.devicePixelRatio, 2),
        },
        uAccent: { value: _currentAccent.clone() },
        uSecondary: { value: _currentSecondary.clone() },
      },
      vertexShader: PARTICLE_VERTEX_SHADER,
      fragmentShader: PARTICLE_FRAGMENT_SHADER,
      transparent: true,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
    });

    const points = new THREE.Points(geo, this.particleMat);
    this.scene.add(points);
  }

  public setSlidePreset(preset: SlideScenePreset): void {
    _targetCamPos.set(...preset.cameraPos);
    _targetLookAt.set(...preset.lookAt);
    _targetAccent.set(preset.accentHex);
    _targetSecondary.set(preset.secondaryHex);
    this.targetTurbulence = preset.turbulence;
    this.targetSpread = preset.particleSpread;
    this.targetGyroScale = preset.gyroScale;
    this.targetGyroSpeed = preset.gyroSpeed;
    this.targetCrisisMix = preset.crisisMix;

    if (this.reducedMotion || this.cameraMode === "paused") {
      this.camera.position.copy(_targetCamPos);
      _currentLookAt.copy(_targetLookAt);
      this.camera.lookAt(_currentLookAt);
      this.applyPresetImmediate(preset);
      this.syncUniforms();
      this.renderOnce();
    }
  }

  public setMoodOverride(
    accentHex: string,
    turbulence: number,
    crisisMix: number,
  ): void {
    _targetAccent.set(accentHex);
    this.targetTurbulence = turbulence;
    this.targetCrisisMix = crisisMix;
    if (this.reducedMotion || this.cameraMode === "paused") {
      _currentAccent.set(accentHex);
      this.currentTurbulence = turbulence;
      this.currentCrisisMix = crisisMix;
      this.syncUniforms();
      this.renderOnce();
    }
  }

  public setCameraMode(mode: CameraMode): void {
    this.cameraMode = mode;
    this.container.dataset.cameraMode = mode;
    if (mode === "paused") {
      this.stopLoop();
      this.renderOnce();
    } else if (!this.reducedMotion) {
      this.lastTickTime = performance.now();
      this.startLoop();
    }
  }

  public getCameraMode(): CameraMode {
    return this.cameraMode;
  }

  private onPointerMove(e: PointerEvent): void {
    this.pointerX = (e.clientX / Math.max(window.innerWidth, 1) - 0.5) * 2;
    this.pointerY = (e.clientY / Math.max(window.innerHeight, 1) - 0.5) * 2;
  }

  private onResize(): void {
    if (!this.renderer) return;
    const width = this.container.clientWidth || window.innerWidth;
    const height = this.container.clientHeight || window.innerHeight;
    this.camera.aspect = width / height;
    this.camera.updateProjectionMatrix();
    this.renderer.setSize(width, height);
    const pr = this.isSoftwareGl ? 1 : Math.min(window.devicePixelRatio, 2);
    this.renderer.setPixelRatio(pr);
    if (this.particleMat) {
      this.particleMat.uniforms.uPixelRatio.value = pr;
    }
    this.renderOnce();
  }

  private syncUniforms(): void {
    if (this.surfaceMat) {
      this.surfaceMat.uniforms.uTime.value = this.elapsed;
      this.surfaceMat.uniforms.uTurbulence.value = this.currentTurbulence;
      this.surfaceMat.uniforms.uCrisisMix.value = this.currentCrisisMix;
      this.surfaceMat.uniforms.uAccent.value.copy(_currentAccent);
      this.surfaceMat.uniforms.uSecondary.value.copy(_currentSecondary);
    }
    if (this.particleMat) {
      this.particleMat.uniforms.uTime.value = this.elapsed;
      this.particleMat.uniforms.uSpread.value = this.currentSpread;
      this.particleMat.uniforms.uAccent.value.copy(_currentAccent);
      this.particleMat.uniforms.uSecondary.value.copy(_currentSecondary);
    }
    if (this.coreWireMat) {
      this.coreWireMat.color.copy(_currentAccent);
    }
    if (this.accentRingMat) {
      this.accentRingMat.color.copy(_currentAccent);
      this.accentRingMat.emissive.copy(_currentAccent);
    }
    if (this.accentPointLight) {
      this.accentPointLight.color.copy(_currentAccent);
    }
  }

  private stepSimulation(dt: number): void {
    this.elapsed += dt;

    // Frame-rate independent exponential damping
    const lambda = 4.2;
    const alpha = 1 - Math.exp(-lambda * dt);

    _currentAccent.lerp(_targetAccent, alpha);
    _currentSecondary.lerp(_targetSecondary, alpha);
    this.currentTurbulence = THREE.MathUtils.damp(
      this.currentTurbulence,
      this.targetTurbulence,
      lambda,
      dt,
    );
    this.currentSpread = THREE.MathUtils.damp(
      this.currentSpread,
      this.targetSpread,
      lambda,
      dt,
    );
    this.currentGyroScale = THREE.MathUtils.damp(
      this.currentGyroScale,
      this.targetGyroScale,
      lambda,
      dt,
    );
    this.currentGyroSpeed = THREE.MathUtils.damp(
      this.currentGyroSpeed,
      this.targetGyroSpeed,
      lambda,
      dt,
    );
    this.currentCrisisMix = THREE.MathUtils.damp(
      this.currentCrisisMix,
      this.targetCrisisMix,
      lambda,
      dt,
    );

    if (this.cameraMode === "orbit") {
      const orbitAngle = this.elapsed * 0.24;
      const radius = 9.8;
      this.camera.position.x = THREE.MathUtils.damp(
        this.camera.position.x,
        Math.sin(orbitAngle) * radius,
        3.0,
        dt,
      );
      this.camera.position.z = THREE.MathUtils.damp(
        this.camera.position.z,
        Math.cos(orbitAngle) * radius,
        3.0,
        dt,
      );
      this.camera.position.y = THREE.MathUtils.damp(
        this.camera.position.y,
        2.6 + Math.sin(this.elapsed * 0.4) * 0.55,
        3.0,
        dt,
      );
    } else {
      const parallaxX = this.pointerX * 0.55;
      const parallaxY = -this.pointerY * 0.32;
      this.camera.position.x = THREE.MathUtils.damp(
        this.camera.position.x,
        _targetCamPos.x + parallaxX,
        3.2,
        dt,
      );
      this.camera.position.y = THREE.MathUtils.damp(
        this.camera.position.y,
        _targetCamPos.y + parallaxY,
        3.2,
        dt,
      );
      this.camera.position.z = THREE.MathUtils.damp(
        this.camera.position.z,
        _targetCamPos.z,
        3.2,
        dt,
      );
    }

    _currentLookAt.lerp(_targetLookAt, alpha);
    this.camera.lookAt(_currentLookAt);

    // Animate composite gyroscope sculpture
    const spin = dt * this.currentGyroSpeed;
    this.gyroGroup.scale.setScalar(this.currentGyroScale);
    this.gyroGroup.position.y = 0.35 + Math.sin(this.elapsed * 0.85) * 0.14;
    if (this.coreMesh) {
      this.coreMesh.rotation.y += spin * 0.9;
      this.coreMesh.rotation.x += spin * 0.42;
    }
    if (this.ringPrimary) {
      this.ringPrimary.rotation.z += spin * 0.72;
    }
    if (this.ringSecondary) {
      this.ringSecondary.rotation.y -= spin * 0.56;
    }
    if (this.ringOuter) {
      this.ringOuter.rotation.z -= spin * 0.34;
    }
    if (this.orbitalNodes) {
      this.orbitalNodes.rotation.y += spin * 0.28;
    }

    this.syncUniforms();
  }

  private renderOnce(): void {
    if (!this.renderer || this.disposed) return;
    this.renderer.render(this.scene, this.camera);
  }

  private afterDraw(cb: () => void): void {
    if (!this.renderer || this.disposed) return;
    const gl = this.renderer.getContext() as WebGL2RenderingContext;
    if (typeof gl.fenceSync !== "function") {
      this.frameId = window.setTimeout(cb, 80);
      return;
    }
    const sync = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0);
    gl.flush();
    const poll = () => {
      if (this.disposed) return;
      const state = sync ? gl.getSyncParameter(sync, gl.SYNC_STATUS) : gl.SIGNALED;
      if (state === gl.UNSIGNALED) {
        this.frameId = window.setTimeout(poll, 5);
      } else {
        if (sync) gl.deleteSync(sync);
        this.frameId = window.setTimeout(cb, 80);
      }
    };
    this.frameId = window.setTimeout(poll, 5);
  }

  private startLoop(): void {
    this.stopLoop();
    const tick = () => {
      if (this.disposed || this.cameraMode === "paused") return;
      const now = performance.now();
      const dt = Math.min(0.1, Math.max(0.001, (now - this.lastTickTime) / 1000));
      this.lastTickTime = now;

      this.stepSimulation(dt);
      this.renderOnce();

      if (this.isSoftwareGl) {
        this.afterDraw(tick);
      } else {
        this.frameId = window.requestAnimationFrame(tick);
      }
    };

    if (this.isSoftwareGl) {
      this.afterDraw(tick);
    } else {
      this.frameId = window.requestAnimationFrame(tick);
    }
  }

  private stopLoop(): void {
    window.cancelAnimationFrame(this.frameId);
    window.clearTimeout(this.frameId);
    this.frameId = 0;
  }

  public dispose(): void {
    this.disposed = true;
    this.stopLoop();
    window.removeEventListener("resize", this.handleResizeBound);
    window.removeEventListener("pointermove", this.handlePointerMoveBound);
    if (this.renderer) {
      this.renderer.domElement.removeEventListener(
        "webglcontextlost",
        this.handleContextLostBound,
      );
      this.renderer.domElement.removeEventListener(
        "webglcontextrestored",
        this.handleContextRestoredBound,
      );
      this.renderer.dispose();
      this.renderer = null;
    }
  }
}
