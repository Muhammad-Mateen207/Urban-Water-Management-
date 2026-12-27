export type Config = {
  purpose:"engineering"|"feasibility";supervision:"projection"|"human";
  policy:"primary"|"equity-common"|"equity-roles";
  arms:string[]; scenarios:string[]; seeds:number[]; days:number; requests:number;
  revisions:number; seconds:number; work:number; provider:"mock"|"live"; free_confirmed:boolean;
};
export type Estimate = {nominal:number;blocks:number;runs:number;slots:number;request_cap:number;live_cap:number;solves:number;solver_seconds:number;blocked:string|null};
export type Entry = {id:string;created:string;status:string;note:string};
type Nullable = number|null;
type Stats = {n:number;mean:Nullable;sd:Nullable;interval:number[]|null};
type Group = {
  scenario:string;arm:string;mode:string;completed:number;planned:number;attempted:number;
  unmet:Stats;burden:Stats;statuses:Record<string,number>;daily:Nullable[];
  equity_changes:number;equity_checks:number;overrides:number;
  calls:Nullable;valid:Nullable;invalid:Nullable;messages:Nullable;revisions:Nullable;
  provider_errors:Nullable;solver_errors:Nullable;fallbacks:number;failures:number;
  tokens_in:Nullable;tokens_out:Nullable;cost:Nullable;latency_ms:Nullable;
  latency_median_ms:Nullable;latency_p95_ms:Nullable;valid_rate:Nullable;completion_rate:number;
  solver_ms:number;compute_ms:Nullable;wait_ms:Nullable;
  unmet_fraction:Nullable;access_gini:Nullable;satisfaction_gap:Nullable;expenditure_paisa:Nullable;
  tanker_capacity_utilization:Nullable;tanker_efficiency:Nullable;community_use_fraction:Nullable;
  community_capacity_utilization:Nullable;physical_loss_l:Nullable;
};
type Pair = Stats & {scenario:string;contrast:string;metric:string;dz:Nullable;seeds:number[]};
export type Attempt = {
  key:number;scenario:string;seed:number;arm:string;day:number;mode:string;status:string;
  decision:string|null;error:string|null;solver:string|null;critic:string|null;calls:number;
  supervision?:Record<string,unknown>;equity?:unknown[];
  fallback:boolean;metrics:{unmet_l?:number};
};
export type Pilot = Entry & {
  manifest:{config:Config;workload:Estimate;version:Record<string,unknown>;blocks:unknown[];settings:unknown};
  resolved:number;actions:{at:string;action:string}[];rows:Attempt[];analysis:{groups:Group[];pairs:Pair[]};
};
export type Detail = Attempt & {
  review_id?:string;workflow?:{plan?:{plan_id:string};critic?:unknown;review?:unknown};
  projection?:{metrics:Record<string,unknown>;zones:Record<string,Record<string,number>>;
    households:Record<string,Record<string,number>>};
};
export type Suites = {id:string;created:string;version:string;rows:{
  assessment?:string;code:string;title:string;arm:string;passed:boolean;inputs?:unknown;expected?:unknown;observed?:unknown;error?:string
}[]};
async function request(path:string, body?:unknown){
  const res=await fetch("/api/v1/lab/"+path,body===undefined?{}:{
    method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)
  });
  if(!res.ok){
    const error=await res.json().catch(()=>null);
    throw Error(typeof error?.detail==="string"?error.detail:"Check pilot inputs or server connection ("+res.status+")");
  }
  return res;
}
export async function lab<T>(path:string,body?:unknown):Promise<T>{
  return (await request(path,body)).json();
}
export async function download(path:string){
  const res=await request("export/"+path,{});
  const url=URL.createObjectURL(await res.blob());
  const a=document.createElement("a");
  a.href=url;
  a.download=res.headers.get("Content-Disposition")?.split('"')[1]??"pilot.zip";
  a.click();
  window.setTimeout(()=>URL.revokeObjectURL(url),30000);
}
