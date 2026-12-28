# Resume UWI-F01 without repeating a proposal

Phase 8 software is complete. Formal live experiments and the separate behavioral screen are suspended. The development UI, instructor demo and historical seed 42 pilot are separate from this campaign.

## Checkpoint

The private checkpoint under `experiments/outputs/checkpoints/UWI-F01-before-phase9` contains 62 files plus `checkpoint.json` (SHA-256 `4d300fbd9ce108a149d32fc1c70416181eff30cadba3779fbb8c8cf6f2717162`). Eight SQLite backups passed integrity checks. The backups preserve the original campaign, laboratory, operational evidence and review records. Keep this folder private and unchanged. It is on the same drive and is not protection against disk loss.

The authoritative working database remains `experiments/outputs/UWI-F01/exploratory/pilot.sqlite`. The sealed design hash is `b60f0d0f1f778c4e319388108f38ce8d4b98d60f20331e3a191c62db6a64ffc1`. The working code at suspension was `31c3823c504229b233a7ecbed8a17997142b1068` with simulator commit `79d0e25f91194061feb05743b5861f5801f24ab8`. Use the former for the campaign scripts. The latter alone lacks the controller.

| Seed 201, E1 | Plan | Status | Unmet L | Short homes |
|---|---|---|---:|---:|
| Day 1 | 6cb1b7ccbbc89108127954ef | Approved despite uneven coverage | 3,184 | 29 |
| Day 2 | de6add368e4d68fd1f744a4c | Approved despite worsening access | 10,760 | 64 |
| Day 3 | b8afd14a17d0befb09b91477 | Pending, version 2 | 14,535 | 81 |

No Day 3 decision was given. Two accepted offline control days out of 54 planned days, one pending, 51 unattempted. All 17 other trajectories remain queued. Formal live requests and tokens consumed were zero. The original six live feasibility decisions are separate.

## Restart only with express permission

1. Recheck the working store read-only against the checkpoint before using the controller. Do not run freeze, prepare or offline again. If giving a demo, close it first. Retain the approved dependency versions, default settings, prompt hashes and frozen host configuration. From the repository root use the read-only preflight below. If code drift is detected, create a new isolated worktree at the pinned controller commit, use the matching locked environment and copy the **latest verified** UWI-F01 folder into its ignored outputs directory. Designate one authoritative copy and archive the old one. Never overwrite more recent decisions or reissue unknown requests.
2. The next action is to ask R-001 to decide the existing Day 3 projection, review `65ec21c89cbc4285999f171733f64b92`. Demand was 24,250 L and consumption 9,715 L. Spending was PKR 62.74. Gini was 0.33437. Lower coverage was 34.318% versus 46.757% for Higher. All 29 households short on Day 1 remained short. Balance residual was zero. No critic applies. Suspension means neither acceptance nor rejection.
3. Only after a specific answer, store a private JSON ReviewRequest in the Day 3 slot with action approve or reject, reviewer R-001, override false, version 2, the exact review_id and plan_id, a specific non-sensitive reason and a new unique 32-character hexadecimal idempotency_key. Use `scripts/fieldwork.py decide 201-E1 --record <private-path>` with the backend Python. Verify the recorded decision, then use `scripts/fieldwork.py advance 201-E1` once to close the exhausted trajectory. Never advance E1 while the review is pending.
4. Obtain fresh Window 1 authorization, Free status and remaining request/token counters before E3. The order after E1 is E3, E2, E4, three days each. Each new eligible projection requires a separate decision. For one live day use `scripts/fieldwork.py advance 201-E3 --confirm-free 1/YYYY-MM-DD --remaining-requests N --remaining-tokens T` with the current UTC date and actual conservative counters. E2 needs no provider. Use the corresponding tag for E4. Do not exceed 72 calls across the window. Check remaining counts, 12-call and 30,000-token headroom per live day and 35-second spacing across starts. Stop on errors or inadequate quota. Never retry an ambiguous reservation. Keep failures, waiting time, original verdicts and explicit overrides. Revalidate each acceptance. Stop before window 2 or any screen.
5. If the working database is lost, first verify every digest in checkpoint.json. Restore only to an empty isolated path after reconciling subsequent attempts. SQLite backups can have different file hashes from the originals. Compare logical rows. Escalate any inconsistency to the owner.

```powershell
.\backend\.venv\Scripts\python.exe -c "import sys,json,sqlite3;sys.path.insert(0,'scripts');import fieldwork as f; f.load(); assert f.signature()==json.loads(f.SEAL.read_bytes())['signature']; db=sqlite3.connect((f.FOLDER/'pilot.sqlite').as_uri()+'?mode=ro',uri=True);print(db.execute('select position,status from observations order by rowid').fetchall())"
```

The [registered protocol](phase8-protocol.md) controls matching, failure handling, daily limits and scoring. No fresh behavioral or formal inference is authorized by this guide.
