import os
from pathlib import Path

from dotenv import load_dotenv
from neo4j import GraphDatabase
from neo4j.exceptions import AuthError, ServiceUnavailable

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

NEO4J_URI = "bolt://localhost:7687"
NEO4J_AUTH = ("neo4j", os.environ["NEO4J_PASSWORD"])


def get_slice_topology(slice_id: str) -> dict:
    """Vraća gNodeB bazne stanice koje poslužuju zadani 5G slice, s njihovim statusom, opterećenjem, regijom i UPF-om.
    Koristi se za traženje uzroka kad slice krši SLA.

    Args:
        slice_id: ID slice-a: "embb", "urllc" ili "mmtc".

    Returns:
        dict s popisom gNodeB-ova i popisom onih koji nisu u statusu "ok".
    """
    slice_id = slice_id.lower()
    query = """
    MATCH (g:GNodeB)-[:SERVES]->(:Slice {id: $slice_id})
    OPTIONAL MATCH (g)-[:LOCATED_IN]->(r:Region)
    OPTIONAL MATCH (g)-[:CONNECTED_TO]->(u:UPF)
    RETURN g.id AS gnodeb, g.status AS gnodeb_status, g.load_pct AS load_pct, r.name AS region, u.id AS upf
    ORDER BY gnodeb
    """
    try:
        with GraphDatabase.driver(
            NEO4J_URI, auth=NEO4J_AUTH, connection_timeout=3, max_transaction_retry_time=2
        ) as driver:
            records, _, _ = driver.execute_query(query, slice_id=slice_id)
    except (ServiceUnavailable, AuthError):
        return {"status": "error", "message": "Neo4j nije dostupan. Je li pokrenut Docker kontejner?"}

    if not records:
        return {"status": "error", "message": f"Nema topologije za slice '{slice_id}'. Dostupni: embb, urllc, mmtc"}

    gnodebs = [r.data() for r in records]
    return {
        "status": "success",
        "slice_id": slice_id,
        "gnodebs": gnodebs,
        "degraded_gnodebs": [g["gnodeb"] for g in gnodebs if g["gnodeb_status"] != "ok"],
    }
