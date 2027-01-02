import {
  AmbientLight,
  BackSide,
  BufferGeometry,
  Color,
  DirectionalLight,
  DoubleSide,
  Float32BufferAttribute,
  Group,
  LineBasicMaterial,
  LineSegments,
  Material,
  Mesh,
  MeshBasicMaterial,
  MeshLambertMaterial,
  OrthographicCamera,
  Scene,
  Vector3,
  WebGLRenderer,
} from 'three';

export type AircraftView = 'perspective' | 'top' | 'side' | 'front';

export interface AircraftSceneHandle {
  setView(view: AircraftView): void;
  dispose(): void;
}

interface Orbit {
  azimuth: number;
  elevation: number;
}

type Point = readonly [number, number, number];

/** Eixos do modelo: +x nariz, +y cima, +z asa direita. Uma unidade equivale a cerca de 1 m. */
const VIEWS: Readonly<Record<AircraftView, Orbit>> = {
  perspective: { azimuth: 0.72, elevation: 0.42 },
  top: { azimuth: Math.PI / 2, elevation: Math.PI / 2 - 0.001 },
  side: { azimuth: Math.PI / 2, elevation: 0 },
  front: { azimuth: 0, elevation: 0 },
};

const TRANSITION_MS = 450;
const MAX_ELEVATION = Math.PI / 2 - 0.001;
const FUSELAGE_RADIUS = 2;

/** Pontos extremos usados para enquadrar a aeronave em qualquer orientação. */
const EXTREMES: readonly Vector3[] = [
  [18.6, -0.4, 0],
  [-18.9, 1.3, 0],
  [-18.4, 7.8, 0],
  [-5.6, 2.5, 17.7],
  [-5.6, 2.5, -17.7],
  [-18.4, 1.8, 6.3],
  [-18.4, 1.8, -6.3],
  [5, -3.8, 5.8],
  [5, -3.8, -5.8],
].map(([x, y, z]) => new Vector3(x, y, z));

/** [x, raio, deslocamento vertical do centro] ao longo da fuselagem. */
const FUSELAGE: readonly Point[] = [
  [18.6, 0.02, -0.5],
  [18.45, 0.38, -0.49],
  [18.1, 0.72, -0.45],
  [17.4, 1.12, -0.36],
  [16.4, 1.5, -0.22],
  [15.2, 1.8, -0.09],
  [13.6, 1.97, -0.01],
  [12, FUSELAGE_RADIUS, 0],
  [-7, FUSELAGE_RADIUS, 0],
  [-9.5, 1.9, 0.09],
  [-12, 1.58, 0.36],
  [-14.5, 1.13, 0.72],
  [-17, 0.62, 1.07],
  [-18.5, 0.27, 1.26],
  [-18.9, 0.08, 1.3],
];

/** Perfil simétrico: [posição na corda, meia espessura relativa]. */
const AIRFOIL: readonly (readonly [number, number])[] = [
  [0, 0],
  [0.02, 0.24],
  [0.08, 0.4],
  [0.25, 0.5],
  [0.5, 0.42],
  [0.78, 0.2],
  [1, 0.015],
];

interface Section {
  /** Bordo de ataque. */
  readonly at: Point;
  readonly chord: number;
  readonly thickness: number;
}

function buildGeometry(positions: number[], indices: number[]): BufferGeometry {
  const geometry = new BufferGeometry();
  geometry.setAttribute('position', new Float32BufferAttribute(positions, 3));
  geometry.setIndex(indices);
  geometry.computeVertexNormals();
  return geometry;
}

/** Une anéis com o mesmo número de pontos em uma superfície contínua. */
function loft(rings: readonly (readonly Point[])[], capped: boolean): BufferGeometry {
  const size = rings[0]?.length ?? 0;
  const positions = rings.flatMap((ring) => ring.flatMap((point) => [...point]));
  const indices: number[] = [];
  for (let ring = 0; ring < rings.length - 1; ring += 1) {
    for (let i = 0; i < size; i += 1) {
      const next = (i + 1) % size;
      const a = ring * size + i;
      const b = ring * size + next;
      indices.push(a, a + size, b, b, a + size, b + size);
    }
  }
  if (capped) {
    const last = (rings.length - 1) * size;
    for (let i = 1; i < size - 1; i += 1) {
      indices.push(last, last + i + 1, last + i);
    }
  }
  return buildGeometry(positions, indices);
}

