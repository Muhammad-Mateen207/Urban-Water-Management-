import { z } from "zod";
import type { SnapshotIdentity } from "./contracts";

export const zones = ["E-9", "F-11", "I-8"] as const;
export type Zone = (typeof zones)[number];
export const household = z.strictObject({
  id: z.string().regex(/^HH-\d{3}$/),
  zone: z.enum(zones),
  x: z.number(), z: z.number(),
  occupants: z.int().positive(),
  income_group: z.enum(["Lower", "Middle", "Higher"]),
  daily_income_paisa: z.int().positive(),
  water_budget_paisa: z.int().nonnegative(),
  essential_l_per_person: z.int().positive(),
  storage_capacity_l: z.int().positive(),
  opening_stock_l: z.int().nonnegative(),
}).refine(h => h.opening_stock_l <= h.storage_capacity_l && h.water_budget_paisa <= h.daily_income_paisa);

const schema = z.strictObject({
  run_id: z.string().min(1), seed: z.int().nonnegative(),
  state_version: z.literal(0), day: z.literal(0),
  dataset: z.literal("city-v1"), data_status: z.literal("synthetic"),
  households: z.array(household).length(100),
}).refine(({ households }) =>
  new Set(households.map(h => h.id)).size === households.length &&
  new Set(households.map(h => [h.x, h.z].join(","))).size === households.length &&
  zones.every(zone => households.some(h => h.zone === zone)));

export type Household = z.infer<typeof household>;
export type Snapshot = SnapshotIdentity & z.infer<typeof schema>;

export async function fetchSnapshot(signal: AbortSignal, explicitSeed?: number): Promise<Snapshot> {
  const seed = explicitSeed === undefined ? new URLSearchParams(location.search).get("seed") : String(explicitSeed);
  const query = seed === null ? "" : "?seed=" + encodeURIComponent(seed);
  const response = await fetch("/api/v1/snapshot" + query, {
    signal: AbortSignal.any([signal, AbortSignal.timeout(10000)]),
  });
  if (response.status === 422) throw new RangeError("Invalid seed");
  if (!response.ok) throw new Error("Snapshot unavailable");
  return schema.parse(await response.json());
}
