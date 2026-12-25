# Progress

## Phase 0 · Repository foundation

Reviewed AGENTS.md, the blueprint (especially §7.1), the research PDF, the architecture document and the instructor lecture before implementation.

### Plan and acceptance tests

1. Preserve all supplied files. Confirm identical SHA-256 digests and lowercase paths in a Git checkout.
2. Create the module layout and record the architecture, data contracts, evaluation protocol and decisions. Check that all required directories survive a clone.
3. Set offline, local-only defaults with blank credentials. Check the population, resources and safety settings, and verify Git exclusions for local data and secrets.
4. Pin only the tools needed for this phase. Check lock consistency, isolated installation, pytest and a strict TypeScript check.
5. Exercise the documented setup from a clean local clone. Record results, limitations and the next gate, then stop.

No application, live calls, datasets or experimental results belong to this gate.

### Verification outcome

The local foundation commit `d6e543c` passed setup in an independent Git checkout. Windows x64 build 26300.9974, PowerShell 7.7.0 (Codex runtime), Git 2.54.0.windows.1, CPython 3.14.3, pip 26.1.1 on the host, SQLite 3.50.4, Node 24.16.0 and npm 11.13.0 were observed. Tool installations are repository-local.

| Check | Outcome |
| --- | --- |
| Original inputs | All five SHA-256 digests unchanged in the fresh checkout |
| Locked installs | uv 0.14.0, pytest 9.2.0 and TypeScript 7.1.2 verified. Python sync check required no changes |
| Configuration and checkout tests | 6 passed in 0.24 s initially and 6 passed in 0.14 s in the fresh clone |
| Compile-time contract checks | Passed in both checkouts |
| Git hygiene | Test clone remained clean. No project remote or publication |

See [commands and inventory](verification.md). No open Phase 0 blocker. Package registry DNS and restricted Git/cache writes required retries. Setup used available package caches. Only Windows was exercised. External references in the supplied proposal have not been independently evaluated.

**Stopped for user verification.** Application build, browser E2E, actual agent communication, provider availability, research fixtures and experimental runs remain untested future work.

## GitHub publication

The original Phase 0 verification describes the private checkout. The public history starts with a separate snapshot that excludes all three course documents. The original commits remain in a local backup. Subsequent verified modules go to `origin/main` after checks. Phase approval remains separate.

## Phase 1 acceptance checklist

Pending authorization. Consult blueprint §7.1 and check package documentation before implementation.

- [ ] Start FastAPI on loopback with a health check and seeded synthetic snapshot, without provider credentials.
- [ ] Return 100 unique, repeatable household IDs with the initial 34/33/33 split and varied income groups in every zone.
- [ ] Render 3D terrain, roads and 100 selectable homes with matching server IDs using React and React Three Fiber.
- [ ] Verify orbit, pan, zoom and inspection against actual snapshot values, including an offline local launch after setup.
- [ ] Run applicable backend, type, build and browser checks. Record outcomes and stop for review.
