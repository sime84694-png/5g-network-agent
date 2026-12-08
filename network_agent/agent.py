import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from google.adk.agents import Agent
from psycopg.rows import dict_row

from .topology import get_slice_topology

# Lozinka za bazu je u .env u korijenu projekta (ne u kodu)
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

DB_CONN = (
    "host=localhost port=5433 dbname=network user=agent "
    f"password={os.environ['POSTGRES_PASSWORD']}"
)


def _query(sql: str, params: tuple) -> list[dict]:
    """Izvrši SQL upit s parametrima i vrati redove kao listu rječnika."""
    with psycopg.connect(DB_CONN, row_factory=dict_row) as conn:
        return conn.execute(sql, params).fetchall()


def _slice_exists(slice_id: str) -> bool:
    return bool(_query("SELECT 1 FROM slices WHERE slice_id = %s", (slice_id,)))


def get_slice_kpis(slice_id: str) -> dict:
    """Vraća ZADNJE mjerenje KPI-jeva za jedan 5G network slice i je li SLA za latenciju ispunjen.

    Args:
        slice_id: ID slice-a: "embb", "urllc" ili "mmtc".

    Returns:
        dict sa statusom, zadnjim mjerenjem i poljem sla_ok.
    """
    slice_id = slice_id.lower()
    try:
        if not _slice_exists(slice_id):
            return {"status": "error", "message": f"Nepoznat slice '{slice_id}'. Dostupni: embb, urllc, mmtc"}
        row = _query(
            """
            SELECT s.name, s.sla_latency_ms, m.measured_at, m.latency_ms, m.throughput_mbps, m.packet_loss_pct
            FROM slices s JOIN kpi_measurements m USING (slice_id)
            WHERE s.slice_id = %s
            ORDER BY m.measured_at DESC
            LIMIT 1
            """,
            (slice_id,),
        )[0]
    except psycopg.OperationalError:
        return {"status": "error", "message": "Baza nije dostupna. Je li pokrenut Docker kontejner?"}

    return {
        "status": "success",
        "slice_id": slice_id,
        "name": row["name"],
        "measured_at": row["measured_at"].isoformat(),
        "latency_ms": float(row["latency_ms"]),
        "throughput_mbps": float(row["throughput_mbps"]),
        "packet_loss_pct": float(row["packet_loss_pct"]),
        "sla_latency_ms": row["sla_latency_ms"],
        "sla_ok": row["latency_ms"] <= row["sla_latency_ms"],
    }


def get_sla_violations(slice_id: str, hours: int) -> dict:
    """Vraća sva mjerenja u zadnjih N sati u kojima je latencija prekršila SLA za zadani slice.

    Args:
        slice_id: ID slice-a: "embb", "urllc" ili "mmtc".
        hours: koliko sati unatrag gledati, npr. 24.

    Returns:
        dict s brojem kršenja, ukupnim brojem mjerenja i popisom kršenja.
    """
    slice_id = slice_id.lower()
    try:
        if not _slice_exists(slice_id):
            return {"status": "error", "message": f"Nepoznat slice '{slice_id}'. Dostupni: embb, urllc, mmtc"}
        total = _query(
            "SELECT count(*) AS n FROM kpi_measurements WHERE slice_id = %s AND measured_at >= now() - make_interval(hours => %s)",
            (slice_id, hours),
        )[0]["n"]
        rows = _query(
            """
            SELECT m.measured_at, m.latency_ms, s.sla_latency_ms
            FROM kpi_measurements m JOIN slices s USING (slice_id)
            WHERE m.slice_id = %s
              AND m.measured_at >= now() - make_interval(hours => %s)
              AND m.latency_ms > s.sla_latency_ms
            ORDER BY m.measured_at DESC
            """,
            (slice_id, hours),
        )
    except psycopg.OperationalError:
        return {"status": "error", "message": "Baza nije dostupna. Je li pokrenut Docker kontejner?"}

    return {
        "status": "success",
        "slice_id": slice_id,
        "hours": hours,
        "total_measurements": total,
        "violations_count": len(rows),
        "violations": [
            {"measured_at": r["measured_at"].isoformat(), "latency_ms": float(r["latency_ms"])}
            for r in rows
        ],
    }


root_agent = Agent(
    model="gemini-3.8-flash",
    name="network_agent",
    description="Agent koji prati stanje 5G network slice-ova iz PostgreSQL baze.",
    instruction=(
        "Ti si agent za nadzor 5G mreže. Za trenutno stanje slice-a koristi get_slice_kpis, "
        "a za pitanja o kršenjima SLA-a kroz vrijeme koristi get_sla_violations (ako korisnik ne kaže period, uzmi 24 sata). "
        "Odgovaraj isključivo na temelju podataka iz alata, nikad ne izmišljaj brojke. "
        "Kad slice krši SLA, pozovi get_slice_topology, provjeri status i opterećenje gNodeB-ova koji ga poslužuju i navedi vjerojatan uzrok. "
        "Ako alat vrati grešku, objasni je korisniku. Odgovaraj kratko, na hrvatskom."
    ),
    tools=[get_slice_kpis, get_sla_violations, get_slice_topology],
)
