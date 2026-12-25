import type { Household } from "../api/snapshot";
import { floors, height, variation, type Model } from "./model";

const plaster = ["#ffeed5", "#efe4ce", "#e5bea3", "#f8f6ef", "#efcab6", "#ffdda4", "#bdd2c9", "#ffd5b0"];
const feature = ["#ba6040", "#537e7b", "#844b37", "#3b566c", "#daa060", "#736654"];
const stone = "#f9f1dd", metal = "#36424a";

function planter(m: Model, x: number, y: number, z: number, width: number) {
  m.box(x, y + 0.1, z, width, 0.21, 0.33, "#b76640");
  for (let j = -1; j <= 1; j++)
    m.leaf(x + width * 0.31 * j, y + 0.28, z, width / 2, 0.46, 0.41, j ? "#658342" : "#9ca93a");
}

function awning(m: Model, x: number, y: number, z: number, side: number, width: number, fabric: string) {
  const strip = width / 9;
  for (let k = -4; k <= 4; k++) {
    const color = k % 2 ? "#fff5d9" : fabric;
    m.box(x + k * strip, y, z + side * 0.38, 0.83, 0.055, strip, color, Math.PI / 2, 0.32 * side);
    m.box(x + k * strip, y - 0.19, z + side * 0.76, strip, 0.16, 0.045, color);
  }
}

function terrace(m: Model, x: number, y: number, z: number, side: number, width: number, i: number) {
  m.box(x, y, z, width, 0.15, 0.83, stone);
  const rail = z + side * 0.38;
  m.box(x, y + 0.55, rail, width, 0.065, 0.07, metal);
  m.box(x, y + 0.19, rail, width, 0.052, 0.05, metal);
  for (let k = 0; k <= 8; k++)
    m.box(x + (width - 0.07) * (k / 8 - 0.5), y + 0.29, rail, 0.048, 0.54, 0.05, metal);
  for (const sign of [-1, 1])
    m.box(x + sign * (width / 2 - 0.04), y + 0.55, z, 0.06, 0.065, 0.8, metal);
  if (i % 3) planter(m, x + width / 4, y + 0.08, z, 0.86);
}

function roof(m: Model, x: number, y: number, z: number, i: number, wall: string, w: number, d: number) {
  const flip = i % 2 ? -1 : 1;
  m.box(x, y + 0.04, z, w + 0.25, 0.16, d + 0.25, stone);
  m.paving(x, y + 0.13, z, w, 0.05, d, i % 3 ? "#e3d5bd" : "#c4c8c0");
  for (const s of [-1, 1]) {
    m.box(x, y + 0.28, z + s * d / 2, w + 0.1, 0.32, 0.13, stone);
    m.box(x + s * w / 2, y + 0.28, z, 0.13, 0.32, d, stone);
  }
  const rx = x - (w / 2 - 1.14) * flip, rz = z - 0.83;
  if (i % 4 !== 1) {
    m.wall(rx, y + 0.81, rz, 1.78, 1.35, 1.64, wall);
    m.box(rx, y + 1.54, rz, 2, 0.14, 1.84, stone);
    m.box(rx + 0.23, y + 0.76, rz + 0.83, 0.57, 1.19, 0.05, "#785343");
    m.window(rx - 0.45, y + 1.04, rz + 0.83, 0.5, 0.45, 0.05, "#ffffff");
  }
  if (i % 5 !== 2) {
    const tx = x + flip * (w / 2 - 0.81), tz = z - 0.99;
    const tank = ["#416a81", "#253344", "#407dae", "#ede9d2"][i % 4]!;
    m.box(tx, y + 0.24, tz, 1.24, 0.18, 1.22, "#9e9382");
    m.drum(tx, y + 0.84, tz, 1.05, 1.05, 1.05, tank);
    for (let k = 0; k < 4; k++) m.drum(tx, y + 0.47 + k * 0.25, tz, 1.11, 0.085, 1.11, tank);
    m.drum(tx, y + 1.4, tz, 0.48, 0.09, 0.48, metal);
    m.box(tx, y + 0.39, tz + 0.7, 0.06, 0.38, 0.06, "#697d84");
  }
  if (i % 3 === 1) {
    const pitch = (w - 0.51) / 3;
    for (let j = -1; j <= 1; j++) {
      m.solar(x + j * pitch, y + 0.5, z + 0.92, 1.51, 0.09, pitch - 0.04, "#ffffff", Math.PI / 2, 0.23);
      m.box(x + j * pitch, y + 0.39, z + 0.29, 0.08, 0.46, 0.08, metal);
    }
  } else if (i % 4 === 0) {
    const span = w - 0.78;
    for (const s of [-1, 1]) for (const t of [-1, 1])
      m.box(x + s * span / 2, y + 0.94, z + 1 + t * 0.7, 0.1, 1.6, 0.1, "#88543b");
    for (let j = -5; j <= 5; j++)
      m.box(x + span * j / 10, y + 1.76, z + 1, span / 17, 0.13, 1.72, "#a66640");
    for (const s of [-1, 1]) m.box(x, y + 1.64, z + 1 + s * 0.7, span + 0.24, 0.13, 0.1, "#704532");
  } else {
    planter(m, x - flip * 0.77, y + 0.16, z + 1.44, 1.34);
  }
}

