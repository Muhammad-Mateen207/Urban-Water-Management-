import { BufferGeometry, CanvasTexture, Float32BufferAttribute, SRGBColorSpace } from "three";
import { variation, type Shape } from "./model";

// A tapered shell with rounded corners and narrow highlights on each shoulder.
export function bodyShell() {
  const points: number[] = [];
  const triangles: number[] = [];
  const rings = [[-0.5,0.93,0.93],[-0.36,1,1],[0.3,0.88,0.92],[0.5,0.76,0.84]] as const;
  const sides = 12;
  for (const [y, length, width] of rings) {
    for (let corner = 0; corner < 4; corner++) {
      const cx = corner === 0 || corner === 3 ? 0.423 : -0.423;
      const cz = corner < 2 ? 0.35 : -0.35;
      for (let j = 0; j < 3; j++) {
        const a = (corner + j / 2) * Math.PI / 2;
        points.push((cx + 0.077 * Math.cos(a)) * length, y, (cz + 0.15 * Math.sin(a)) * width);
      }
    }
  }
  for (let i = 0; i < sides; i++) {
    const next = (i + 1) % sides;
    for (let level = 0; level < rings.length - 1; level++) {
      const a = level * sides + i, b = level * sides + next;
      triangles.push(a, a + sides, b, b, a + sides, b + sides);
    }
    const top = sides * (rings.length - 1);
    if (i && next) triangles.push(top, top + next, top + i, 0, i, next);
  }
  const shell = new BufferGeometry();
  shell.setAttribute("position", new Float32BufferAttribute(points, 3));
  shell.setIndex(triangles);
  shell.computeVertexNormals();
  return shell;
}

type Brush = CanvasRenderingContext2D;

// Original procedural material tiles. Mipmaps keep lines stable at city scale.
function tile(size: number, paint: (ctx: Brush, size: number) => void) {
  const surface = document.createElement("canvas");
  surface.width = surface.height = size;
  const ctx = surface.getContext("2d")!;
  paint(ctx, size);
  const texture = new CanvasTexture(surface);
  texture.colorSpace = SRGBColorSpace;
  texture.anisotropy = 4;
  return texture;
}

function grain(ctx: Brush, size: number, strength: number) {
  const pixels = ctx.getImageData(0, 0, size, size);
  for (let i = 0; i < pixels.data.length; i += 4) {
    const dust = (variation(i) - 0.5) * strength;
    for (let c = i; c < i + 3; c++) pixels.data[c] = pixels.data[c]! + dust;
  }
  ctx.putImageData(pixels, 0, 0);
}

function glass(ctx: Brush, warm: boolean) {
  const glass = ctx.createLinearGradient(0, 0, 32, 128);
  glass.addColorStop(0, warm ? "#f49242" : "#182632");
  glass.addColorStop(0.28, warm ? "#ffe5ac" : "#47728a");
  glass.addColorStop(0.59, warm ? "#ffcb70" : "#8ba3a9");
  glass.addColorStop(0.62, warm ? "#ffa446" : "#44626b");
  glass.addColorStop(1, warm ? "#a75b28" : "#142932");
  ctx.fillStyle = "#242e38";
  ctx.fillRect(0, 0, 128, 128);
  ctx.fillStyle = glass;
  ctx.fillRect(6, 7, 116, 114);
  ctx.fillStyle = "#fff0cc55";
  for (const x of [7, 11, 15, 108, 112, 116]) ctx.fillRect(x, 7, 3, 113);
  ctx.fillStyle = "#1b2c36";
  ctx.fillRect(62, 4, 5, 120);
  ctx.fillRect(3, 26, 122, 4);
  ctx.fillStyle = "#ffffff88";
  ctx.fillRect(67, 32, 1.8, 84);
}

export function textureFor(shape: Shape, evening: boolean) {
  switch (shape) {
    case "window": case "litWindow":
      return tile(128, ctx => glass(ctx, shape === "litWindow" && evening));
    case "road": case "paving": case "wall":
      return tile(shape === "wall" ? 256 : 512, (ctx, s) => {
        const road = shape === "road";
        const gradient = ctx.createLinearGradient(0, 0, 0, s);
        gradient.addColorStop(0, road ? "#afafaf" : "#cfc9c2");
        gradient.addColorStop(0.1, "#f9f9f9");
        gradient.addColorStop(0.87, "#f8f7f5");
        gradient.addColorStop(1, road ? "#afafaf" : "#c5bdb5");
        ctx.fillStyle = gradient;
        ctx.fillRect(0, 0, s, s);
        if (shape === "paving") {
          ctx.fillStyle = "#75655788";
          for (let i = 0; i < s; i += 32) {
            ctx.fillRect(0, i, s, 1.4);
            ctx.fillRect(i, 0, 1.4, s);
          }
        }
        if (road) {
          for (const x of [11, 38, s - 38, s - 11]) {
            ctx.fillStyle = "#1f202320";
            ctx.fillRect(x - 5, 62, 10, s - 124);
            ctx.fillRect(62, x - 5, s - 124, 10);
          }
        }
        grain(ctx, s, road ? 76 : 32);
      });
    case "solar":
      return tile(128, ctx => {
        ctx.fillStyle = "#c2ced4";
        ctx.fillRect(0, 0, 128, 128);
        ctx.fillStyle = "#213e62";
        for (let x = 2; x < 126; x += 21) {
          for (let y = 2; y < 126; y += 14) ctx.fillRect(x, y, 20, 13.2);
        }
      });
    case "shade": case "pool":
      return tile(128, ctx => {
        const shade = ctx.createRadialGradient(64, 64, 5, 64, 64, 64);
        shade.addColorStop(0, "#201318bb");
        shade.addColorStop(0.65, "#20131860");
        shade.addColorStop(1, "#20131800");
        if (shape === "pool") {
          const pool = ctx.createRadialGradient(64, 64, 0, 64, 64, 64);
          pool.addColorStop(0, "#ffc663a0");
          pool.addColorStop(0.42, "#ffab424f");
          pool.addColorStop(1, "#ff982100");
          ctx.fillStyle = pool;
          ctx.fillRect(0, 0, 128, 128);
          return;
        }
        ctx.fillStyle = shade;
        ctx.fillRect(0, 0, 128, 128);
      });
    default: return null;
  }
}

// A single curved frond with cut leaflets, repeated radially around each palm.
export function palmLeaf() {
  const points: number[] = [];
  const y = (x: number) => x * (1 - 1.4 * x);
  for (let i = 0; i < 9; i++) {
    const a = i / 9, b = a + 1 / 9;
    for (const side of [-1, 1]) {
      const z = side * Math.sin(Math.PI * (0.07 + a * 0.95)) / 2;
      points.push(a, y(a), 0, b, y(b), 0, b + 0.05, y(b) - 0.14, z,
        a, y(a), 0, b + 0.05, y(b) - 0.14, z, a + 0.055, y(a) - 0.09, z);
    }
  }
  const geometry = new BufferGeometry();
  geometry.setAttribute("position", new Float32BufferAttribute(points, 3));
  geometry.computeVertexNormals();
  return geometry;
}
