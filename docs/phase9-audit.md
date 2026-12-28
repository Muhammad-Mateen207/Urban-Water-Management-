# Phase 9 audit · integration and classroom readiness

**Decision — READY for the prepared laptop demonstration.** The acceptance boundary is a supervised synthetic run, read-only evidence of earlier inference and a local comparison. Formal fieldwork remains suspended. This audit gives no authority to begin Phase 10.

The review used AGENTS.md, the blueprint's Phase 9 gate, the research question and comparison requirements, the architecture's decision cycle and the instructor's empirical evaluation requirements. The original three source documents remain private. See the [verification log](phase9-verification.md) for counts, commands and captures.

## Acceptance review

| Requirement | Result | Evidence and scope |
|---|---|---|
| Suspend before changes | PASS | Checkpoint at controller revision `31c3823`. All 62 digests and eight database comparisons passed. Two approved E1 projections and one pending, zero new provider requests. [Safe resumption](research-resumption.md). |
| Frozen behavior | PASS | No changes to backend code, role prompts, objectives, solver limits, schedules, scoring, research scripts, design or locks. The presentation server redirects storage in its own process. The existing frozen archive and evidence remain authoritative. |
| City and controls | PASS | All 100 roof selections matched their API profiles. Camera, lighting, map layers, household selection, executed routes and reload tested. Optional lower pixel density in `frontend/src/city/Camera.tsx` changes canvas resolution. Existing geometry, model time and delivery paths remain intact. |
| Workspace consistency | PASS | `presentation.css` extends the existing Warm Stone #F4F1EA, Deep Pine #1B4332, Signal Vermilion #E85D04 and Carbon Ink #161614 palette. Shared spacing, headings, control heights, number alignment and narrow layouts across seven views. No map overlays added. |
| Navigation and setup | PASS | `main.tsx` Guide shortcuts, `Operations.tsx` configuration feedback and `Workspace.tsx` mode participation and first-run instructions. `Laboratory.tsx` explains how to build a matched comparison. E6 remains lab-only. |
| Communication and replay | PASS | `Collaboration.tsx` checks recorded live provenance, limits the recording to committed history, supports play, pause, seek, speed, stage changes, follow and timeline. Source, day and status remain visible. The two historical receipts are resolved by review ID against archived decisions and daily metrics. |
| Human safeguards | PASS | Replay disables stepping and does not submit the historic review. The isolated server blocks mutation of the imported recording. Supervisor review, re-solve, rejection and commit stay in the existing workflow. The automatic practice test exercised a mock browser approval, separate from human research decisions. |
| Analytics, history and laboratory | PASS | Checked committed outcomes against stored results, history and executed transfers. Six practice projections, 45 fixture outcomes and a restored matched comparison with verified export. The comparison is a feasibility pilot with mixed supervision. |
| Empty, failure and recovery paths | PASS within tests | No-recording state on an isolated test server, empty supervisor queue, stale route recovery, failed snapshot and reload, interrupted pilot and existing backend error paths. Archive load and receipt failures display a recovery message. Deliberately corrupting the original archive was out of scope. |
| Accessibility | PARTIAL | Keyboard Guide and slider navigation, focus return, reduced CSS motion, labeled controls, visible status text, viewport checks and touch inspection passed. Advanced charts and WebGL still benefit from the numerical and search alternatives. No full WCAG or screen-reader certification. |
| Performance | PASS for rehearsal | Local native Chrome, laptop rendering and one four-second orbit sample. This measures browser scheduling on one machine. No cross-device, projector or sustained thermal benchmark. |
| Documentation | PASS | [Manual](Urban%20Water%20Intelligence%20-%20User%20Manual.docx), [demonstration](presentation-guide.md), [restart procedure](research-resumption.md), README, progress and decisions. |
| Genuine live research | POSTPONED | Historical messages only. No fresh external inference or live behavioral evaluation in Phase 9. |

## Asset and attribution review

| Asset | Origin and license | Distribution |
|---|---|---|
| City geometry, roads, camera, water, foliage and vehicles | Existing project procedural assets under `frontend/src/city` | No third-party city model, reference-image texture or remote asset added. |
| Instrument Sans variable and Space Mono | Fontsource 6.0.0 for both, OFL-1.1 | Bundled locally. Retain both font notices. |
| Control icons | lucide-react 1.96.0, ISC package declaration | Keep the full bundled notice, including upstream attribution. |
| React and 3D runtime | React 19.3.1, Three 0.188.0, Fiber 9.8.2 and Drei 10.7.9, MIT | Versions and other bundled dependencies are listed in the production notices. |
| Illustrations, screenshots and diagrams | Original simulator captures and two original teaching diagrams | Synthetic examples. The screenshot containing the verbatim review reason stays local. No private course material included. |

Vite generates `frontend/dist/licenses.md` on build with 17 package entries. Retain it alongside distributed output. No extra external services, streaming assets or new dependency versions are required.

## Interpretation and open gates

- The archived E5 example predates richer agent context events. Show actual messages, terms and references. Missing exchanges cannot be inferred from visual proximity. Two revisions exhausted the budget while material hardship remained.
- The practice rehearsal is reproducible offline as a workflow. A FEASIBLE incumbent may vary with solver conditions. Read the displayed result every time. Keep UNKNOWN and other failures visible.
- Government priorities and affordability statements remain advisory under the primary design. Only the separate registered sensitivity rule changes numerical tie-breaking. The earlier offline and feasibility evidence cannot support a live superiority claim.
- The [checkpoint](research-resumption.md) is local to the same drive. Protect it against disk loss with a private backup under the owner's control. A fresh public checkout intentionally lacks the live archive.
- Wait for explicit authorization to resume the pending E1 decision, authorize any inference window, conduct the behavioral screen or begin Phase 10.
