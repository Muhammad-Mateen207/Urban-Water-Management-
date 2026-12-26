# water-v1 daily accounting

All parameters below are synthetic engineering fixtures. Record the Git revision, seed, city dataset, scenario, complete settings and ordered transfer fixture for replay. The CLI includes the settings and actual events in its JSON. Daily quantities use integer litres and integer paisa. One PKR equals 100 paisa.

## Default environment

| Source | Capacity / opening / reserve (L) | Daily admission or refill / dispatch (L) | Household tariff (paisa per usable L) |
| --- | --- | --- | --- |
| M1 municipal | 60,000 / 10,000 / 0 | 30,000 / 24,000 | 1 |
| V1–V3 tankers, each | 4,000 / 1,500 / 0 | 4,000 / 4,000 | 8 |
| C1–C2 community tanks, each | 6,000 / 2,000 / 500 | 2,000 / 2,000 | 2 |

Only M1 admits external supply. Its nominal offer is 18,000 L/day with integer percentage variation from 90 through 110. Admission is limited by free opening capacity and the refill limit. The unused offer stays outside the system. Outages stop admission and municipal dispatch that day. Tankers and community tanks may still dispatch available stocks.

Normal outage probability is 3%. Moderate shortage sets supply to 75% of normal. Severe shortage sets supply to 50% and outage probability to 15%. Price shock raises the tanker tariff by 30%, rounding up to the next paisa per litre. The storage intervention raises daily community refill limits by 50%. Combined crisis uses severe supply, price shock and half the normal opening source stocks, subject to reserves. Daily municipal yield and outage use distinct seed/day/event streams. Fixed household essential requirements use the city snapshot.

## Order and eligibility

1. Open all accounts from yesterday's closing stocks. Admit actual external inflow.
2. Apply the supplied transfers in order. Municipal water can refill either type of source or reach households directly, with an 8,000 L/day direct pipe limit per zone. C1 serves E-9 and F-11. C2 serves F-11 and I-8. Tankers respectively serve E-9, F-11 and I-8. Internal refills are unpriced in this fixture.
3. Each tanker has two ordered single-stop slots, a 2,000 L vehicle, a 600-scene-unit round-trip limit per slot and operating cost of 3 paisa per dispatched litre. Depots use the street intersection nearest the lowest-ID eligible household on its block. Route lengths sum street edges of 16 or 18 scene units around residential blocks. Outward node paths are recorded and the vehicle returns along the same path. These slot and distance assumptions are illustrative.
4. Deduct gross dispatch from the source, record transit loss there and credit usable litres to the receiver. Reject invalid schedules as a whole. Each household pays its source for usable water within its daily budget. Storage limits apply before consumption. Tariffs exclude subsidies. Operating costs accrue separately from household expenditure.
5. Each household reports its essential request as the positive difference between daily essential demand and opening stock. An explicit fixture may also replenish its private store. Consume the lesser of available stock and essential demand. Record the unmet remainder and retained stock. Daily spending resets, and stocks carry forward.

For each account, opening plus external inflow plus usable transfers in equals closing plus usable transfers out plus consumption plus losses plus explicit external outflow. Water-v1 has no export boundary flows, so outflow is zero. Summing the accounts cancels internal transfers. Retained stock and unadmitted external offers are separate from physical losses.

The offline entry point accepts a prescribed schedule for arithmetic testing. State includes a fingerprint of its city, source settings and scenario; a transition rejects a state from another environment, even when account IDs match. The public city shows its initial snapshot. Policy selection, live approval and execution are later phase gates.
