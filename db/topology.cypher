CREATE CONSTRAINT gnb_id IF NOT EXISTS FOR (g:GNodeB) REQUIRE g.id IS UNIQUE;
CREATE CONSTRAINT slice_id IF NOT EXISTS FOR (s:Slice) REQUIRE s.id IS UNIQUE;

MERGE (zg:Region {name: 'Zagreb'})
MERGE (st:Region {name: 'Split'})
MERGE (upf:UPF {id: 'UPF-ZG'})
MERGE (embb:Slice {id: 'embb'})
MERGE (urllc:Slice {id: 'urllc'})
MERGE (mmtc:Slice {id: 'mmtc'})
MERGE (g1:GNodeB {id: 'gNB-ZG-01'}) SET g1.status = 'ok', g1.load_pct = 62
MERGE (g2:GNodeB {id: 'gNB-ZG-02'}) SET g2.status = 'degraded', g2.load_pct = 94
MERGE (g3:GNodeB {id: 'gNB-ST-01'}) SET g3.status = 'ok', g3.load_pct = 48
MERGE (g1)-[:LOCATED_IN]->(zg)
MERGE (g2)-[:LOCATED_IN]->(zg)
MERGE (g3)-[:LOCATED_IN]->(st)
MERGE (g1)-[:CONNECTED_TO]->(upf)
MERGE (g2)-[:CONNECTED_TO]->(upf)
MERGE (g3)-[:CONNECTED_TO]->(upf)
MERGE (g1)-[:SERVES]->(embb)
MERGE (g1)-[:SERVES]->(mmtc)
MERGE (g2)-[:SERVES]->(urllc)
MERGE (g2)-[:SERVES]->(embb)
MERGE (g3)-[:SERVES]->(embb)
MERGE (g3)-[:SERVES]->(mmtc);
