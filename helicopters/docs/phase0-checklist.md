# Phase 0 checklist: shared spec

- [ ] `python validate_spec.py --report` (in `shared/`) ends with `OK: spec is valid`
- [ ] `python -m unittest test_validate_spec` reports 12 tests, `OK`
- [ ] `phase0_uh60m_layout.png`: wheels sit on the ground line, the tail rotor is on the right, the stabilator is below and ahead of it
- [ ] `phase0_ah64e_layout.png`: the gun is behind and below the sensors, the tail rotor is on the left, there are four wing pylons
- [ ] The part list for each aircraft in `helo_spec.json` covers everything you want separate
- [ ] Heat values look right in relation to each other (exhaust hottest, then engine cowls, gearboxes, airframe). They are art direction, and Phase 4 tunes them by eye
- [ ] The estimates listed by `--report` are acceptable, or you have better numbers

## Known gaps
- The airframe geometry comes from UH-60A and AH-64A documents. No public drawing of the AH-64E's larger avionics bays was found, so their width is an estimate.
- Not found in a source: Apache mast angle relative to the fuselage, blade hinge offsets, centre of gravity relative to the hub, and Longbow radome size.
- AH-64E rotor speed is 284 rpm (US Army FlightFax). Other sources give 289 to 292.
- Apache hub height (3.61 m) depends on which label belongs to which line in the manual's figure. The alternatives differ by less than 0.1 m.
- Some geometry checks compare a value with the number it was built from, so they catch later edits rather than prove the original. The independent ones are UH-60 overall length and tail rotor tip clearance.
