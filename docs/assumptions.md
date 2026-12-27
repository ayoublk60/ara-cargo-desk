# Detailed assumptions

**English** | [Français](hypotheses.md)

This document complements the [README](../README.md): rules applied by the code, reasoning
and sources. All values are **fictitious**.

- [Fictitious values](#fictitious-values)
- [Demurrage rate and hourly rate](#demurrage-rate-and-hourly-rate)
- [Business assumptions](#business-assumptions)
- [Why a vessel breakdown is excluded from laytime](#why-a-vessel-breakdown-is-excluded-from-laytime)
- [Time bar](#time-bar-project-assumption)
- [Despatch: not modelled](#despatch-not-modelled)
- [Cost and margin](#cost-and-margin-v1)
- [Python example](#python-example)

## Fictitious values

- Demurrage rate: 25,000 USD per day, fictitious value. It is illustrative, of the same order of magnitude as rates seen in the MR market (several tens of thousands of USD per day). In a real charter party, this rate is negotiated and set in Part I.
- Quantity: 37,000 t, fictitious value, order of magnitude of an MR cargo.
- Laytime allowed (24 h or 36 h depending on the case): fictitious, illustrative value with no market source.
- Grace period after NOR: 6 h by default (teaching assumption, clause 6); 12 h in case L, fictitious value.
- Case N (cost and margin): FOB price 700 USD/t, CIF price 735 USD/t, flat rate 20 USD/t, WS 120, insurance 0.2%: fictitious values. No real Worldscale flat rate is quoted (they are published under licence).

## Demurrage rate and hourly rate

The demurrage rate is expressed per day (Part I of ASBATANKVOY) and charged pro rata by the hour (clause 8). The hourly rate is therefore the daily rate divided by 24. The code never rounds the result; it multiplies by the hours before dividing by 24, to limit floating-point differences.

The demurrage rate is separate from the freight rate. Freight is expressed in Worldscale points (a percentage of a reference rate, converted into USD per tonne) and depends on the route and the quantity. Demurrage is expressed in USD per day and depends on the time lost. Both are set in the same charter party, but independently. The laytime module uses demurrage; freight is used by the cost and margin module.

## Business assumptions

**SIMPLIFIED TEACHING ASSUMPTIONS**, inspired by the ASBATANKVOY charter party (blank form,
October 1977). This is not a real charter party, and the rules below do not apply to any contract.

### General parameters

- **Time zone**: all times are in the Paris time zone (`Europe/Paris`, with daylight saving
  time). Simplification: the ARA ports are in the same time zone.
- **Laytime allowed**: a fixed number of hours, defined in the charter party. It is not
  calculated from a rate (tonnes per day).
- **Demurrage rate**: an amount in USD per day, defined in the charter party.
- **Weekends and holidays**: time is counted in running hours: Saturdays, Sundays and
  holidays count like any other day. No holiday calendar is modelled. Teaching assumption,
  consistent with the BIMCO 2013 definition of "running hours"; real amended charter parties
  may set other conditions.
- **Demurrage amount**: hourly pro rata of the daily rate (rate × hours / 24).

### Laytime counting (inspired by ASBATANKVOY)

- **Start**: the earlier of NOR + grace period and berthing (clause 6). The grace period is a
  charter party parameter (`nor_grace_hours`), 6 h by default, teaching assumption.
- **End**: clause 11 refers to the disconnection of the hoses. Simplification: the code uses
  the end of operations (`OPS_END`). `OPS_END` can come after the hoses are disconnected:
  that time then counts as laytime, which favours the owner compared with clause 11. The
  steps after pumping (line draining and blowing, ullaging, sampling, quantity calculation)
  are not modelled in detail. The `HOSES_DISCONNECTED` type exists in the model but is not
  used yet.
- **Periods excluded from laytime** (clause 7): breakdown or condition of the vessel, passage
  from anchorage to berth, discharge of ballast or slops, night work ban imposed by the owner
  or the port.
- **Periods that count as laytime**: shifting between berths (clause 9), night work ban
  imposed by the charterer or the consignee (clause 7).
- **Half-rate demurrage** (clause 8): factor of 0.5 on the demurrage rate (laytime is not
  affected), in the event of storm, fire, explosion, strike or breakdown at the charterer's or
  the supplier's facilities. See "Reduced rate" below for how the code applies it.

### What the code applies today

- **Grace period**: `CharterParty.nor_grace_hours`, 6 h by default. Each charter party can set
  its own. A negative value is rejected (`ValueError`); 0 is accepted.
- **Berthing**: the start of laytime uses `BERTH_ALL_FAST`. If it is missing from the
  timeline, the code falls back on `OPS_START` (simplification from the first cases).
- **Cargo documents**: teaching assumption, they are handled during operations. The vessel
  does not wait for documents after the end of operations.
- **Waiting for a berth beyond the charterer's control** (clause 6): no dedicated mechanism.
  The user declares it with an `Interruption` from NOR + grace period to `BERTH_ALL_FAST`, with
  a reason such as "waiting for a berth beyond the charterer's control". The program does not
  judge whether the wait is excusable: if it is not declared, it counts as laytime used.
- **Excluded periods**: they are passed to `compute_laytime` as a list of `Interruption`
  (start, end, reason). Every interruption passed is excluded from laytime. Only the part
  that falls during laytime (before demurrage starts) is removed.
- **Assumption: once on demurrage, always on demurrage**. An English law rule, with possible
  exceptions depending on the charter party. Once demurrage has started, interruptions no
  longer remove anything: demurrage runs until `OPS_END`. Only reduced-rate periods can still
  change the amount. Sources: Schofield, *Laytime and Demurrage*; BIMCO; Steamship Mutual.
- **Overlapping interruptions**: rejected (`ValueError`), otherwise the same hour would be
  removed twice. Two back-to-back interruptions are accepted.
- **Reduced rate**: a list of `ReducedRatePeriod` (start, end, factor, reason) is passed to
  `compute_laytime`. A period counts whether it falls during laytime or during demurrage
  (between the start of laytime and `OPS_END`):
  - reduced hours = min(hours on demurrage, total hours of the reduced-rate periods)
  - billed hours = hours on demurrage − reduced hours × (1 − factor)

  The hours on demurrage returned are still the actual time; only the amount is reduced.
  `compute_laytime_detail` also splits them between full rate and reduced rate.
- **Assumption**: a reduced-rate period delays the operation by as many hours as its duration.
  This rule follows arbitration awards cited by Skuld (an indication, not an established rule).
- **Assumption**: if a reduced-rate period overlaps an interruption during laytime, the shared
  hours are not counted as reduced. They have already stopped the laytime clock; counting them
  twice would favour the charterer twice.
- **Assumption**: all reduced-rate periods have the same factor. Otherwise, the code raises an
  error (`ValueError`).
- **Overlapping reduced-rate periods**: rejected (`ValueError`). Two back-to-back periods are
  accepted.
- **Consistency checks**: the engine rejects absurd data with a `ValueError` and a message in
  French and in English:
  - `OPS_END` not strictly after `OPS_START` (check skipped if `OPS_START` is missing);
  - an `Interruption` or a `ReducedRatePeriod` whose end is not strictly after its start;
  - two overlapping interruptions, or two overlapping reduced-rate periods;
  - a reduced-rate factor outside [0, 1] (0 and 1 accepted);
  - a negative laytime allowed, grace period or time bar (0 accepted);
  - a negative or zero demurrage rate.

  A period that falls outside both laytime and demurrage is accepted: it has no effect.
  Inconsistent timelines involving `BERTH_ALL_FAST` are not checked.
- **Daylight saving time not handled**: when the clocks change, durations are calculated in
  clock hours, not in time actually elapsed (possible 1 h difference). Rule still to be set.
- **Amounts as floats**: hours and USD amounts are floating-point numbers (`float`), without
  accounting rounding. An amount can therefore show unexpected decimals (e.g.
  `6250.000000001`).

## Why a vessel breakdown is excluded from laytime

A vessel breakdown is a delay for which the owner is responsible. Laytime is the time allowed to the charterer to load or discharge: it is therefore paused during the breakdown, and that time is not counted as time used. Without this rule, the charterer would pay demurrage for a delay they did not cause. This rule is inspired by clause 7 of the ASBATANKVOY form (teaching assumption, not a real charter party).

Example: 24 h of laytime allowed, an operation of 26 h in total, including 3 h of vessel breakdown. Without the breakdown rule, the calculation would give 2 h on demurrage. With it, the time used is 23 h, so 0 h on demurrage and 0 USD.

## Time bar (project assumption)

Rule used:

- `time_bar_days` field in `CharterParty`, set to **90 days** by default. This is a
  **fictitious value**.
- A demurrage claim is in time if its date is less than or equal to `OPS_END` +
  `time_bar_days`: the exact moment of the deadline counts. The `is_claim_in_time` function
  makes this check.

Reasoning:

- The basic ASBATANKVOY form contains no time bar. It is added by additional clauses in real
  charter parties (e.g. the Amalie Essberger case, 2019, on an amended ASBATANKVOY charter
  party).
- The law firm HFW (article "Demurrage time bar clauses") states that this period is often
  90 days and that it runs from the completion of discharge. We use `OPS_END` as a simplified
  substitute.
- Mr Becard's course (lecture 1, slide 59) mentions that contracts contain a time bar, without
  giving a duration.
- The value of 90 days is therefore an order of magnitude cited in practice, not a general
  rule: each charter party sets its own period.

Limitations:

- The supporting documents required (time sheets, NOR, pumping logs, letters of protest) are
  not modelled.
- The consequences of a missing document (claim lost in full or in part) are not modelled:
  the case law is divided (Eternity 2008 against the non-binding opinion in Amalie Essberger
  2019).
- The actual starting point is often the completion of discharge of the last parcel, not
  `OPS_END`.

## Despatch: not modelled

Despatch is an amount payable by the owner to the charterer if loading or discharging is completed before laytime expires (BIMCO definition, Laytime Definitions for Charter Parties 2013). It is due only if the charter party provides for it, most often at half the demurrage rate (Schofield, Laytime and Demurrage). It is common in dry bulk but rare in tanker charter parties (Trans-Lex, principle X.1), and the ASBATANKVOY form consulted contains none.

For this reason, it is not modelled: when laytime is not exceeded, the result is 0 h on demurrage and 0 USD, even if some laytime is left unused. This choice is a simplification linked to the scope of the project, not a claim that despatch never exists on a tanker.

Possible extension: add a despatch factor (0.5, for example) and a calculation basis, "working time saved" or "all time saved"; the choice between them changes the result.

## Cost and margin (v1)

The `src/margin.py` module calculates the margin of a diesel cargo bought FOB and sold CIF.
The inputs are grouped in `CargoDeal`; `compute_margin` returns the detail of each item
(`MarginBreakdown`), not only the margin. All values are fictitious.

Formulas:

- revenue = CIF price × tonnes
- purchase = FOB price × tonnes
- freight = flat rate × WS / 100 × tonnes (WS 120 = 120% of the flat rate)
- insurance = insurance rate × 110% × value of the sale invoice (the revenue)
- margin = revenue − purchase − freight − insurance − demurrage
- margin per tonne = margin / tonnes

Example (case N, fictitious): 37,000 t, FOB 700 USD/t, CIF 735 USD/t, flat rate 20 USD/t,
WS 120, insurance 0.2%, demurrage 6,250 USD. Freight 24 USD/t, or 888,000 USD; revenue
27,195,000; purchase 25,900,000; insurance 59,829; margin 340,921 USD, or about 9.21 USD/t.

Assumptions:

- **Demurrage**: it comes from the laytime engine (amount returned by `compute_laytime`).
  Project assumption: the seller bears it and does not pass it on to the buyer. All the
  demurrage is therefore deducted from the seller's margin.
- **Insurance**: cover of 110% of the value of the sale invoice (source: course).
- **Rounding**: no rounding during the calculation, floats are kept; only the display rounds.
- **Consistency checks** (`ValueError`, message in French and in English): negative or zero
  quantity, negative FOB price, CIF price or flat rate, negative or zero WS, negative
  insurance rate, negative demurrage. Prices, flat rate, insurance rate and demurrage equal
  to 0 are accepted.

Limitations:

- no financing cost;
- no quality adjustment;
- no product losses in transit;
- no inspection costs;
- no minimum quantity or WS overage (freight calculated on the actual quantity, at the same
  WS for every tonne).

## Python example

The `src/cargo_result.py` module links laytime and margin: `compute_cargo_result` calculates
the demurrage with the laytime engine, then the margin with that amount.

Example (case O, **fictitious** values), to be run from the `src/` folder:

```python
from datetime import datetime

from cargo_result import compute_cargo_result
from margin import CargoDeal
from models import PORT_TZ, CharterParty, Event, EventType

charter_party = CharterParty(
    laytime_allowed_hours=24, demurrage_rate_usd_per_day=25_000, nor_grace_hours=6
)
events = [
    Event(EventType.NOR_TENDERED, datetime(2026, 1, 5, 8, tzinfo=PORT_TZ)),
    Event(EventType.OPS_START, datetime(2026, 1, 5, 15, tzinfo=PORT_TZ)),
    Event(EventType.OPS_END, datetime(2026, 1, 8, 14, tzinfo=PORT_TZ)),
]
deal = CargoDeal(
    quantity_mt=37_000,
    fob_price_usd_per_mt=700,
    cif_price_usd_per_mt=735,
    flat_rate_usd_per_mt=20,
    worldscale_points=120,
    insurance_rate=0.002,
)

result = compute_cargo_result(charter_party, events, deal)

print(f"Laytime used: {result.laytime.used_hours:.0f} h")
print(f"Time on demurrage: {result.laytime.demurrage_hours:.0f} h")
print(f"Demurrage: {result.laytime.demurrage_usd:.0f} USD")
print(f"Margin before demurrage: {result.margin_without_demurrage_usd:.0f} USD")
print(f"Margin: {result.margin.margin_usd:.0f} USD")
print(f"Margin per tonne: {result.margin.margin_usd_per_mt:.5f} USD/t")
print(f"Share absorbed by demurrage: {result.demurrage_share:.1%}")
```

Result:

```
Laytime used: 72 h
Time on demurrage: 48 h
Demurrage: 50000 USD
Margin before demurrage: 347171 USD
Margin: 297171 USD
Margin per tonne: 8.03165 USD/t
Share absorbed by demurrage: 14.4%
```

Laytime starts on Monday at 14:00 (NOR + 6 h) and the operation ends on Thursday at 14:00:
72 h, 48 h of which are beyond the 24 h allowed.

Assumptions:

- **Demurrage calculated, not entered**: `demurrage_usd` must stay at 0 (default value) in
  `CargoDeal`. Otherwise, the code raises a `ValueError`.
- **Share absorbed** = demurrage / margin before demurrage, as a fraction. It exceeds 1 (100%)
  if the demurrage is greater than that margin. If the margin before demurrage is zero or
  negative, the share is meaningless: the code returns `None`.
