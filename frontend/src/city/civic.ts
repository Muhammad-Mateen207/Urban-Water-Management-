import type { Model } from "./model";
import { tree } from "./streets";

// Civic scenery occupies dedicated blocks, outside the household picking layer.
export function park(m: Model, x: number, z: number, seed: number) {
  m.box(x, .05, z, 13, .1, 11, "#86a864");
  m.paving(x, .13, z, 13, .07, 1.15, "#dfcbac");
  m.paving(x, .13, z, 1.25, .08, 11, "#dfcbac");
  m.drum(x, .19, z, 4, .16, 4, "#dfd1b3");
  m.drum(x, .30, z, 2.8, .22, 2.8, "#639b9d");
  m.drum(x, .57, z, .55, .65, .55, "#e0d7bf");
  for (const side of [-1, 1]) {
    for (const end of [-1, 1]) {
      tree(m, x + side * 4.2, z + end * 3.5, seed + side + end + 5);
      m.box(x + side * 3.4, .35, z + end * 1.2, 1.6, .32, .5, "#956848");
    }
  }
}

export function school(m: Model, x: number, z: number) {
  m.wall(x - 2.6, 1.85, z - 1.3, 5.7, 3.7, 7, "#c78969");
  m.box(x - 2.6, 3.78, z - 1.3, 6, .24, 7.3, "#f3e6ce");
  for (const y of [1.15, 2.8]) {
    for (let j = -2; j <= 2; j++)
      m.window(x - 2.6 + j, y, z + 2.24, .76, .93, .09, "#aec4c9");
    m.window(x + .29, y, z - 1.3, .12, .9, 5.9, "#bed1d3");
  }
  m.box(x - 2.6, 1.72, z + 2.9, 4.8, .22, 1.8, "#548886");
  m.box(x + 3.6, .10, z, 4.5, .16, 8.4, "#f5ecda");
  m.box(x + 3.6, .20, z, 4.22, .06, 8.12, "#af705a");
  m.box(x + 3.6, .24, z, 4.22, .03, .11, "#f5ecda");
  for (const end of [-1, 1]) {
    m.box(x + 3.6, 1, z + end * 3.85, .09, 2, .09, "#56636a");
    m.box(x + 3.6, 2, z + end * 3.8, .95, .64, .09, "#f3e6ce");
  }
}

export function offices(m: Model, x: number, z: number, floors: number) {
  m.wall(x, 1, z, 11, 2, 8, "#cfbfa7");
  for (let i = 0; i < floors; i++) {
    const w = i >= floors - 2 ? 6.8 : 8.4;
    m.box(x, 2.8 + i * 1.6, z, w, 1.6, 6.4, "#566f80");
    m.box(x, 3.53 + i * 1.6, z, w + .25, .19, 6.65, "#dee0d8");
    for (const side of [-1, 1])
      for (let col = -2; col <= 2; col++)
        m.box(x + col * 1.22, 2.8 + i * 1.6, z + side * 3.21, .09, 1.45, .08, "#aec1c5");
  }
  m.box(x, 2.5 + floors * 1.6, z, 3.8, 1.1, 3.6, "#c6c4bc");
}
