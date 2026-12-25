import type { Household } from "../api/snapshot";
import { buildHouse, primitives, type Model } from "./model";

function tree(m: Model, x: number, z: number, n: number) {
  const palm = n % 4 === 0;
  const h = (palm ? 3.1 : 1.25) + (n % 7) * 0.12;
  m.drum(x, h / 2, z, 0.26, h, 0.26, "#865c3f");
  if (palm) {
    for (let j = 0; j < 8; j++) {
      const angle = j * Math.PI / 4 + n;
      m.crown(x + Math.cos(angle) * 0.75, h, z - Math.sin(angle) * 0.75,
        2.05, 0.37, 0.63, j % 2 ? "#398457" : "#6aab58", angle, -0.34);
    }
  } else {
    const color = ["#499363", "#81b649", "#578f46", "#94bf52", "#569c63"][n % 5]!;
    m.crown(x, h + 0.45, z, 2.2, 2.55, 2.17, color);
    m.crown(x + 0.62, h + 0.04, z - 0.42, 1.65, 1.79, 1.67, color);
  }
}

function quay(m: Model, x: number, z: number, side: number, axis: "x" | "z", i: number) {
  const across = axis === "x";
  const length = across ? 16 : 18;
  const edge = across ? 9 : 8;
  const strip = (offset: number, width: number, y: number, h: number, color: string) =>
    m.box(x + (across ? side * offset : 0), y, z + (across ? 0 : side * offset),
      across ? width : length, h, across ? length : width, color);
  strip(edge + 1.35, 2.7, -0.61, 1.22, "#dacbad");
  strip(edge + 1.3, 1.5, 0.04, 0.09, "#9fc46d");
  strip(edge + 2.65, 0.35, 0.06, 0.27, "#f5e4c7");
  for (let j = 0; j < 5; j++) {
    const along = (j - 2) * length / 5;
    tree(m, x + (across ? side * (edge + 1.3) : along),
      z + (across ? along : side * (edge + 1.3)), i * 5 + j);
  }
}

function block(m: Model, x: number, z: number, n: number, occupied: Set<string>) {
  const { box } = m;
  box(x, -0.79, z, 18, 1.18, 16, "#586672");
  box(x, -0.1, z, 14.1, 0.2, 12.1, "#ccbfab");
  box(x, 0, z, 13.1, 0.025, 11.1, "#aec578");
  for (const sign of [-1, 1]) {
    const right = occupied.has([x + 18 * sign, z].join());
    const bottom = occupied.has([x, z + 16 * sign].join());
    if (!right) quay(m, x, z, sign, "x", n);
    if (!bottom) quay(m, x, z, sign, "z", n + 1);
    // Paint each shared road once, at the seam between two blocks.
    if (sign === 1 && right) {
      for (let j = -2; j <= 2; j++)
        box(x + 9, -0.18, z + j * 2.1, 0.11, 0.025, 1.14, "#f8eac7");
      for (let j = -2; j <= 2; j++)
        box(x + 9 + j * 0.61, -0.18, z + 5.55, 0.32, 0.025, 0.95, "#eeece1");
    }
    if (sign === 1 && bottom) {
      for (let j = -2; j <= 2; j++)
        box(x + j * 2.3, -0.18, z + 8, 1.22, 0.025, 0.11, "#f8eac7");
      for (let j = -2; j <= 2; j++)
        box(x - 6.51, -0.18, z + 8 + j * 0.61, 0.86, 0.025, 0.32, "#eeece1");
    }
    tree(m, x + sign * 6.53, z + sign * 5.48, n * 3 + sign + 1);
    tree(m, x - sign * 6.54, z, n * 4 + 2);
    tree(m, x, z + sign * 5.45, n * 5);
  }
  // Parked compact cars, purely scenic.
  if (n % 3 && occupied.has([x, z + 16].join())) {
    const paint = ["#fcf8e9", "#ef9455", "#69aaba", "#f3c653"][n % 4]!;
    box(x + 2, 0.12, z + 7.05, 2.32, 0.55, 1.03, paint);
    box(x + 1.88, 0.56, z + 7.05, 1.41, 0.44, 0.91, "#375160");
    box(x + 1.88, 0.8, z + 7.05, 1.16, 0.09, 0.95, paint);
  }
}

export function cityModel(homes: Household[]) {
  const m = primitives();
  const sites = homes.map(h => [18 * Math.round(h.x / 18), 16 * Math.round(h.z / 16)] as const);
  const occupied = new Set(sites.map(site => site.join()));
  const built = new Set<string>();
  for (const [x, z] of sites) {
    if (!built.has([x, z].join())) block(m, x, z, built.size, occupied);
    built.add([x, z].join());
  }
  homes.forEach((home, i) => buildHouse(m, home, i));
  // Short jetties and the moored boats define the waterfront.
  for (const [x, z] of [[-11, 43], [10, 43], [32, 27], [-35, 27], [50, 11]] as const) {
    m.box(x, -0.32, z + 3, 1.73, 0.25, 7, "#bc8956");
    for (const side of [-1, 1]) {
      for (const dz of [0, 3, 6]) m.drum(x + side * 0.77, -0.68, z + dz, 0.23, 1.59, 0.23, "#795138");
      m.crown(x + side * 2.2, -0.99, z + 3.5, 1.76, 1.11, 5.23, "#ffffff");
      m.box(x + side * 2.2, -0.46, z + 3.5, 1.04, 0.22, 2.52, "#3e7994");
      m.box(x + side * 2.2, -0.25, z + 3.6, 0.93, 0.22, 1.37, "#fafbf8");
    }
  }
  return m;
}
