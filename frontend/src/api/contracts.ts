/** Read-only metadata for future server messages. No transport or state yet. */
export interface SnapshotIdentity {
  readonly run_id: string;
  readonly day: number;
  readonly state_version: number;
}

export interface EventHeader extends SnapshotIdentity {
  readonly sequence: number;
  readonly timestamp: string;
}

export interface ReviewIdentity {
  readonly run_id: string;
  readonly plan_id: string;
  readonly expected_state_version: number;
  readonly idempotency_key: string;
}
