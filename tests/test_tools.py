"""Testovi alata network agenta. Trebaju pokrenut Postgres kontejner (docker compose up -d)."""
import pytest

from network_agent import agent as a


@pytest.mark.parametrize("slice_id", ["embb", "urllc", "mmtc", "URLLC"])
def test_kpis_vraca_success_za_postojece_sliceove(slice_id):
    r = a.get_slice_kpis(slice_id)
    assert r["status"] == "success"
    assert r["slice_id"] == slice_id.lower()
    assert isinstance(r["latency_ms"], float)
    assert isinstance(r["sla_ok"], bool)


def test_sla_ok_je_tocno_izracunat():
    r = a.get_slice_kpis("embb")
    assert r["sla_ok"] == (r["latency_ms"] <= r["sla_latency_ms"])


@pytest.mark.parametrize("alat", [a.get_slice_kpis, lambda s: a.get_sla_violations(s, 24)])
def test_nepoznat_slice_vraca_gresku(alat):
    r = alat("6g")
    assert r["status"] == "error"
    assert "Nepoznat slice" in r["message"]


def test_broj_krsenja_odgovara_bazi():
    r = a.get_sla_violations("urllc", 24)
    ocekivano = a._query(
        """
        SELECT count(*) AS n FROM kpi_measurements m JOIN slices s USING (slice_id)
        WHERE m.slice_id = 'urllc'
          AND m.measured_at >= now() - make_interval(hours => 24)
          AND m.latency_ms > s.sla_latency_ms
        """,
        (),
    )[0]["n"]
    assert r["violations_count"] == ocekivano
    assert r["violations_count"] <= r["total_measurements"]


def test_svako_krsenje_stvarno_krsi_sla():
    r = a.get_sla_violations("urllc", 24)
    assert all(v["latency_ms"] > 5 for v in r["violations"])


def test_kad_baza_padne_alat_vraca_gresku(monkeypatch):
    # Namjerno kriva adresa baze, simuliramo pad
    monkeypatch.setattr(a, "DB_CONN", "host=localhost port=1 dbname=x user=x password=x connect_timeout=2")
    r = a.get_slice_kpis("embb")
    assert r["status"] == "error"
    assert "Baza nije dostupna" in r["message"]
