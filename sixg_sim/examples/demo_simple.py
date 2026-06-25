"""6GSimo — simple demo scenario (default).

One UE on a classic 5GC-style star: UE → RAN → AMF / SMF / PCF → UPF → data network.

- UE registration and PDU session (control-plane signalling)
- Single AI control plane (default in 6GSimo 1.6H)
- Periodic uplink user traffic toward the DN
- Packet tracing → ``summary.json`` and ``packet_lifecycle.csv`` next to this file

Run::

    sixg-demo
    python -m sixg_sim --until 60
"""

from __future__ import annotations

from sixg_sim.scenario import LinkProfile, ScenarioConfig, build_scenario
from sixg_sim.simulation import Simulation


def build_simulation() -> Simulation:
    # build_scenario wires the full topology (UE, RAN, AMF, SMF, PCF, UPF, DN)
    # and starts control-plane + user-plane activity from ScenarioConfig defaults.
    return build_scenario(
        ScenarioConfig(
            # Single subscriber — easiest to follow in packet_lifecycle.csv (trace_id p1, p2, …).
            num_ues=1,
            # Per-link propagation delays (seconds). Defaults: ~0.1 ms radio, 2 ms to AMF, 5 ms UPF→DN, etc.
            link=LinkProfile(),
            # Write one CSV row per hop (LINK_TX, INGRESS, NODE_START, …) for post-run inspection.
            packet_tracing=True,
        )
    )
