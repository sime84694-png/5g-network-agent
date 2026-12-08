from google.adk.agents import Agent

# Lažni podaci o 5G slice-ovima (kasnije ih selimo u PostgreSQL)
SLICES = {
    "embb": {"name": "eMBB (mobilni internet)", "latency_ms": 18, "throughput_mbps": 850, "packet_loss_pct": 0.2, "sla_latency_ms": 30},
    "urllc": {"name": "URLLC (kritične aplikacije)", "latency_ms": 7, "throughput_mbps": 40, "packet_loss_pct": 0.01, "sla_latency_ms": 5},
    "mmtc": {"name": "mMTC (IoT uređaji)", "latency_ms": 95, "throughput_mbps": 2, "packet_loss_pct": 1.1, "sla_latency_ms": 100},
}


def get_slice_kpis(slice_id: str) -> dict:
    """Vraća trenutne KPI-jeve za jedan 5G network slice.

    Args:
        slice_id: ID slice-a: "embb", "urllc" ili "mmtc".

    Returns:
        dict sa statusom, KPI-jevima i podatkom je li SLA za latenciju ispunjen.
    """
    data = SLICES.get(slice_id.lower())
    if data is None:
        return {"status": "error", "message": f"Nepoznat slice '{slice_id}'. Dostupni: {', '.join(SLICES)}"}
    sla_ok = data["latency_ms"] <= data["sla_latency_ms"]
    return {"status": "success", "slice_id": slice_id.lower(), **data, "sla_ok": sla_ok}


root_agent = Agent(
    model="gemini-3.5-flash",
    name="network_agent",
    description="Agent koji prati stanje 5G network slice-ova.",
    instruction=(
        "Ti si agent za nadzor 5G mreže. Kad korisnik pita o stanju slice-a, "
        "uvijek pozovi alat get_slice_kpis i odgovori na temelju njegovih podataka, nikad ne izmišljaj brojke. "
        "Ako SLA nije ispunjen, jasno to naglasi. Odgovaraj kratko, na hrvatskom."
    ),
    tools=[get_slice_kpis],
)
