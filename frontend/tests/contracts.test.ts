import type { EventHeader, ReviewIdentity, SnapshotIdentity } from "../src/api/contracts";

// Compile-time checks only. This file does not run in a browser.
declare const event: EventHeader;
declare const snapshot: SnapshotIdentity;
declare const review: ReviewIdentity;

const sameRun: boolean = event.run_id === snapshot.run_id;
const currentVersion: boolean = review.expected_state_version === snapshot.state_version;

// @ts-expect-error The browser cannot advance the authoritative day.
snapshot.day = 1;
// @ts-expect-error Review requests must include the expected version.
const missingVersion: ReviewIdentity = { run_id: "r", plan_id: "p", idempotency_key: "k" };
