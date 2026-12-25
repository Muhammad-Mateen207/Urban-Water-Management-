import { variation, type Model } from "./model";

export function tree(m: Model, x: number, z: number, n: number, palm = false) {
  const h = (palm ? 3.1 : 1.25) + variation(n) * (palm ? 2.15 : 0.71);
  m.shade(x, 0.039, z, 3.5, 1, 3.5, "#ffffff");
  m.drum(x, h / 2, z, 0.21, h, 0.21, "#806044");
  if (palm) {
    for (let j = 0; j < 11; j++) {
      const yaw = j * 2.4 + n;
      const span = 1.4 + variation(n + j) * 0.9;
      m.frond(x, h - 0.08, z, span, 1.23, 0.65, ["#527d38","#216449","#7aa73d"][j % 3]!, yaw, (j % 3) * 0.33 - 0.1);
    }
  } else {
    const palette = n % 5 === 0 ? ["#a14c59", "#d45d62", "#fa886d"] :
      n % 2 ? ["#246144", "#428548", "#80ab47"] : ["#476e35","#86a63f","#b4c952"];
    for (let k = 0; k < 7; k++) {
      const a = k * 2.4 + n;
      const r = 1.14 + variation(k + n) * 0.58;
      m.leaf(x + 0.63 * Math.sin(a), h + k * 0.16, z + 0.63 * Math.cos(a),
        r, r * 1.14, r, palette[Math.floor(k / 3)]!, a);
    }
  }
}

function lantern(m: Model, x: number, z: number, side: number) {
  const paint = "#354456";
  m.drum(x, 0.28, z, 0.19, 0.56, 0.19, paint);
  m.drum(x, 1.75, z, 0.094, 3.5, 0.094, paint);
  m.box(x + side * 0.52, 3.55, z, 1.17, 0.085, 0.085, paint, 0, side * 0.18);
  m.box(x + side * 1.07, 3.65, z, 0.64, 0.13, 0.25, paint);
  m.lamp(x + side * 1.07, 3.57, z, 0.56, 0.07, 0.22, "#fff0bd");
  m.pool(x + side * 1.07, -0.139, z, 5.8, 1, 6.2, "#ffffff");
}

// Street furniture only. The parked vehicles have no connection to delivery plans.
function vehicle(m: Model, x: number, z: number, yaw: number, n: number) {
  const paint = ["#dc3726","#e6e3d6","#4988b1","#ffb122","#f2f3f4","#389588","#b9c9cc"][n % 7]!;
  const dark = "#232f3e";
  const van = n % 5 === 1;
  const taxi = n % 7 === 3;
  const part = (emit: Model["box"], along: number, up: number, across: number,
    length: number, height: number, width: number, color: string, tilt = 0) =>
    emit(x + along * Math.cos(yaw) + across * Math.sin(yaw), up - 0.2,
      z - along * Math.sin(yaw) + across * Math.cos(yaw), length, height, width, color, yaw, tilt);
  part(m.shade, 0, 0.046, 0, 4.3, 1, 2.3, "#ffffff");
  part(m.car, 0, 0.38, 0, 2.69, 0.37, 1.16, paint);
  part(m.car, -0.13, 0.74, 0, van ? 2.18 : 1.85, van ? 0.65 : 0.46, 1.09, "#426275");
  part(m.car, 0.97, 0.54, 0, 0.66, 0.1, 0.96, paint);
  part(m.box, 1.31, 0.4, 0, 0.05, 0.17, 0.45, dark);
  part(m.box, -1.32, 0.4, 0, 0.05, 0.13, 0.31, "#ffeab2");
  part(m.car, -0.14, van ? 1.08 : 0.99, 0, van ? 1.79 : 1.34, 0.105, 0.96, paint);
  if (taxi) part(m.box, -0.12, 1.1, 0, 0.23, 0.1, 0.53, "#fff3ce");
  for (const s of [-1, 1]) {
    part(m.box, -0.19, 0.72, s * 0.49, 0.084, 0.47, 0.1, dark);
    if (van) part(m.box, -0.81, 0.73, s * 0.478, 0.58, 0.61, 0.14, paint);
    part(m.box, 0, 0.49, s * 0.548, 1.54, 0.05, 0.04, "#c9d1cf");
    part(m.box, 0.55, 0.61, s * 0.58, 0.16, 0.1, 0.15, paint);
    part(m.lamp, 1.32, 0.43, s * 0.36, 0.075, 0.14, 0.29, "#fffbd6");
    part(m.box, -1.32, 0.42, s * 0.35, 0.09, 0.14, 0.31, "#c02314");
    part(m.box, s * 1.34, 0.26, 0, 0.065, 0.095, 0.89, dark);
    for (const t of [-1, 1]) {
      part(m.tire, s * 0.88, 0.22, t * 0.55, 0.44, 0.18, 0.44, "#15191c", Math.PI / 2);
      part(m.tire, s * 0.88, 0.22, t * 0.65, 0.25, 0.025, 0.25, "#bbc2c8", Math.PI / 2);
    }
  }
}

