CREATE TABLE slices (
  slice_id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  sla_latency_ms INTEGER NOT NULL
);

CREATE TABLE kpi_measurements (
  id SERIAL PRIMARY KEY,
  slice_id TEXT NOT NULL REFERENCES slices(slice_id),
  measured_at TIMESTAMPTZ NOT NULL,
  latency_ms NUMERIC NOT NULL,
  throughput_mbps NUMERIC NOT NULL,
  packet_loss_pct NUMERIC NOT NULL
);

INSERT INTO slices VALUES
  ('embb',  'eMBB (mobilni internet)',     30),
  ('urllc', 'URLLC (kritične aplikacije)', 5),
  ('mmtc',  'mMTC (IoT uređaji)',          100);

-- 24 mjerenja po slice-u, jedno svaki sat
INSERT INTO kpi_measurements (slice_id, measured_at, latency_ms, throughput_mbps, packet_loss_pct)
SELECT 'embb', now() - make_interval(hours => h),
       round((15 + random()*10)::numeric, 1), round((700 + random()*250)::numeric, 0), round((random()*0.4)::numeric, 2)
FROM generate_series(0, 23) AS h
UNION ALL
SELECT 'urllc', now() - make_interval(hours => h),
       round((3 + random()*5)::numeric, 1), round((30 + random()*20)::numeric, 0), round((random()*0.03)::numeric, 3)
FROM generate_series(0, 23) AS h
UNION ALL
SELECT 'mmtc', now() - make_interval(hours => h),
       round((80 + random()*30)::numeric, 1), round((1 + random()*2)::numeric, 1), round((0.5 + random()*1)::numeric, 2)
FROM generate_series(0, 23) AS h;