function revolve(profile: readonly Point[], z = 0, segments = 48): BufferGeometry {
  return loft(
    profile.map(([x, radius, y]) =>
      Array.from({ length: segments }, (_, i): Point => {
        const angle = (i / segments) * Math.PI * 2;
        return [x, y + Math.cos(angle) * radius, z + Math.sin(angle) * radius];
      }),
    ),
    false,
  );
}

function airfoilRing(section: Section, vertical: boolean, side: 1 | -1): Point[] {
  const [x, y, z] = section.at;
  const place = ([position, half]: readonly [number, number], sign: 1 | -1): Point => {
    const offset = half * section.thickness * sign;
    const along = x - position * section.chord;
    return vertical ? [along, y, offset] : [along, y + offset, z * side];
  };
  const upper = AIRFOIL.map((point) => place(point, 1));
  const lower = AIRFOIL.slice(1, -1)
    .reverse()
    .map((point) => place(point, -1));
  return [...upper, ...lower];
}

function surface(sections: readonly Section[], side: 1 | -1, vertical = false): BufferGeometry {
  return loft(
    sections.map((section) => airfoilRing(section, vertical, side)),
    true,
  );
}

/** Ponto sobre a fuselagem; ângulo 0 é o topo e PI/2 o lado direito. */
function onFuselage(x: number, angle: number, lift = 0.02): Point {
  const index = Math.max(
    1,
    FUSELAGE.findIndex((station) => station[0] <= x),
  );
  const before = FUSELAGE[index - 1];
  const after = FUSELAGE[index];
  if (before === undefined || after === undefined) {
    throw new RangeError('Fuselagem sem estações suficientes');
  }
  const t = (before[0] - x) / (before[0] - after[0]);
  const radius = before[1] + (after[1] - before[1]) * t + lift;
  const center = before[2] + (after[2] - before[2]) * t;
  return [x, center + Math.cos(angle) * radius, Math.sin(angle) * radius];
}

/** Recorte retangular que acompanha a curvatura da fuselagem. */
function patch(x0: number, x1: number, a0: number, a1: number, steps = 6): BufferGeometry {
  const positions: number[] = [];
  const indices: number[] = [];
  for (let i = 0; i <= steps; i += 1) {
    for (let j = 0; j <= steps; j += 1) {
      positions.push(...onFuselage(x0 + ((x1 - x0) * i) / steps, a0 + ((a1 - a0) * j) / steps));
      if (i < steps && j < steps) {
        const a = i * (steps + 1) + j;
        indices.push(a, a + 1, a + steps + 1, a + 1, a + steps + 2, a + steps + 1);
      }
    }
  }
  return buildGeometry(positions, indices);
}

function polyline(points: readonly Point[]): number[] {
  return points.flatMap((point, i) => [...(points[i - 1] ?? []), ...(i > 0 ? point : [])]);
}

function fuselageRing(x: number): number[] {
  return polyline(
    Array.from({ length: 49 }, (_, i) => onFuselage(x, (i / 48) * Math.PI * 2, 0.015)),
  );
}

