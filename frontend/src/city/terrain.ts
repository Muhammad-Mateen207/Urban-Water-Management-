import type { Household } from "../api/snapshot";
import { buildHouse } from "./houses";
import { primitives, variation, type Model } from "./model";
import { block, tree } from "./streets";
import { offices, park, school } from "./civic";

export type Site = readonly [number, number];

function sailboat(m: Model, x: number, z: number, angle: number, color: string) {
  m.leaf(x, -1.09, z, 2.26, 1.29, 6.76, "#f6f4e8", angle);
  m.car(x, -0.62, z, 4.45, 0.4, 1.64, color, angle + Math.PI / 2);
  m.box(x, -0.38, z, 1.25, 0.18, 2.74, "#faf6ee", angle);
  m.drum(x, 2.6, z, 0.085, 6.45, 0.085, "#947967");
  m.sail(x, 0, z, 2.53, 5.69, 1, "#fffdf6", angle + Math.PI / 2);
  m.sail(x, 0.14, z, 1.86, 4.36, 1, color, angle - Math.PI / 2);
}

function pier(m: Model, x: number, z: number) {
  m.box(x, -0.33, z + 3.7, 1.83, 0.34, 9, "#825535");
  for (let i = 0; i < 24; i++)
    m.box(x, -0.13, z - 0.64 + i * 0.38, 1.9, 0.09, 0.36, i % 3 ? "#bc8554" : "#aa7245");
  for (const s of [-1, 1]) {
    for (let j = 0; j < 4; j++) {
      m.drum(x + s * 0.82, -0.65, z + j * 2.64, 0.25, 1.92, 0.25, "#795138");
      m.drum(x + s * 0.82, 0.32, z + j * 2.64, 0.26, 0.08, 0.26, "#efe1c7");
    }
    m.leaf(x + s * 2.22, -1.05, z + 5.4, 1.84, 1.04, 5.21, "#ffffff");
    m.car(x + s * 2.22, -0.64, z + 5.4, 3.89, 0.18, 1.42, s > 0 ? "#d26a43" : "#19628d", Math.PI / 2);
    m.box(x + s * 2.22, -0.47, z + 5.2, 1.16, 0.21, 2.23, "#f6efdd");
    m.car(x + s * 2.22, -0.21, z + 5, 1.45, 0.59, 1.09, "#244354", Math.PI / 2);
    m.box(x + s * 2.22, 0.12, z + 5, 1.21, 0.1, 1.38, "#fff6e7");
  }
}

function avenue(m: Model, x: number, z: number, occupied: Set<string>, index: number) {
  for (const s of [-1, 1]) {
    for (const across of [true, false]) {
      const dx = across ? s : 0, dz = across ? 0 : s;
      if (occupied.has([x + dx * 18, z + dz * 16].join())) continue;
      const edge = across ? 9 : 8;
      const length = across ? 16 : 18;
      m.paving(x + dx * (edge + 0.68), -0.34, z + dz * (edge + 0.68),
        across ? 1.4 : length, 0.65, across ? length : 1.4, "#eedfc2");
      for (let j = -3; j <= 3; j++) {
        const n = 100 + index * 16 + j * s + dx;
        const along = j * length / 7;
        const px = x + dx * (edge + 1.71) + (across ? 0 : along);
        const pz = z + dz * (edge + 1.71) + (across ? along : 0);
        const jetty = !across && s > 0 && Math.abs(along) < 2 &&
          (z === 64 && Math.abs(x) === 36);
        if (!jetty) {
          if (variation(n) > 0.23) tree(m, px, pz, n, variation(n + 1) > 0.52);
          m.leaf(px, 0.03, pz, 2.02, 1.17, 1.83, n % 2 ? "#658c42" : "#809a34");
        }
        if (n % 3 === 0 && !jetty) {
          for (let k = 0; k < 4; k++) {
            m.leaf(px + dx * 2.7 + Math.sin(k), -1.04, pz + dz * 2.7 + Math.cos(k),
              1.73, 0.88 + variation(n + k), 1.92, k % 2 ? "#948778" : "#726961", k);
          }
        }
      }
    }
  }
}

export function cityModel(homes: Household[]) {
  const m = primitives();
  const sites = new Map<string, Site>();
  for (const home of homes) {
    const site: Site = [18 * Math.round(home.x / 18), 16 * Math.round(home.z / 16)];
    sites.set(site.join(), site);
  }
  const residential = new Set(sites.keys());
  const parks: Site[] = [[-36,0],[0,0],[36,0],[-18,-64]];
  const schools: Site[] = [[-54,-48],[54,-48]];
  const skyline: Site[] = [[-36,-64],[0,-64],[18,-64],[36,-64],[0,-80],[18,-80]];
  const utilities: Site[] = [[-72,-32],[-90,-16],[90,-16]];
  for (const site of [...parks, ...schools, ...skyline, ...utilities]) sites.set(site.join(), site);
  const occupied = new Set(sites.keys());
  const blocks = [...sites.values()];
  blocks.forEach(([x, z], i) => {
    block(m, x, z, i, occupied);
    avenue(m, x, z, occupied, i);
    if (residential.has([x,z].join())) {
      for (const side of [-1,1]) {
        const gx = x + side * 3.6, gz = z - side * 3;
        m.box(gx, .06, gz, 5.8, .12, 4.8, "#8ca973");
        m.paving(gx, .14, gz, .92, .08, 4.8, "#dac8ac");
        tree(m, gx + side * 1.8, gz, i + 12);
      }
    }
  });
  homes.forEach((home, i) => buildHouse(m, home, i));
  parks.forEach(([x,z], i) => park(m,x,z,i));
  schools.forEach(([x,z]) => school(m,x,z));
  skyline.forEach(([x,z],i) => offices(m,x,z,[6,9,7,5,13,10][i]!));
  pier(m, -36, 75);
  pier(m, 36, 75);
  sailboat(m, -52, 75, 0.17, "#dd633f");
  sailboat(m, 9, 87, -0.45, "#167a91");
  sailboat(m, 90, -26, -1.2, "#d77e3e");
  return { m, blocks };
}
