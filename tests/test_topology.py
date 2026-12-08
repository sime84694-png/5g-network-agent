"""Testovi alata za topologiju. Trebaju pokrenut Neo4j kontejner i učitan db/topology.cypher."""
from network_agent import topology as t


def test_urllc_posluzuje_degradirani_gnodeb():
    r = t.get_slice_topology("urllc")
    assert r["status"] == "success"
    assert r["degraded_gnodebs"] == ["gNB-ZG-02"]


def test_embb_posluzuju_tri_gnodeba():
    r = t.get_slice_topology("EMBB")
    assert sorted(g["gnodeb"] for g in r["gnodebs"]) == ["gNB-ST-01", "gNB-ZG-01", "gNB-ZG-02"]


def test_nepoznat_slice_vraca_gresku():
    assert t.get_slice_topology("6g")["status"] == "error"


def test_kad_neo4j_padne_alat_vraca_gresku(monkeypatch):
    monkeypatch.setattr(t, "NEO4J_URI", "bolt://localhost:1")
    r = t.get_slice_topology("urllc")
    assert r["status"] == "error"
    assert "Neo4j nije dostupan" in r["message"]
