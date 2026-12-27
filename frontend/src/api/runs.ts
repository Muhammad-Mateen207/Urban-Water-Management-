import { z } from "zod";
import { household, zones } from "./snapshot";

const record = z.record(z.string(), z.unknown());
const transfer = z.object({ source: z.string(), destination: z.string(), litres: z.number(), loss_l: z.number(), slot: z.number().nullable().optional() });
const plan = z.object({ plan_id: z.string(), expected_day: z.number(), transfers: z.array(transfer), solver_status: z.string() });
const workflow = z.object({ projected_metrics: record.optional(), status: z.string(), provider_mode: z.string(), messages: z.array(record), calls: z.array(record), requests_used: z.number(), revisions: z.number(), review: z.object({ feasible: z.boolean(), reason: z.string().nullable(), balance_residual_l:z.number().nullable().optional() }).nullable(), negotiation: z.array(record).optional(), error: z.string().nullable().optional(), prior_outcome: record.nullable().optional(), critic: record.nullable().optional() }).passthrough();
const candidate = z.object({ workflow, plan: plan.nullable(), expected_day: z.number() });
export const runSchema = z.object({ duration:z.number().nullish(), run_id: z.string(), seed: z.number(), scenario: z.string(), arm: z.string(), mode: z.string(), day: z.number(), status: z.string(), paused: z.boolean(), pending: candidate.nullable(), review_id: z.string().nullable(), feedback: z.string(), supervisor_changes: record });
export const outcome = z.object({ demand_l: z.number(), requested_l: z.number(), delivered_l: z.number(), consumed_l: z.number(), unmet_l: z.number(), spent_paisa: z.number(), remaining_budget_paisa: z.number() });
const source = z.object({ id: z.string(), kind: z.enum(["municipal", "tanker", "community"]), zones: z.array(z.enum(zones)), capacity: z.number(), opening: z.number(), reserve: z.number(), price: z.number(), current_stock_l: z.number(), site: z.tuple([z.number(), z.number()]) }).passthrough();
export const runSnapshotSchema = z.object({ run_id: z.string(), seed: z.number(), day: z.number(), state_version: z.number(), status: z.string(), paused: z.boolean(), households: z.array(household).length(100), household_state: z.array(z.object({ id: z.string(), zone: z.enum(zones), essential_demand_l: z.number(), current_stock_l: z.number(), satisfaction: z.enum(["not_run", "satisfied", "partial", "unmet"]), outcome: outcome.nullable(), received_by_source_l: z.record(z.string(), z.number()) })).length(100), sources: z.array(source), zones: z.record(z.string(), z.object({ households: z.number(), essential_demand_l: z.number(), consumed_l: z.number().nullable(), unmet_l: z.number().nullable(), expenditure_paisa: z.number().nullable() })), metrics: record.nullable(), latest: z.object({ transfers: z.array(transfer), ledger: record, system: record, tanker_routes: z.record(z.string(), z.array(z.tuple([z.number(), z.number()]))) }).passthrough().nullable() }).passthrough();
export const eventSchema = z.object({ sequence: z.number(), run_id: z.string(), day: z.number(), state_version: z.number(), timestamp: z.string().nullable(), kind: z.string(), payload: record });
export const historySchema = z.array(z.object({ review_id: z.string(), day: z.number(), status: z.string(), created_at: z.string(), candidate }));
export const decisionHistorySchema = z.array(z.object({ review_id: z.string(), action: z.string(), reason: z.string(), result: record }));
export const capabilitiesSchema = z.object({ scenarios: z.array(z.string()), arms: z.array(z.string()), provider_model: z.string(), groq_key_available: z.boolean(), maximum_requests_per_day: z.number(), maximum_revisions: z.number() });

export type Run = z.infer<typeof runSchema>;
export type RunSnapshot = z.infer<typeof runSnapshotSchema>;
export type RunEvent = z.infer<typeof eventSchema>;
export type CandidateHistory = z.infer<typeof historySchema>;
export type DecisionHistory = z.infer<typeof decisionHistorySchema>;
export type Capabilities = z.infer<typeof capabilitiesSchema>;
const root = "/api/v1";

async function request(path: string, options?: RequestInit) {
  const response = await fetch(root + path, { ...options, signal: options?.signal ?? AbortSignal.timeout(20000), ...(options?.body ? {headers:{"Content-Type":"application/json"}} : {}) });
  const body = await response.json().catch(() => ({})) as {detail?: unknown};
  if (response.status === 404 && path === "/config/capabilities")
    throw new Error("The local API is running an older build. Restart the FastAPI server to load simulation routes.");
  if (response.status === 404 && path.startsWith("/runs"))
    throw new Error("The simulation route is unavailable on this server. Restart the FastAPI server.");
  if (!response.ok) throw new Error(typeof body.detail === "string" ? body.detail : `API error ${response.status}`);
  return body;
}
export const getCapabilities = async () => capabilitiesSchema.parse(await request("/config/capabilities"));
export const createRun = async (config: {seed:number;scenario:string;arm:string;mode:string;duration?:number}) => runSchema.parse(await request("/runs", {method:"POST",body:JSON.stringify(config)}));
export const getRun = async (id:string) => runSchema.parse(await request(`/runs/${id}`));
export const getRunSnapshot = async (id:string) => runSnapshotSchema.parse(await request(`/runs/${id}/snapshot`));
export const getHistory = async (id:string) => historySchema.parse(await request(`/runs/${id}/candidates`));
export const getDecisions = async (id:string) => decisionHistorySchema.parse(await request(`/runs/${id}/decisions`));
export const getEvents = async (id:string, after=0) => z.array(eventSchema).parse(await request(`/runs/${id}/events?after=${after}`));
export const stepRun = async (id:string, max_requests=10, max_revisions=2) => runSchema.parse(await request(`/runs/${id}/step`, {method:"POST",body:JSON.stringify({max_requests,max_revisions})}));
export const setPaused = async (id:string, pause:boolean) => runSchema.parse(await request(`/runs/${id}/${pause?"pause":"resume"}`, {method:"POST"}));
export const resetRun = async (id:string, config: {seed:number;scenario:string;arm:string;mode:string;duration?:number}) => runSchema.parse(await request(`/runs/${id}/reset`, {method:"POST",body:JSON.stringify(config)}));
export const decide = async (id:string, decision: {review_id:string;plan_id:string;expected_state_version:number;idempotency_key:string;action:"approve"|"reject"|"modify";reason:string;changes?:Record<string,number|boolean>}) => record.parse(await request(`/runs/${id}/decisions`, {method:"POST",body:JSON.stringify(decision)}));

const archiveSchema = runSchema.pick({run_id:true, arm:true, mode:true, scenario:true, seed:true, day:true, duration:true, status:true});
const daySchema = z.object({metrics:record, households:z.record(z.string(),outcome), system:record, ledger:record}).passthrough();
export const getArchive = async () => z.array(archiveSchema).parse(await request("/runs"));
export const getTrends = async (id:string) => z.array(z.object({day:z.number(),metrics:record})).parse(await request(`/runs/${id}/trends`));
export const getDay = async (id:string,day:number) => daySchema.parse(await request(`/runs/${id}/days/${day}`));
