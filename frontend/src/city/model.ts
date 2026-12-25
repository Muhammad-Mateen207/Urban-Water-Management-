import type { Household, Zone } from "../api/snapshot";

export type Part = {
  x: number; y: number; z: number;
  w: number; h: number; d: number;
  color: string; yaw: number; tilt: number;
};

// All sizes are illustrative scene units. Instances share one geometry per shape.
export function primitives() {
  const boxes: Part[] = [], foliage: Part[] = [], cylinders: Part[] = [];
  const factory = (parts: Part[]) => (
    x: number, y: number, z: number, w: number, h: number, d: number,
    color: string, yaw = 0, tilt = 0,
  ) => { parts.push({ x, y, z, w, h, d, color, yaw, tilt }); };
  return { boxes, foliage, cylinders, box: factory(boxes), crown: factory(foliage), drum: factory(cylinders) };
}
export type Model = ReturnType<typeof primitives>;

export const accents: Record<Zone, string> = {
  Lyari: "#ee8052", Orangi: "#138c82", "Gulshan-e-Iqbal": "#5274df",
};
const facades = ["#f8e6c6", "#f9f1df", "#efd2ae", "#fff9ed", "#f7cfae", "#eddfc7"];
export const height = (i: number) => 3 + ((i * 37 + (i % 7) * 13) % 5 % 3) * 2.25;

export function buildHouse({ box, drum }: Model, home: Household, i: number) {
  const { x, z, zone } = home;
  const h = height(i);
  const wall = facades[(i * 31 + i % 5) % facades.length]!;
  const trim = i % 3 === 0 ? accents[zone] : "#fff6e8";
  const pane = i % 2 ? "#416075" : "#486b7a";
  const w = 5.1 + (i % 3) * 0.32;
  const d = 4.35 + (i % 4) * 0.19;
  // Ground level is y=0. Plinth, shaded façade, lintels, balconies and parapet.
  box(x, 0.12, z, w + 0.38, 0.24, d + 0.38, "#b1a895");
  box(x, h / 2, z, w, h, d, wall);
  box(x, h, z, w + 0.24, 0.24, d + 0.24, trim);
  box(x, h + 0.13, z, w - 0.34, 0.05, d - 0.34, "#d2c4af");
  for (const side of [-1, 1]) {
    box(x, h + 0.24, z + side * d / 2, w, 0.24, 0.13, "#fff5dc");
    box(x + side * w / 2, h + 0.24, z, 0.13, 0.24, d, "#fff5dc");
    const front = z + side * (d / 2 + 0.02);
    box(x, 0.94, front, 0.97, 1.88, 0.09, "#785844");
    for (let floor = 0; floor < h - 1; floor += 2.25) {
      const y = floor + 1.39;
      for (const sign of [-1, 1]) {
        box(x + sign * 1.65, y, front, 1.13, 1.08, 0.09, pane);
        box(x + side * (w / 2 + 0.02), y, z + sign * 1.15, 0.1, 1, 1.14, pane);
      }
      if (floor > 0) {
        box(x, y, front, 1.1, 1.42, 0.08, pane);
        box(x, y - 0.72, front + side * 0.25, w * 0.9, 0.17, 0.65, "#fff2da");
        box(x, y - 0.39, front + side * 0.55, w * 0.9, 0.42, 0.12, trim);
      } else {
        box(x, 2.01, front + side * 0.28, 1.55, 0.14, 0.7, trim);
      }
    }
  }
  if (i % 4 !== 1) {
    const rx = x - 1.23, rz = z - 0.87;
    box(rx, h + 0.83, rz, 1.85, 1.4, 1.67, wall);
    box(rx, h + 1.57, rz, 2, 0.15, 1.84, "#fff4df");
    box(rx + 0.25, h + 0.74, rz + 0.85, 0.6, 1.16, 0.06, pane);
  }
  if (i % 3 !== 1) {
    const tx = x + 1.29, tz = z + (i % 2 ? 0.96 : -0.96);
    drum(tx, h + 0.7, tz, 1.1, 1.08, 1.1, "#39799a");
    drum(tx, h + 1.27, tz, 1.15, 0.11, 1.15, "#75acc1");
  }
  if (i % 4 === 1) {
    for (let panel = -1; panel <= 1; panel++)
      box(x + panel * 1.29, h + 0.38, z, 1.22, 0.14, 2.18, "#3b586f");
  }
}
