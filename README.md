# 6GSimo 1.6H

**6GSimo 1.6H** is a **packet-level 6G core network simulator**. You run a scenario, watch messages on the terminal, and inspect two output files that explain what happened inside the network.

Install as the Python package **`sixg-sim`** (`import sixg_sim`). Release **1.6H** (`1.6+6H` in `pyproject.toml` for pip compatibility).

**Repository:** [github.com/bogdusc282/6GSimo-1.6H](https://github.com/bogdusc282/6GSimo-1.6H)

---

## What you need

- **Python 3.10+**
- **NumPy** (installed automatically with the package)

On Debian/Ubuntu, system Python is **externally managed** (PEP 668), so install into a virtual environment rather than with bare `pip install`.

```bash
cd /path/to/6GSimo-1.6H   # your clone directory, e.g. ~/projects/6GSimo-1.6H
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

If `python3 -m venv` fails, install the venv module first:

```bash
sudo apt install python3-venv python3-full
```

---

## How to run

Activate the virtual environment if you have not already (`source .venv/bin/activate`).

The easiest way to start:

```bash
sixg-demo
```

This runs the default scenario (`demo_simple.py`) for **300 seconds** of simulated time, shows a welcome banner and live animation (in an interactive terminal), and writes output files under `sixg_sim/examples/`.

### Other useful commands

```bash
# Shorter run (good for a first look)
python -m sixg_sim --until 60

# Explicit scenario path
python -m sixg_sim --scenario sixg_sim/examples/demo_simple.py --until 60

# Busier topology (more UEs, edge UPFs, heavier load)
python -m sixg_sim --scenario sixg_sim/examples/demo_complex.py --until 120
```

| Option | Meaning |
|--------|---------|
| `--scenario PATH` | Python scenario file (default: `demo_simple.py`) |
| `--until SECONDS` | Stop when simulated time reaches this value (default `300`) |
| `--packet-log FILE` | Name for the packet trace CSV (default: `packet_lifecycle.csv`, saved next to the scenario) |

| Environment variable | Effect |
|---------------------|--------|
| `SIXG_SIM_NO_BANNER=1` | Skip the welcome banner |
| `SIXG_SIM_NO_ANIMATION=1` | Skip the live run animation |
| `NO_COLOR=1` | Plain terminal colours |

---

## What the simulator does (in one minute)

6GSimo models a small **3GPP-style core**: UE → RAN (gNB) → AMF / SMF / PCF → UPF → data network (DN).

- **User-plane packets** are the traffic UEs send toward the DN (or each other).
- **Control-plane packets** set up registration and PDU sessions at the start of a run.
- Each network function has a **queue** and a **server** — packets wait and get served one at a time, which creates realistic delay under load.

When a run finishes, you get:

1. **Terminal lines** — quick summary.
2. **`summary.json`** — aggregated statistics (next to the scenario `.py` file).
3. **`packet_lifecycle.csv`** — per-hop trace of individual packets (same folder).

### Topologies (`demo_simple` and `demo_complex`)

Both demos use the default **AI single control plane** (`CP_AI_SINGLE`). In 6GSimo this is an **AI-assisted signalling module integrated at the AMF**: selected control messages enter a dedicated **AI decision server** (~500 ms nominal service time, FIFO queueing, token/cost accounting) before AMF applies the outcome and coordinates SMF and PCF through the normal 3GPP-style session and policy steps. The diagrams mark `[AI CP]` on AMF because that is where this release hosts the control-plane intelligence — not because SMF or PCF are outside the control plane in a real core.

Legend: `[AI CP]` = AI decision server at AMF · `~~~` = user-plane traffic (after session setup)

**Simple demo** (`sixg-demo` / `demo_simple.py`) — 1 UE, star topology:

```text
Control plane (registration + PDU session)     User plane (steady traffic)
──────────────────────────────────────────     ───────────────────────────

              ┌─────────────┐
              │  [ AI CP ]  │  AI decision stage (~500 ms)
              └──────┬──────┘
                     │
  UE1 ─── RAN1 ─── AMF1 ─── SMF1 ─── PCF1
                     │         │
                     │         └── rule install ──► UPF1
                     │
                     └── forwards session work to SMF / PCF

  UE1 ═══════════════════════════════════════► RAN1 ~~~ UPF1 ~~~ DN
```

**Complex demo** (`demo_complex.py`) — 4 UEs, 4 gNBs, tiered UPFs, heavier load:

```text
Control / signalling (all UEs register via AMF1)     User plane (uplink example)
────────────────────────────────────────────────     ─────────────────────────

                         ┌─────────────┐
                         │  [ AI CP ]  │  overload at UPF can trigger
                         └──────┬──────┘  extra CP requests on AMF
                                │
  UE1 ── gNB_1 ──┐              │
  UE2 ── gNB_2 ──┼── AMF1 ──────┼── SMF1 ── PCF1
  UE3 ── gNB_3 ──┤              │      │
  UE4 ── gNB_4 ──┘              │      ├──► UPF_EDGE_1  (serves UE1, UE2)
                                │      ├──► UPF_EDGE_2  (serves UE3, UE4)
                                │      └──► UPF_CORE   (anchor toward DN)

  UE1/2: gNB_1/2 ══════► UPF_EDGE_1 ~~~ UPF_CORE ~~~ DN
  UE3/4: gNB_3/4 ══════► UPF_EDGE_2 ~~~ UPF_CORE ~~~ DN
         (UE3→UE4 traffic hairpins back through DN / UPF chain)
```

On **`demo_simple`**, expect about **3 AI CP decisions** per UE at startup (registration + session). On **`demo_complex`**, more UEs mean more setup decisions; UPF overload can add further CP events on AMF.

---

## Control plane: Single AI

6GSimo 1.6H defaults to a **single-stage AI control plane** (`CP_AI_SINGLE`): a dedicated **AI decision server** at the AMF with FIFO queueing, per-decision latency modelling, and LLM-style **token/cost accounting** — built for packet-level experiments on AI-in-the-loop signalling. Runs stay self-contained in the simulator (no external inference API required).

Service time can be made random with `CONTROL_PLANE_AI_LATENCY_DIST=exponential` (default is `deterministic`).

Optional token / pricing knobs (for cost experiments):

| Variable | Default | Effect |
|----------|---------|--------|
| `CP_TOKENS_INPUT` | 2000 | Input tokens counted per AI decision |
| `CP_TOKENS_OUTPUT` | 1000 | Output tokens per AI decision |
| `CP_PRICE_PER_1M_INPUT` | 5.0 | Price model ($/1M input tokens) |
| `CP_PRICE_PER_1M_OUTPUT` | 30.0 | Price model ($/1M output tokens) |

On a short **`demo_simple`** run you typically see **3 AI decisions** near the start (registration + session setup), then mostly user traffic.

See **[Advanced](#advanced)** for which network functions use the control plane and where it is implemented in code.

---

## Understanding terminal output

After the simulation (and animation, if enabled), the CLI prints lines like:

```text
Simulation finished at t=60.000543s, events remaining=2, DN packets=491
Control plane summary: mode=CP_AI_SINGLE, decisions=3, ai_calls=3, tokens=9000, ...
Packet lifecycle CSV written to .../packet_lifecycle.csv
Summary JSON written to .../summary.json
```

### `Simulation finished` line

| Part | Meaning |
|------|---------|
| `t=...` | Simulated clock when the run stopped (matches `--until` closely). |
| `events remaining=...` | Events still scheduled but not processed (usually a small leftover). |
| `DN packets=...` | User packets successfully delivered to the **data network** — your main throughput number. |

### `Control plane summary` line

| Part | Meaning |
|------|---------|
| `mode=CP_AI_SINGLE` | Single-stage AI control plane (default in 1.6H). |
| `decisions=...` | How many CP decisions completed. |
| `ai_calls=...` | AI stages invoked (one per decision in single-stage mode). |
| `tokens=...` | Total tokens accounted across decisions. |
| `total_cp_latency_s` | Sum of wait + service time for all CP decisions. |
| `avg_cp_latency_s` | Average end-to-end latency per CP decision. |
| `avg_cp_waiting_s` | Average time decisions spent waiting in the CP queue. |
| `avg_cp_service_s` | Average AI service time per decision. |
| `dist=...` | `deterministic` or `exponential` AI service times. |
| `in_tok`, `out_tok`, `llm_cost` | Token and cost breakdown when pricing is enabled. |

### File path lines

Confirm where **`packet_lifecycle.csv`** and **`summary.json`** were written. Both are placed in the **same directory as the scenario file** (for the default run: `sixg_sim/examples/`).

### Warnings (stderr)

| Message | Meaning |
|---------|---------|
| `packet tracing is disabled` | The scenario turned tracing off; the CSV will be empty. |
| `packet lifecycle log capped at 500000 rows` | Trace hit the row limit; use a shorter `--until` or a lighter scenario. |

### Optional: `S3_super episode metrics` line

Printed only when the scenario enables overload episode tracking (e.g. **`demo_complex`**). It reports how often the UPF entered a degraded (slow) state and related backlog integrals. The same numbers appear in `summary.json`.

---

## `summary.json` — run report

Open in any text editor or JSON viewer.

### Top level

| Field | Meaning |
|-------|---------|
| `scenario_py` | Absolute path to the scenario that was run. |
| `until_s` | Horizon from `--until`. |
| `sim_time_s` | Actual simulated time at end. |

### `control_plane` block

| Field | Meaning |
|-------|---------|
| `control_plane_mode` | `CP_AI_SINGLE` |
| `cp_decision_count` | Number of completed CP decisions. |
| `cp_total_waiting_time_s` | Total queue wait at the AI CP server. |
| `cp_total_service_time_s` | Total AI processing time. |
| `cp_total_latency_time_s` | Wait + service summed over all decisions. |
| `avg_cp_waiting_s`, `avg_cp_service_s`, `avg_cp_latency_s` | Per-decision averages. |
| `ai_calls_total`, `tokens_used_total`, `llm_cost_total` | AI usage and cost. |
| `cp_decision_log` | List of per-decision records (`t_arrival_s`, `wait_time_s`, `service_time_s`, `latency_time_s`, `ai_calls`). |

**Tip:** On a light run, `cp_decision_count` stays at **3** after setup while `DN packets` in the terminal keeps growing — most of the run is user traffic, not control plane.

### `nodes` block

One entry per network function (`UE1`, `gNB_1`, `UPF`, `DN`, …).

| Field | Meaning |
|-------|---------|
| `drop_count` | Packets dropped because the ingress queue was full. |
| `queue_capacity` | Max waiting packets (`null` = unlimited). |
| `max_queue_depth` | Largest backlog seen. |
| `avg_queue_depth` | Average waiting depth (sample-based). |

### User-plane UPF fields (top level)

| Field | Meaning |
|-------|---------|
| `avg_upf_latency_s` | Mean time packets spent at the UPF (queue + service). |
| `p99_upf_latency_s` | 99th percentile UPF delay. |
| `upf_drop_count` | Packets dropped at any UPF. |
| `upf_latency_sample_count` | How many packets contributed a latency sample. |

---

## `packet_lifecycle.csv` — packet trace

This CSV is the **detailed story** of packets moving through the core. One packet produces many rows as it is queued, served, and forwarded.

**Tip:** On long or busy runs the file can become **very large** (capped at 500 000 rows). For learning, use `--until 10` or `--until 60` first.

### Columns

| Column | Meaning |
|--------|---------|
| `time_s` | Simulated time of this event. |
| `trace_id` | ID for one logical packet (e.g. `p1`, `p180`) — **filter on this to follow one journey**. |
| `phase` | Event kind (see table below). |
| `at_entity` | Network function where it happened (`UE1`, `gNB_1`, `UPF`, …). |
| `peer` | Neighbour on a link or route hop, if any. |
| `plane` | `user` or `control`. |
| `summary` | Short label (message type or event name). |
| `detail` | Extra text (queue depth, service time, drop reason, …). |
| `line` | Human-readable log line (same information, one string). |
| `queue_depth` | Snapshot of waiting packets when relevant. |
| `queue_capacity` | Queue limit at that entity when relevant. |
| `latency_upf_s` | On `UPF_LATENCY` rows: total UPF sojourn for that packet. |

### Common `phase` values

| Phase | What happened |
|-------|----------------|
| `PACKET_CREATION` | UE emitted a new user-plane PDU. |
| `LINK_TX` | Packet sent on a link; `detail` includes propagation delay and arrival time. |
| `INGRESS` | Packet arrived at an entity’s queue. |
| `NODE_START` | Entity began serving the packet (`detail` often has `service_s=...`). |
| `NODE_END` | Entity finished serving the packet. |
| `NODE_PASS` | Zero-service hop (e.g. DN immediately forwards). |
| `UPF_LATENCY` | UPF sojourn time recorded for this packet. |
| `QUEUE_DEPTH` | Queue depth changed (`enqueue` / `dequeue`); `trace_id` may be empty. |
| `DROP` | Packet dropped (queue full or policy). |

### How to follow one packet

1. Pick a `trace_id` (e.g. `p1` from the first control-plane rows).
2. Filter the CSV to that id and sort by `time_s`.
3. Read the sequence:

```text
LINK_TX → INGRESS → NODE_START → NODE_END → LINK_TX → … → INGRESS @ DN
```

**Control setup (start of run):** look for `plane=control` and summaries like `NAS_REGISTRATION_REQUEST` — path UE → RAN → AMF → …

**User traffic (most of the run):** `plane=user` rows showing UE → RAN → UPF → DN.

### Relating the CSV to `summary.json`

| Question | Where to look |
|----------|----------------|
| How many packets reached the DN? | Terminal `DN packets=` |
| Average UPF delay? | `summary.json` → `avg_upf_latency_s` |
| Why was one packet slow? | CSV → filter `trace_id`, check `queue_depth` and `UPF_LATENCY` |
| How busy was the AI control plane? | `summary.json` → `control_plane` |
| Were packets dropped? | `summary.json` → `nodes.*.drop_count`; CSV `phase=DROP` |

### Suggested first exercise

```bash
python -m sixg_sim --until 10
```

1. Read the **terminal** lines.
2. Open **`summary.json`** → check `control_plane` and `avg_upf_latency_s`.
3. Open **`packet_lifecycle.csv`** → filter `trace_id=p1` and walk through the hops.

---

## Advanced

### AI single control plane (`CP_AI_SINGLE`)

Default mode (`CONTROL_PLANE_MODE=1`, unset env). Implementation: `sixg_sim/control_plane.py` (`ControlPlaneAISingle`); wired at scenario start via `ensure_default_control_plane()`.

`ControlPlaneAISingle` models an **AI-assisted control-plane path** as a first-class discrete-event subsystem: requests queue at a single-server **AI decision stage** (~500 ms nominal; deterministic or exponential service times), metrics capture wait/service/latency per decision, and an **LLM inference cost model** records tokens and estimated spend. Decisions gate AMF actions on registration and PDU-session signalling (`build_decision` → `_apply_control_plane_decision`). The design targets reproducible research on **how AI latency and load interact with core signalling**, while keeping SMF/PCF session and policy procedures explicit in the packet trace.

**Flow:** control packet arrives at AMF → `process_request` → AI decision server (queue + service) → `CP_SERVICE_DONE` timer → `deliver_cp_completion` → AMF `_apply_control_plane_decision` (e.g. send `NAS_REGISTRATION_ACCEPT` or forward `SMF_CREATE_SESSION` to SMF).

Triggered for these control messages at the AMF: `NAS_REGISTRATION_REQUEST`, `PDU_SESSION_ESTABLISHMENT_REQUEST`, `PDU_SESSION_ESTABLISHMENT_ACCEPT`, `PDU_SESSION_QOS_NOTIFY`. Optional overload / event-driven triggers also enqueue CP requests on the AMF (`sixg_sim/s2_event_driven.py`).

### Which network functions use it

| NF | Uses AI single CP? | Role |
|----|-------------------|------|
| **AMF** | **Yes** | Hosts the integrated AI control-plane module; dispatches decisions and applies outcomes on signalling |
| **SMF** | No | Continues PDU session management after AMF releases the flow (`SMF_CREATE_SESSION`, UPF rules) |
| **PCF** | No | Supplies policy responses on the standard SMF↔PCF control path |
| **UPF** | No | User-plane forwarding; overload can *trigger* a CP request on the AMF; may receive `RECONFIGURE_UPF` from a CP decision |
| **RAN / gNB** | No | Access relay only |
| **UE** | No | Originates control signals; does not run CP |
| **DN** | No | Data-network endpoint only |

Other modes (set `CONTROL_PLANE_MODE`): `0` = baseline (10 ms, no AI), `2` = AI double-stage (planning + execution), `3` = hybrid (baseline fallback under load). In all modes the AI control-plane module is **integrated at the AMF** in this release.

---

## License

See **`LICENSE`** (research and academic use; commercial use requires permission).
