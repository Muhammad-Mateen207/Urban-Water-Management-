import type { Zone } from "../api/snapshot";

export type Part = {
  x: number; y: number; z: number;
  w: number; h: number; d: number;
  color: string; yaw: number; tilt: number;
};

// Stable visual variation, independent of the research seed and household attributes.
export function variation(key: number) {
  const sample = Math.sin(key * 78.233 + 36.41) * 43758.5453;
  return sample - Math.floor(sample);
}

export const accents: Record<Zone, string> = {
  Tidewick: "#ee8052", Fernquay: "#138c82", "Alderhaven": "#5274df",
};

export const floors = (i: number) => {
  const t = variation(i + 155);
  return t < 0.19 ? 1 : t < 0.64 ? 2 : t < 0.93 ? 3 : 4;
};
export const height = (i: number) => 0.16 + floors(i) * 2.05;

const shapes = ["box", "wall", "window", "solar", "drum", "leaf", "frond", "road", "paving",
  "car", "tire", "lamp", "shade", "sail", "litWindow", "pool"] as const;
export type Shape = typeof shapes[number];

function batch() {
  const parts: Part[] = [];
  function add(x: number, y: number, z: number, w: number, h: number, d: number,
    color: string, yaw = 0, tilt = 0) {
    parts.push({ x, y, z, w, h, d, color, yaw, tilt });
  }
  return Object.assign(add, { parts });
}

export function primitives() {
  return Object.fromEntries(shapes.map(shape => [shape, batch()])) as Record<Shape, ReturnType<typeof batch>>;
}
export type Model = ReturnType<typeof primitives>;
