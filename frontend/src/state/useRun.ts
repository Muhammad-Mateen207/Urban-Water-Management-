import { useCallback, useEffect, useRef, useState } from "react";
import { createRun, decide, getCapabilities, getDecisions, getEvents, getHistory, getRun, getRunSnapshot, resetRun, setPaused, stepRun, type CandidateHistory, type Capabilities, type DecisionHistory, type Run, type RunEvent, type RunSnapshot } from "../api/runs";

const storageKey = "urban-water-current-run";
const busyStatuses = new Set(["running", "negotiating", "optimizing", "validating"]);
export const isWorking = (run: Run | null) => Boolean(run && busyStatuses.has(run.status));

export function useRun(seed: number) {
  const [run, setRun] = useState<Run | null>(null);
  const [snapshot, setSnapshot] = useState<RunSnapshot | null>(null);
  const [events, setEvents] = useState<RunEvent[]>([]);
  const [history, setHistory] = useState<CandidateHistory>([]);
  const [decisions, setDecisions] = useState<DecisionHistory>([]);
  const [capabilities, setCapabilities] = useState<Capabilities | null>(null);
  const [connected, setConnected] = useState(false);
  const [error, setError] = useState("");
  const [lastCommit, setLastCommit] = useState<RunEvent | null>(null);
  const [attempt, setAttempt] = useState(0);
  const idRef = useRef("");
  const busy = useRef(false);
  const [acting,setActing] = useState(false);
  const revision = useRef(0);
  const cursor = useRef(0);

  const refresh = useCallback(async (id: string) => {
    const ticket = ++revision.current;
    const [current, city, candidates, reviews] = await Promise.all([getRun(id), getRunSnapshot(id), getHistory(id), getDecisions(id)]);
    if (idRef.current !== id || ticket !== revision.current) return;
    setRun(current); setSnapshot(city); setHistory(candidates); setDecisions(reviews);
  }, []);

  const receive = useCallback((id: string, incoming: RunEvent[]) => {
    if (idRef.current !== id || !incoming.length) return;
    const fresh = incoming.filter(event => event.sequence > cursor.current);
    if (!fresh.length) return;
    cursor.current = fresh[fresh.length - 1]!.sequence;
    setEvents(previous => [...previous, ...fresh].slice(-500));
    const committed = fresh.filter(event => event.kind === "plan_committed").at(-1);
    if (committed) setLastCommit(committed);
    const stage = fresh.filter(e=>["agent_call","policy_negotiated","plan_validated"].includes(e.kind)).at(-1);
    if (stage) setRun(previous=>previous && !previous.pending && previous.day===stage.day ?
      {...previous,status:stage.kind==="agent_call"?"negotiating":stage.kind==="policy_negotiated"?"optimizing":"validating"}:previous);
    if (fresh.some(event => ["plan_reject","plan_modify","plan_rejected","plan_modified","candidate_reviewed", "plan_committed", "work_failed", "work_started", "run_paused", "run_resumed", "run_stopped"].includes(event.kind)))
      void refresh(id).catch(e => setError(String(e)));
  }, [refresh]);

  useEffect(() => {
    let cancelled = false;
    let socket: WebSocket | null = null;
    let timer: ReturnType<typeof setInterval> | undefined;
    let retry: ReturnType<typeof setTimeout> | undefined;
    let startupRetry: ReturnType<typeof setTimeout> | undefined;
    let active = "";
    const connect = () => {
      if (cancelled || !active) return;
      const scheme = location.protocol === "https:" ? "wss:" : "ws:";
      socket = new WebSocket(`${scheme}//${location.host}/api/v1/runs/${active}/events/ws?after=${cursor.current}`);
      socket.onopen = () => { if (!cancelled) setConnected(true); };
      socket.onmessage = message => { try { receive(active, [JSON.parse(message.data) as RunEvent]); } catch { setError("Invalid live event"); } };
      socket.onclose = () => { setConnected(false); if (!cancelled) retry = setTimeout(connect, 1500); };
      socket.onerror = () => socket?.close();
    };
    const start = async () => {
      try {
        setCapabilities(await getCapabilities());
        const remembered = localStorage.getItem(storageKey);
        let current: Run | null = null;
        if (remembered) try { current = await getRun(remembered); }
        catch (error) {
          if (!(error instanceof Error) || error.message !== "Unknown run") throw error;
          localStorage.removeItem(storageKey);
        }
        if (!current || current.status === "stopped") current = await createRun({seed, scenario:"moderate", arm:"E5", mode:"mock"});
        if (cancelled) return;
        active = current.run_id; idRef.current = active;
        localStorage.setItem(storageKey, active);
        setRun(current);
        const initial = await getEvents(active);
        await refresh(active);
        if (cancelled) return;
        cursor.current = initial.at(-1)?.sequence ?? 0;
        setEvents(initial.slice(-500));
        setError("");
        connect();
        timer = setInterval(() => { void getEvents(active, cursor.current).then(items => receive(active, items)).catch(() => setConnected(false)); }, 2500);
      } catch (e) { if (!cancelled) {
        setError(e instanceof Error ? e.message : "Run unavailable");
        startupRetry = setTimeout(() => setAttempt(value => value + 1), 5000);
      } }
    };
    void start();
    return () => { cancelled = true; socket?.close(); clearInterval(timer); clearTimeout(retry); clearTimeout(startupRetry); };
  }, [seed, refresh, receive, attempt]);

  const act = async (command: () => Promise<Run>) => {
    if (busy.current) throw new Error("Command in progress");
    busy.current=true; setActing(true); setError("");
    try { const result = await command(); setRun(result); await refresh(result.run_id); return result; }
    catch (e) { setError(e instanceof Error ? e.message : "Command failed"); throw e; }
    finally {busy.current=false; setActing(false)}
  };
  const step = (requests: number, revisions: number) => run && act(() => stepRun(run.run_id, requests, revisions));
  const pause = (value: boolean) => run && act(() => setPaused(run.run_id, value));
  const reset = async (config: {seed:number;scenario:string;arm:string;mode:string;duration?:number}) => {
    if (!run) return;
    const next = await act(() => resetRun(run.run_id, config));
    idRef.current = next.run_id; cursor.current = 0;
    localStorage.setItem(storageKey, next.run_id);
    setRun(next); setSnapshot(await getRunSnapshot(next.run_id));
    setEvents([]); setHistory([]); setDecisions([]); setLastCommit(null);
    window.history.replaceState(null,"",location.pathname+location.search);
    location.reload();
  };
  const review = async (action: "approve"|"reject"|"modify", reason: string, changes?: Record<string, number|boolean>) => {
    if (!run?.pending?.plan || !run.review_id || busy.current) return;
    busy.current=true;setActing(true);
    setError("");
    try {
      await decide(run.run_id, {review_id:run.review_id, plan_id:run.pending.plan.plan_id, expected_state_version:run.day, idempotency_key:crypto.randomUUID(), action, reason, ...(action === "modify" && changes ? {changes} : {})});
      // Reconcile the durable cursor even when WebSocket delivery is delayed.
      const delta = await getEvents(run.run_id,cursor.current);
      receive(run.run_id,delta);
      await refresh(run.run_id);
    } catch (e) { setError(e instanceof Error ? e.message : "Decision failed"); throw e; }
    finally {busy.current=false;setActing(false)}
  };
  return {acting, run, snapshot, events, history, decisions, capabilities, connected, error, lastCommit, step, pause, reset, review,
    retryConnection: () => { setError(""); setAttempt(value => value + 1); }};
}