function buildAircraft(color: (token: string) => Color): Group {
  const aircraft = new Group();
  const skin = new MeshLambertMaterial({ color: color('--color-slate-100'), side: DoubleSide });
  const accent = new MeshLambertMaterial({ color: color('--color-brand-500'), side: DoubleSide });
  const metal = new MeshLambertMaterial({ color: color('--color-slate-300'), side: DoubleSide });
  const glass = new MeshBasicMaterial({ color: color('--color-slate-900'), side: DoubleSide });
  const ink = new MeshBasicMaterial({ color: color('--color-slate-700'), side: BackSide });
  const line = new LineBasicMaterial({ color: color('--color-slate-400') });

  const add = (geometry: BufferGeometry, material: Material, outlined = false): void => {
    aircraft.add(new Mesh(geometry, material));
    if (!outlined) {
      return;
    }
    // Contorno de desenho técnico: casca levemente expandida, vista só por dentro.
    const hull = geometry.clone();
    const position = hull.getAttribute('position');
    const normal = hull.getAttribute('normal');
    for (let i = 0; i < position.count; i += 1) {
      position.setXYZ(
        i,
        position.getX(i) + normal.getX(i) * 0.07,
        position.getY(i) + normal.getY(i) * 0.07,
        position.getZ(i) + normal.getZ(i) * 0.07,
      );
    }
    aircraft.add(new Mesh(hull, ink));
  };

  add(revolve(FUSELAGE), skin, true);

  const details: number[] = [12.4, 7.5, -7, -12].flatMap(fuselageRing);

  for (const side of [1, -1] as const) {
    const wing: Section[] = [
      { at: [5.2, -1.15, 1.2], chord: 7.6, thickness: 1 },
      { at: [2, -0.75, 6.3], chord: 4.3, thickness: 0.55 },
      { at: [-3.4, 0.25, 16.6], chord: 1.7, thickness: 0.2 },
      { at: [-4, 0.7, 17.3], chord: 1.35, thickness: 0.14 },
      { at: [-5, 2.5, 17.7], chord: 0.65, thickness: 0.07 },
    ];
    add(surface(wing, side), skin, true);

    // Linha das superfícies de comando sobre o extradorso.
    const hinge = wing.slice(0, 3).map(({ at, chord, thickness }): Point => [
      at[0] - chord * 0.76,
      at[1] + thickness * 0.22 + 0.03,
      at[2] * side,
    ]);
    details.push(...polyline(hinge));

    add(
      surface(
        [
          { at: [-13.2, 1.1, 0.3], chord: 4, thickness: 0.4 },
          { at: [-16.9, 1.8, 6.3], chord: 1.5, thickness: 0.12 },
        ],
        side,
      ),
      skin,
      true,
    );

    const engineZ = 5.8 * side;
    add(
      revolve(
        [
          [5.3, 0.92, -2.65],
          [5.5, 1.02, -2.65],
          [5.3, 1.14, -2.65],
          [4.2, 1.24, -2.65],
          [2.6, 1.14, -2.65],
          [1.4, 0.88, -2.65],
        ],
        engineZ,
      ),
      skin,
      true,
    );
    add(
      revolve(
        [
          [1.6, 0.7, -2.65],
          [0.4, 0.42, -2.65],
          [-0.3, 0.05, -2.65],
        ],
        engineZ,
      ),
      metal,
    );
    add(
      revolve(
        [
          [5.3, 0.92, -2.65],
          [4.9, 0.9, -2.65],
          [4.8, 0.3, -2.65],
          [5.2, 0.01, -2.65],
        ],
        engineZ,
      ),
      glass,
    );
    // Pilone entre a nacele e o intradorso.
    add(
      loft(
        [
          [
            [4.4, -1.5, engineZ - 0.16],
            [4.4, -1.5, engineZ + 0.16],
            [0.9, -1.8, engineZ + 0.16],
            [0.9, -1.8, engineZ - 0.16],
          ],
          [
            [2.4, -0.75, engineZ - 0.16],
            [2.4, -0.75, engineZ + 0.16],
            [-0.6, -0.85, engineZ + 0.16],
            [-0.6, -0.85, engineZ - 0.16],
          ],
        ],
        true,
      ),
      metal,
    );

    const row = side * 1.33;
    for (let x = 11.2; x > -10.6; x -= 0.62) {
      add(patch(x, x - 0.26, row - side * 0.09, row + side * 0.09, 1), glass);
    }
    for (const x of [13.4, -11.6]) {
      const top = side * 1.02;
      const bottom = side * 1.82;
      const steps = Array.from({ length: 9 }, (_, i) => top + ((bottom - top) * i) / 8);
      details.push(
        ...polyline([
          ...steps.map((angle) => onFuselage(x, angle, 0.025)),
          ...steps.reverse().map((angle) => onFuselage(x - 0.95, angle, 0.025)),
          onFuselage(x, top, 0.025),
        ]),
      );
    }
    // Para-brisa em dois painéis por lado.
    add(patch(17.05, 16.2, side * 0.06, side * 0.58), glass);
    add(patch(16.85, 15.9, side * 0.66, side * 1.08), glass);
  }

  add(
    surface(
      [
        { at: [-10.6, 1.5, 0], chord: 6.6, thickness: 0.55 },
        { at: [-12.4, 2.7, 0], chord: 5.1, thickness: 0.45 },
        { at: [-16.2, 7.8, 0], chord: 2.2, thickness: 0.18 },
      ],
      1,
      true,
    ),
    accent,
    true,
  );

  const lines = new BufferGeometry();
  lines.setAttribute('position', new Float32BufferAttribute(details, 3));
  aircraft.add(new LineSegments(lines, line));
  return aircraft;
}

/** Plano de referência sob a aeronave. */
function buildGrid(color: (token: string) => Color): LineSegments {
  const points: number[] = [];
  for (let i = -20; i <= 20; i += 5) {
    points.push(i, -6, -20, i, -6, 20, -20, -6, i, 20, -6, i);
  }
  const geometry = new BufferGeometry();
  geometry.setAttribute('position', new Float32BufferAttribute(points, 3));
  return new LineSegments(geometry, new LineBasicMaterial({ color: color('--color-slate-200') }));
}