export function block(m: Model, x: number, z: number, n: number, occupied: Set<string>) {
  m.road(x, -0.79, z, 18, 1.18, 16, "#525962");
  m.paving(x, -0.1, z, 14.1, 0.2, 12.1, "#e1d4c0");
  for (const s of [-1, 1]) {
    const eastWest = occupied.has([x + 18 * s, z].join());
    const northSouth = occupied.has([x, z + s * 16].join());
    // Curbs, edge lines and a pair of hard-wearing corner paint bands.
    for (const k of [-1, 1]) {
      for (let j = 0; j < 6; j++) {
        const paint = j % 2 ? "#484747" : "#eec15a";
        m.box(x + s * 7.02, -0.06, z + k * (5.73 - j * 0.5), 0.16, 0.18, 0.49, paint);
        m.box(x + k * (6.72 - j * 0.5), -0.06, z + s * 6.01, 0.49, 0.18, 0.16, paint);
      }
    }
    m.box(x + s * 7.26, -0.181, z, 0.055, 0.016, 9.78, "#dfddc7");
    m.box(x, -0.181, z + s * 6.28, 11.67, 0.016, 0.055, "#dedbcc");
    if (s === 1 && eastWest) {
      for (let j = -2; j <= 2; j++)
        m.box(x + 9, -0.18, z + j * 1.88, 0.095, 0.02, 0.97, "#f9f6e4");
      if (n % 2 === 0) for (let j = -3; j <= 3; j++)
        m.box(x + 9 + j * 0.48, -0.176, z + 5.43, 0.25, 0.023, 0.93, "#f1eee0");
    }
    if (s === 1 && northSouth) {
      for (let j = -2; j <= 2; j++)
        m.box(x + j * 2.21, -0.18, z + 8, 1.17, 0.02, 0.095, "#faf6e9");
      if (n % 2) for (let j = -3; j <= 3; j++)
        m.box(x - 6.46, -0.176, z + 8 + j * 0.48, 0.99, 0.023, 0.25, "#f1eee0");
    }
    if (!eastWest || s === 1) {
      if (variation(n * 3 + s) > 0.33)
        vehicle(m, x + s * 8.15, z + variation(n) * 6 - 3, -s * Math.PI / 2, n + 8);
    }
    if ((!northSouth || s === 1) && n % 4)
      vehicle(m, x + 7 * variation(n * 2) - 3.5, z + s * 7.09, s > 0 ? Math.PI : 0, n);
    tree(m, x + s * 6.38, z + s * 5.26, n * 3 + s + 1, n % 3 === 1);
    tree(m, x - s * 6.37, z, n * 4 + 2, true);
    lantern(m, x + s * 6.74, z - s * 4.45, s);
    m.box(x, 0.18, z + s * 5.37, 1.12, 0.36, 0.58, "#a59374");
    m.leaf(x, 0.52, z + s * 5.37, 1.2, 0.69, 0.71, "#769532");
  }
}
