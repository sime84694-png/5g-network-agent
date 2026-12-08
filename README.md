# 5G Network Monitoring Agent

An AI agent that monitors 5G network slices and explains SLA violations. Built with Google ADK (Python), PostgreSQL and Neo4j as a hands-on learning project.

> All network data is simulated: synthetic KPI measurements and a small sample topology.

## What it does

Ask a question in natural language, for example *"Why is URLLC violating its SLA?"*. The agent:

1. reads the latest KPIs for the slice from PostgreSQL (`get_slice_kpis`),
2. counts SLA violations over a time window (`get_sla_violations`),
3. looks up which gNodeBs serve the slice in a Neo4j graph and checks their status and load (`get_slice_topology`),
4. combines both sources into a likely root cause.

Example answer (original output was in Croatian):

> URLLC is violating its SLA: current latency is 7.6 ms against a 5 ms limit.
> Likely cause: gNB-ZG-02 (Zagreb) is in a degraded state and running at 94% load.

## Architecture

    User -> ADK agent (Gemini)
              |-- get_slice_kpis, get_sla_violations --> PostgreSQL  (KPI time series per slice)
              '-- get_slice_topology -------------------> Neo4j       (GNodeB -SERVES-> Slice,
                                                                       GNodeB -LOCATED_IN-> Region,
                                                                       GNodeB -CONNECTED_TO-> UPF)

## Stack

Python · Google ADK · Gemini · PostgreSQL 17 · Neo4j 5 (Cypher) · Docker Compose · psycopg · pytest

## Run locally

1. Copy the example env files and fill them in:

        cp .env.example .env
        cp network_agent/.env.example network_agent/.env

2. Start the databases:

        docker compose up -d

3. Load the network topology into Neo4j:

        docker exec -i ericsson-neo4j cypher-shell -u neo4j -p "$(grep NEO4J_PASSWORD .env | cut -d= -f2)" < db/topology.cypher

4. Install dependencies:

        python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt

5. Talk to the agent in the terminal (`adk run network_agent`) or in the browser (`adk web .`).

## Tests

    python -m pytest -v

14 tests cover the tool layer without calling the LLM: results checked against the database, unknown inputs, and behaviour when PostgreSQL or Neo4j is down.

## Design notes

- Tools are plain Python functions. Their docstrings and type hints are what the model sees when deciding which tool to call.
- Every tool returns a `status` field, so the model can tell success from failure and explain errors.
- SQL and Cypher queries are parameterised, never built by string concatenation.
- Calculations such as the SLA check happen in code, not in the model.
- Secrets live in git-ignored `.env` files.

## Next steps

- Automatic fallback to a second model on 503 errors
- A tool that calls an external REST API
- Container image for the agent and Kubernetes manifests
- Deployment to Google Cloud