/**
 * Monta a aeronave em `host`. Desenha somente quando a vista, o tamanho ou o arraste
 * mudam: sem animação contínua. Lança erro se o WebGL não estiver disponível.
 */
export function mountAircraft(host: HTMLElement): AircraftSceneHandle {
  const styles = getComputedStyle(host);
  const color = (token: string): Color =>
    new Color(styles.getPropertyValue(token).trim() || '#566169');

  const renderer = new WebGLRenderer({ antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  const canvas = renderer.domElement;
  canvas.style.cssText = 'display:block;width:100%;height:100%;cursor:grab;touch-action:pan-y';
  host.append(canvas);

  const scene = new Scene();
  const camera = new OrthographicCamera(-1, 1, 1, -1, 1, 200);
  const sun = new DirectionalLight(0xffffff, 2.1);
  // A luz segue a câmera para que as quatro vistas tenham o mesmo modelado.
  sun.position.set(-18, 34, 24);
  camera.add(sun);
  scene.add(camera, new AmbientLight(0xffffff, 1.5), buildGrid(color), buildAircraft(color));

  const orbit: Orbit = { ...VIEWS.perspective };
  let frame = 0;
  const point = new Vector3();

  const draw = (): void => {
    const width = host.clientWidth;
    const height = host.clientHeight;
    if (width === 0 || height === 0) {
      return;
    }
    const flat = Math.cos(orbit.elevation);
    camera.position.set(
      Math.cos(orbit.azimuth) * flat * 80,
      Math.sin(orbit.elevation) * 80,
      Math.sin(orbit.azimuth) * flat * 80,
    );
    camera.lookAt(0, 0, 0);
    camera.updateMatrixWorld();

    let left = Infinity;
    let right = -Infinity;
    let bottom = Infinity;
    let top = -Infinity;
    for (const extreme of EXTREMES) {
      point.copy(extreme).applyMatrix4(camera.matrixWorldInverse);
      left = Math.min(left, point.x);
      right = Math.max(right, point.x);
      bottom = Math.min(bottom, point.y);
      top = Math.max(top, point.y);
    }
    const scale = Math.max((right - left) / width, (top - bottom) / height) * 1.16;
    const centerX = (left + right) / 2;
    const centerY = (bottom + top) / 2;
    camera.left = centerX - (width * scale) / 2;
    camera.right = centerX + (width * scale) / 2;
    camera.bottom = centerY - (height * scale) / 2;
    camera.top = centerY + (height * scale) / 2;
    camera.updateProjectionMatrix();
    renderer.render(scene, camera);
  };

  const setView = (view: AircraftView): void => {
    cancelAnimationFrame(frame);
    const from = { ...orbit };
    const to = VIEWS[view];
    // Menor arco entre os azimutes, para não girar mais que meia volta.
    const turn =
      ((((to.azimuth - from.azimuth + Math.PI) % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI)) -
      Math.PI;
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) {
      Object.assign(orbit, to);
      draw();
      return;
    }
    const start = performance.now();
    const step = (now: number): void => {
      const t = Math.min(1, Math.max(0, now - start) / TRANSITION_MS);
      const eased = 1 - (1 - t) ** 3;
      orbit.azimuth = from.azimuth + turn * eased;
      orbit.elevation = from.elevation + (to.elevation - from.elevation) * eased;
      draw();
      if (t < 1) {
        frame = requestAnimationFrame(step);
      }
    };
    frame = requestAnimationFrame(step);
  };

  const drag = (event: PointerEvent): void => {
    if (!canvas.hasPointerCapture(event.pointerId)) {
      return;
    }
    orbit.azimuth += event.movementX * 0.008;
    orbit.elevation = Math.min(
      MAX_ELEVATION,
      Math.max(-0.35, orbit.elevation + event.movementY * 0.008),
    );
    draw();
  };
  const grab = (event: PointerEvent): void => {
    cancelAnimationFrame(frame);
    canvas.setPointerCapture(event.pointerId);
  };
  canvas.addEventListener('pointerdown', grab);
  canvas.addEventListener('pointermove', drag);

  const observer = new ResizeObserver(() => {
    renderer.setSize(host.clientWidth, host.clientHeight, false);
    draw();
  });
  observer.observe(host);

  return {
    setView,
    dispose(): void {
      cancelAnimationFrame(frame);
      observer.disconnect();
      scene.traverse((object) => {
        if (object instanceof Mesh || object instanceof LineSegments) {
          object.geometry.dispose();
          object.material.dispose();
        }
      });
      renderer.dispose();
      renderer.forceContextLoss();
      canvas.remove();
    },
  };
}
