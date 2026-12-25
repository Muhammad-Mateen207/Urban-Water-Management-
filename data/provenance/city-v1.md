# city-v1 · Synthetic initialization inputs

All values are illustrative software fixtures for the first 3D slice. Geography is a fictional coastal layout. There is no survey year, geographic calibration or connection to public infrastructure. No input describes an identified person. Values must be reviewed before experiments.

| Field | Unit or range | Source and purpose |
| --- | --- | --- |
| Household count | 100 across E-9, F-11 and I-8 | Project scope, adjustable 34/33/33 split in defaults.toml |
| x, z | Unitless scene coordinates | 50 residential blocks with two diagonally spaced homes and planted yards per block |
| Occupants | 2–8 persons | Synthetic household size variation |
| Income group | Lower, Middle, Higher | Balanced group rotation within each zone, independently shuffled by seed |
| Income | 1,000–1,999 / 2,000–3,999 / 4,000–7,999 PKR per day | Illustrative nonoverlapping bands for profile inspection only |
| Water budget | 3–8% of daily income | Synthetic integer percentage, stored in paisa per day |
| Essential requirement | 50 L/person/day | Blueprint §4.1 illustrative setting, no health recommendation |
| Private storage | 300, 500, 750 or 1,000 L | Synthetic capacities to vary household profiles |
| Opening stock | 0 to capacity in whole litres | Uniform synthetic initialization within each private store |

Default seed 42. The layout and IDs are stable when changing the seed. Python's seeded random streams are separated by dataset, seed and zone or household ID. Use the locked environment to regenerate. Day 0 is an initial state with no executed allocation, consumption or measured outcomes.

Record the Git revision with the seed for replay. The town name seeds the shuffle of income groups, so the fictional-town revision can assign a different income group to a given household than earlier revisions.