export function buildHouse(m: Model, home: Household, i: number) {
  const {x, z} = home;
  const count = floors(i);
  const wall = plaster[Math.floor(variation(i + 50) * plaster.length)]!;
  const trim = feature[Math.floor(variation(i + 75) * feature.length)]!;
  const w = 4.73 + variation(i + 23) * 0.93;
  const d = 3.83 + variation(i + 65) * 0.64;
  const street = Math.sign(z - Math.round(z / 16) * 16);
  const bay = i % 2 ? -1 : 1;
  const step = count > 1 && i % 3 !== 0 ? 1.45 : 0;
  m.shade(x, 0.028, z, 9.2, 1, 8.05, "#ffffff");
  m.box(x, 0.08, z, w + 0.36, 0.16, d + 0.36, "#988675");
  for (let level = 0; level < count; level++) {
    const recess = level === count - 1 ? step : 0;
    const width = w - recess;
    const cx = x + bay * recess * 0.5;
    const base = 0.16 + level * 2.05;
    m.wall(cx, base + 1.025, z, width, 2.05, d, wall);
    m.box(cx, base + 2, z, width + 0.16, 0.12, d + 0.15, stone);
    const window = (i + level) % 3 ? m.litWindow : m.window;
    for (const s of [-1, 1]) {
      // Side windows, projecting sills and external air-conditioning units.
      const side = cx + s * (width / 2 + 0.021);
      for (const t of [-1, 1]) {
        window(side, base + 1.09, z + t * 0.97, 0.97, 1.04, 0.065, "#ffffff", Math.PI / 2);
        m.box(side, base + 0.54, z + t * 0.97, 0.25, 0.075, 1.14, stone);
      }
      if ((level + i + s) % 4 === 0) {
        m.box(side + s * 0.16, base + 0.36, z - 0.98, 0.34, 0.45, 0.79, "#dbd6c7");
        m.tire(side + s * 0.35, base + 0.37, z - 0.96, 0.32, 0.04, 0.32, "#626b66", 0, Math.PI / 2);
      }
      const face = z + s * d / 2;
      const balcony = s === street && level > 0 && i % 4 !== 1;
      const door = !level && s === street;
      const paneWidth = (width - 1.32) / 2;
      for (const t of [-1, 1]) {
        const px = cx + t * width * 0.24;
        if (door && t === bay) {
          m.box(px, base + 0.86, face + s * 0.04, 1.42, 1.76, 0.13, trim);
          for (let k = -3; k <= 3; k++)
            m.box(px + k * 0.16, base + 0.8, face + s * 0.12, 0.145, 1.58, 0.055, "#694732");
          m.box(px + 0.29, base + 0.8, face + s * 0.18, 0.045, 0.39, 0.05, "#ecd597");
          m.box(px, 0.083, face + s * 0.47, 1.65, 0.16, 0.71, "#d5c9b8");
          m.box(px, 1.94, face + s * 0.32, 1.88, 0.13, 0.77, trim);
        } else {
          window(px, base + (balcony ? 0.9 : 1.12), face + s * 0.046,
            paneWidth, balcony ? 1.63 : 1.11, 0.1, "#ffffff");
          if (!balcony) m.box(px, base + 0.53, face + s * 0.08, paneWidth + 0.15, 0.08, 0.26, stone);
        }
      }
      if (balcony) terrace(m, cx, base, face + s * 0.34, s, width, i + level);
      if (door && i % 3 === 0) {
        awning(m, cx - bay * width * 0.24, base + 1.75, face, s, paneWidth + 0.28,
          ["#cc4e31", "#16807a", "#d8942e", "#28557d"][i % 4]!);
      }
      if (level === 1 && i % 5 === 2 && s === street) {
        for (let k = 0; k < 7; k++) {
          const px = cx + bay * (width * 0.25 + 0.11 * k);
          m.leaf(px, base + 0.32, face + s * 0.72, 0.55, 0.89, 0.62, "#446b22");
          m.leaf(px, base + 0.48 - variation(i + k) * 0.47, face + s * 0.91, 0.45, 0.55, 0.44,
            k % 2 ? "#e55278" : "#b52b5b");
        }
      }
      if (i % 4 === 1 && s === street) {
        for (let k = -2; k <= 2; k++)
          m.box(cx + k * 0.13, base + 1, face + s * 0.12, 0.072, 2.05, 0.35, trim);
      } else if (i % 4 === 0 && s === street) {
        m.box(cx - bay * (width / 2 - 0.26), base + 1, face + s * 0.15, 0.51, 2.05, 0.46, trim);
      }
    }
    if (level === count - 2 && step) {
      const tx = x - bay * (w / 2 - step / 2);
      planter(m, tx, base + 2.07, z + 0.64, 1.17);
      m.box(tx - bay * 0.69, base + 2.28, z, 0.12, 0.48, d, stone);
    }
  }
  roof(m, x + bay * step / 2, height(i), z, i, wall, w - step, d);
}
