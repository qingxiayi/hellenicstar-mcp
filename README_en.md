# HellenicStar Astrology MCP Server

The [hosted service](https://hellenicstar.com/mcp/support) runs v0.1.20 with **50 tools**, including two new karmic chart calculations. Connect at `https://hellenicstar.com/mcp`.

[![License: AGPL v3](https://img.shields.io/badge/License-AGPL_v3-blue.svg)](LICENSE)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/)
[![MCP](https://img.shields.io/badge/Protocol-MCP-orange.svg)](https://modelcontextprotocol.io/)

[English](README_en.md) | [中文说明](README.md)

**HellenicStar Astrology MCP** is a standalone astronomical calculation and Hellenistic astrology MCP (Model Context Protocol) server with **48 tools in the v0.1.19 repository source** for AI agents (Claude Desktop, Cursor, Codex, WorkBuddy, etc.). Deployed instances may differ; inspect their `tools/list`. Natal priorities v4 separates the Jones perspective into `jones_view`, with a side-by-side `view_comparison`. Jones no longer promotes natal priority membership or attention groups (`attention_layers` v3). Complete profiles and relationship facts remain unchanged; lists can change because the former Jones anchor is removed. See [parallel views and migration](docs/natal-jones-parallel-view.md). Deployment evidence is recorded separately.

By coupling the classical Swiss Ephemeris engine with rigorous Hellenistic rules and structured claim verification, it supplies calculated chart data and checks submitted factual claims. These checks do not guarantee that an LLM’s final interpretation is accurate or free of hallucinations.

---

## Karmic astrology on the hosted service

- **One person** · Compare natal placements, D12 duads and the 12th harmonic (H12), including lunar neighbors and conjunctions to the natal chart. Try “Compare the Moon’s sign in my natal, D12 and H12 charts.”
- **Two people** · Compare nodal axes, traditional rulers and each person’s contacts with the Davison chart. Try “In our karmic synastry, which aspects connect my nodal axis to their Sun, Moon and Ascendant?”

Provide each person’s birth date, local time to the minute and birthplace. Both tools return data tables. Past and future life labels are symbolic and cannot establish identities or predict events.

For local installations, check the tool list for `calculate_karmic_charts` and `calculate_karmic_synastry`.

## Guided requests and direct professional use

Describe a goal in everyday language, or specify a tool, technique and supported parameters directly. Workflow discovery is optional; explicit requests keep their methods, time ranges and output scope, including multiple techniques. Reuse confirmed inputs and report unsupported settings rather than substituting them.

Focused questions can select relevant fields. Full research data remains available and is still the API default. Large relationship results may exceed a client's response limit; calculation success alone does not prove complete delivery. See the [agent protocol](docs/mcp-agent-protocol.md).

## Quick Start

Follow [Quick start (English / 中文)](docs/quickstart.md#english): install Python 3.12
and system dependencies, run the real MCP smoke check, then configure your client.
The first example uses coordinates and needs no city database, AMap key or model API key.
Current CI covers macOS and Linux with Python 3.12; native Windows and other Python
versions are outside that CI matrix. Automatic client configuration depends on the
client and granted permissions. PNG display requires MCP image-content support.

## Why HellenicStar MCP?

[planet condition views](docs/natal-condition-views.md) compare active-sect dignity with explicit 3/2/1 triplicity credits, alongside house, motion, angle-distance and dispositor facts. They do not alter focus selection or reception rules and are not a full PNA implementation. See the release verification record for deployment status.

[purpose-specific relationship views](docs/natal-relationship-views.md) add `relationship_views` to `calculate_natal_salience`: separate dependency, direct-aspect and remaining-context lists, with both endpoint states and sources. All original associations are retained; the default remains 6 degrees. These lists do not establish resource efficacy or remedies. See the release verification record for deployment status.

`calculate_natal_salience` extracts rule-based natal priorities from the complete graph: terminal groups, main external entries, multiple candidate categories and complete planet profiles. It defaults to a uniform inclusive 6-degree natal aspect view; 8/10-degree views remain explicit alternatives. It compares seven- and ten-origin scopes without scores or a mandatory single core. A layered reading plan starts with all terminals and maximal configurations; an evidence matrix distinguishes selection from context, and resource checks reference specific states/aspects. Candidate coverage is not a concise shortlist. Role index v4 and resource dimensions v3 separate structural roles and resource relationships, counterpart state and topic applicability without a global importance or support grade. Profiles expose triplicity roles, intrinsic conditions, and candidate routes through dispositors, dignity relations, all five major aspects and shared configurations. Reception facts separate host/guest direction, dignity bases, sign geometry and the selected degree-aspect view; applying/separating is computed from relative speed, with bounded first-exact searches and station/ingress facts. Four explicit reception criteria are selectable; no unlimited perfection or efficacy claim. Calculation and selection only; the experimental interpretation policy has been withdrawn. See [rules and limitations](docs/natal-salience.md).

Generated prose can contain incorrect coordinates, house assignments or aspects. Recompute and check the specific fields used in an interpretation.

HellenicStar separates **Computation** from **Interpretation**:
1. **Calculation Engine**: Uses Swiss Ephemeris (`pyswisseph3` for positions and houses, `pyswisseph` for eclipse searches) with mean lunar nodes throughout (including legacy true_*_lunar_node fields) and IANA civil-time handling. Registered regression checks and selected external comparisons are documented in [release evidence](docs/release-status.md); they do not certify every algorithm or input.
2. **Structured Fact Verification**: Registered calculation tools validate their output contracts and attach a `calculation_reference` to successful results. LLMs can call `verify_calculation_claims` or `verify_natal_claims` to audit their own draft against recomputed facts before presenting interpretations.
3. **Local-First Deployment**: Calculations can run locally with coordinate input or an installed offline location database. Optional AMap lookup and remote HTTP deployment are also available. A connected AI client may send birth data and tool results to its model provider; local MCP execution alone does not guarantee that data stays on the computer.

---

## Core Capabilities (48 Tools)

- **Planetary Aspect Cycles & Arabic Lots**:
  - `scan_planetary_aspects`: Scan multi-decade exact aspects, orb windows, and year summaries for arbitrary celestial body pairs.
  - `calculate_lots`: Calculate Hellenistic and Arabic lots on demand with formulas and sect reversal info.
- **Natal structure graph**: `calculate_natal_structure_graph` returns the full factual graph; [natal priorities](docs/natal-salience.md) and the [parallel Jones view](docs/natal-jones-parallel-view.md) provide separate review perspectives.

### 1. High-Precision Natal & Astronomical Charting
- **House Systems**: Seven systems for general charts, defaulting to disclosed Placidus; method-specific limits remain explicit.
- **Geocoding & Historical DST**: WGS-84 coordinate resolution via `resolve_birth_coordinates`; IANA-based historical civil-time handling, with explicit fold choices for ambiguous repeated times.
- **Ephemeris Data**: Planetary coordinates, lunar nodes and Chiron from the configured Swiss Ephemeris files. Node convention, numerical method and validation coverage depend on the tool; no uniform sub-arcsecond accuracy claim is made for all outputs.

### 2. Classical & Hellenistic Astrology Suite
- **Sect & Triplicity**: Diurnal/nocturnal sect identification and Dorothean triplicity ruler roles; life-stage interpretation remains separate.
- **Essential Dignities**: Computes dignity fields for Domicile, Exaltation, Triplicity, Bounds (Egyptian terms), and Decans (Chaldean faces) with the configured scoring rules and disclosed provenance.
- **Solar States**: Cazimi (<17'), Combust (<8.5°), Under the Beams (<17°), and orientality status.
- **Arabic Parts & Lots**: Accurate daytime/nighttime calculation of the Part of Fortune, Part of Spirit, and additional Hellenistic lots, including Whole Sign Fortune chart projection.
- **Time Lords**: Complete Zodiacal Releasing (L1 through L4 periods, peaking, and loosening of the bond) and Firdaria planetary rulers.

### 3. Predictive & Dynamic Timing
- **Returns**: Solar Return and Lunar Return precision calculation and chart generation.
- **Progressions & Arcs**: Secondary Progressions, Progressed Lunation cycle phases, and Solar Arc directions.
- **Transits & Cycles**: Transit biwheels, Saturn-Jupiter cycle tracking, transit lifetime timelines, and aspect windows.

### 4. Synastry & Relationship Dynamics
- Dual-wheel Synastry comparison charts.
- Midpoint Composite Charts and Davison Relationship Time-Space Charts.
- Relocation charts with preserved natal geometry.

### 5. High-Resolution Visual Rendering
- Automatic generation of SVG/PNG natal wheels, dual-wheel transit charts, and Marc Edmund Jones planetary pattern geometry where supported by the renderer.

---

## Saturn–Jupiter Lifetime Tables and Panorama

Look up when Saturn and Jupiter cross natal angles, enter houses, and return across the same boundary during retrograde motion. The tables support dated lookups and comparisons across life stages; the panorama makes the longer sequence visible.

| Tool | Output | Range and options |
| --- | --- | --- |
| `calculate_saturn_jupiter_cycles` | First direct crossing per natal angle series, with a separate 10° birth marker convention. Includes conjunctions, waxing squares, oppositions and waning squares between transiting Saturn and Jupiter; quadrant phases and cycle position on a selected date | Birth to age 80 by default; `max_age` accepts 1–120; `as_of` selects the reference date |
| `calculate_transits_to_natal` | All exact angle crossings, including retrograde and repeat passages, with contact order | Set `target_scope="axes"` and `planet="saturn"` or `"jupiter"` for up to three years per call |
| `calculate_house_ingresses` | Entries into the twelve natal Placidus houses, including direct entries, retrograde re-entries, exit times and durations | Ages 0–84, ending before the 85th birthday; optional planet and date filters |
| `render_saturn_jupiter_cycles` | A 1200 × 660 PNG panorama with angle-crossing nodes, MC / ASC–DSC / IC reference lines, label collision avoidance and an age marker for the reference date | Birth to age 80 by default; accepts `max_age`, `as_of` and a name label |

Example request after providing birth details and a resolved `location_id`: “Draw my Saturn–Jupiter panorama, then list angle crossings and house entries over the next three years, including retrograde returns.” Wave height represents chart geometry, not success or hardship. Crossings do not establish that a particular real-world event will occur.

## Multi-Technique Timeline and Lifetime Transit Overview

- **`calculate_timeline_synthesis`** combines 1–3 birthplace calendar or rolling years of Firdaria major/sub-periods, Zodiacal Releasing L1/L2 periods, progressed Sun/Moon sign ingresses, progressed planetary hard aspects to natal planets/angles, and Jupiter-through-Pluto major aspects to ten natal planets plus conjunctions only to natal angles. Repeated exact transit contacts retain series IDs and individual timestamps.
- **Duration and background**: `aspect_windows` includes transit/progression orb intervals even without an exact hit during the query. Boundaries outside the bounded search remain null with an explicit reason. `progressed_context` gives the initial progressed lunation phase, Sun/Moon signs and phase changes. Orb membership is not the duration of a life event. See [field details](docs/timeline-synthesis.md).
- **Reading views (v4)**: adds actual interval intersections, one-hop natal context and three reading layers over existing data. Equivalent axis contacts are deduplicated in the new views; raw records stay intact. No additional forecasting techniques or inferred psychological themes. See [rules and boundaries](docs/timeline-synthesis.md).
- **30-day resonance grouping** starts from an exact event, collects events on the same target within the following 30 days, and includes same-target periods active at those event times. A group requires at least two techniques. These are rule-based cross-references, not validated predictions or measures of event probability or severity.
- **`calculate_lifetime_transit_summary`** groups exact transit counts into twelve chapters across ages 0–84, split by planet, speed group and angle/point target. Chapters start at seven-year intervals; the final chapter covers ages 77–84 and ends before the 85th birthday. Counts are not measures of stress or fortune.
- **`calculate_transits_to_natal`** retrieves dated Jupiter, Mars, Saturn, Uranus, Neptune and Pluto events over a window of up to three years. Natal angles support conjunctions only; natal points use the supported major aspects. No angle conjunctions does not mean no other angle aspects.

See [docs/tools.md](docs/tools.md) for the complete tool list.

## Installation and validation

Use the [shared quick-start guide](docs/quickstart.md) for installation, client configuration,
coordinate-based calculation, PNG rendering and positive/negative claim verification.
For contributor checks, install `requirements-dev.lock`, build the optional GeoNames
city database as described in [the Chinese README](README.md#可复现的离线地名库), then run
`bash scripts/verify.sh`. Runtime dependencies alone do not provide all independent
comparison libraries; missing optional comparisons are skips, not passes.
See [current release evidence](docs/release-status.md) for tested platforms and limits.

## Scope & Non-Goals

- **In Scope**: Local-first calculation engine, structured verifiable facts, clean visual chart generation, and transparent algorithm registry.
- **Out of Scope**: Multi-tenant SaaS infrastructure, commercial billing/subscriptions, or AI chat wrappers. The MCP does not require or consume any model API keys.

---

## License & Attribution

- Released under the **GNU Affero General Public License v3.0 (AGPL-3.0)**.
- Astronomical calculation core relies on **Swiss Ephemeris** (AGPL-3.0 / Professional dual license).
- Geographic resolution utilizes **GeoNames** (CC BY 4.0) and **timezonefinder**.
- See [NOTICE.md](NOTICE.md) for full third-party notices and licenses.

## Feedback, contributions and use cases

Use, commercial use and modification are welcome under [AGPL-3.0](LICENSE) and applicable third-party licenses.
Feedback and contributions are voluntary; registration is not required to use the project.

- [Report a problem](https://github.com/qingxiayi/hellenicstar-mcp/issues/new?template=bug_report.md): installation, tool calls, calculations or rendering. The template helps you provide reproduction details.
- [Suggest an improvement](https://github.com/qingxiayi/hellenicstar-mcp/issues/new?template=feature_request.md): explain the problem you want to solve; no coding required.
- [Share your use case](https://github.com/qingxiayi/hellenicstar-mcp/issues/new?template=showcase.md): optionally tell us what you built. Featuring it in project documentation requires your explicit permission.
- [Contribute code or documentation](CONTRIBUTING.md): submit a PR for maintainer review. Contributors retain copyright and provide their changes under the project license.

Issues and PRs are public. Never upload private birth records, personal stories, credentials or unredacted logs.
For calculation differences, identify reference sources and settings, using synthetic or lawfully public cases.
See [SECURITY.md](SECURITY.md) for sensitive reports.


## Relationship observation

Two new tools expose deterministic relationship observations and separate caller-owned human notes. Contacts are counted once, with two directional views and bounded natal context. Love, friendship, work and family contexts select observation angles without removing geometry. Natal mean nodes and the existing natal priorities v4 are preserved; no compatibility score or psychological diagnosis.

[API and boundaries](docs/relationship-observation.md) · [Timing options](docs/relationship-observation-timing.md)

## Releases and platform configuration

[Source releases](https://github.com/qingxiayi/hellenicstar-mcp/releases) · [Glama build configuration and distribution](docs/distribution.md)

For the next year from an explicit date use `start_date="YYYY-MM-DD", span_years=1`; for calendar year 2027 use `target_year=2027, span_years=1`. The start selectors are mutually exclusive. The anniversary end is exclusive; `settings.query_range` records the resolved local/UTC bounds.

General chart data and rendering support Placidus, Whole Sign, Equal, Koch, Regiomontanus, Porphyry and Campanus. Method-specific tools keep explicit restrictions; see [house-system support](docs/house-systems.md).
