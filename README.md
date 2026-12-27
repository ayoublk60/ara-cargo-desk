# ARA Cargo Desk

**English** | [Français](README.fr.md)

A teaching simulator in Python: from the timeline of a port call, it calculates the laytime,
the demurrage and the margin of a diesel cargo loaded in the ARA region
(Amsterdam-Rotterdam-Antwerp).

> **Fictitious data, simplified teaching assumptions.** No real or licensed data. The rules
> are inspired by the blank ASBATANKVOY form (October 1977); this is neither a real charter
> party nor legal advice.

**Status: work in progress.** The laytime engine, the margin calculation (v1) and the
interface all work.

## Example result

Case O (fictitious): 24 h of laytime allowed, demurrage at 25,000 USD per day. The NOR is
tendered on Monday at 08:00 and operations end on Thursday at 14:00.

- Laytime starts on Monday at 14:00 (NOR + 6 h grace period): **72 h used**.
- 72 h − 24 h allowed = **48 h on demurrage**, or **50,000 USD**.
- The margin falls from 347,171 to **297,171 USD**: demurrage absorbs 14.4% of it.

![Result of case O in the interface](docs/interface.png)

## Installation and use

From the project root:

```
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

The page is available in English and French. It is pre-filled with case O. You enter the
timeline (Paris time), the charter party, the cargo and, if needed, vessel breakdowns or
storms.

Run the tests (each case with figures comes from a calculation done by hand):

```
python -m pytest
```

To use the engine without the interface, see the [Python example](docs/assumptions.md#python-example).

The code comments are in French.

## Fictitious scenario

I play the role of a trading operator. The company buys diesel FOB Rotterdam and sells it
CIF Mohammedia (Morocco), a country that imports its diesel because it has had no operating
refinery since 2015. The company charters an MR (Medium Range) tanker and pays the freight,
the insurance and any demurrage. Fictitious assumption: a temporary interruption in
deliveries from one of Morocco's usual suppliers creates the opportunity.

- **Parties**: the supplier in Rotterdam (sells FOB), the shipowner (provides the tanker,
  receives the freight and the demurrage), the insurer and the customer in Morocco (buys CIF).
- **Purchase contract** (fictitious assumption): the FOB buyer (the company) bears the
  demurrage at loading and does not claim it from the supplier.
- **Port call**: the engine calculates the laytime of a single port call, here the loading in
  Rotterdam.

The route illustrates the scenario and does not claim to be an observed trade flow.

| Input (fictitious value) | Value |
| --- | --- |
| Quantity | 37,000 t |
| FOB price / CIF price | 700 / 735 USD/t |
| Flat rate / Worldscale | 20 USD/t / WS 120 |
| Insurance rate | 0.2% |
| Demurrage rate | 25,000 USD per day |
| Laytime allowed | 24 h (36 h in some tests) |
| Grace period after NOR | 6 h (12 h in one test) |

## Laytime rules

Each rule is a simplified teaching assumption. Details and sources are in
[docs/assumptions.md](docs/assumptions.md).

- **Start**: the earlier of NOR + grace period and berthing (clause 6).
- **End**: the end of operations (`OPS_END`), as a simplification; clause 11 refers to the
  disconnection of the hoses.
- **Laytime allowed**: a fixed number of hours, not a rate in tonnes per day.
- **Running hours**: weekends and holidays count. All times are Paris time.
- **Excluded periods** (clause 7): vessel breakdown, passage from anchorage to berth,
  discharge of ballast or slops, night work ban imposed by the owner or the port.
- **Periods that count**: shifting between berths (clause 9), night work ban imposed by the
  charterer or the consignee (clause 7).
- **Waiting for a berth beyond the charterer's control** (clause 6): excluded only if the
  user declares it.
- **Once on demurrage, always on demurrage**: once demurrage has started, an interruption no
  longer removes any time.
- **Half-rate demurrage** (clause 8): storm, fire, explosion, strike or breakdown at the
  charterer's or the supplier's facilities. The event is assumed to delay the operation by
  its full duration. Only one factor per calculation; hours shared with an interruption
  during laytime are not reduced.
- **Amount**: hours on demurrage × daily rate / 24.
- **Time bar**: a claim is in time up to 90 days after `OPS_END` (fictitious duration).
- **Cargo documents**: handled during operations, with no waiting afterwards.
- **Inconsistent data**: rejected with a message in English or French (`ValueError`).

## Cost and margin

The cargo is bought FOB and sold CIF.

- revenue = CIF price × tonnes
- purchase = FOB price × tonnes
- freight = flat rate × WS / 100 × tonnes
- insurance = insurance rate × 110% × revenue
- **margin = revenue − purchase − freight − insurance − demurrage**

Project assumption: the seller bears all the demurrage and does not pass it on to the buyer.

## Known limitations

- **Scope**: tankers on voyage charter only, no dry bulk (GENCON, for example).
- **End of laytime**: `OPS_END` can come after the hoses are disconnected, which favours the
  owner. The steps after pumping are not modelled in detail.
- **Timelines with `BERTH_ALL_FAST`**: their consistency is not checked.
- **Waiting for a berth**: the program does not judge whether it is excusable.
- **Daylight saving time**: not handled, possible 1 h difference.
- **Amounts**: calculated with floats, without accounting rounding.
- **Time bar**: supporting documents and the consequences of a missing one are not modelled.
- **Despatch**: not modelled.
- **Margin**: no financing, quality adjustment, losses in transit or inspection costs, and no
  WS minimum quantity or overage.

## Structure

- `app.py`: Streamlit interface (input and display, no calculation)
- `src/models.py`: data model (vessel, cargo, charter party, events)
- `src/laytime.py`: laytime engine
- `src/margin.py`: cost and margin
- `src/cargo_result.py`: link between the two, the calculated demurrage feeds the margin
- `src/errors.py`: error with a message in French and in English
- `src/texts.py`: interface texts in both languages
- `tests/`: pytest tests, with the fictitious cases calculated by hand
- `docs/assumptions.md`: detailed assumptions, reasoning and sources
