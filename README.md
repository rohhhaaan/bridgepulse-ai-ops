# BridgePulse AIOps — Single-Pane-of-Glass Infrastructure & Self-Healing Monitor

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688.svg)](https://fastapi.tiangolo.com/)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED.svg)](https://www.docker.com/)
[![SQLite](https://img.shields.io/badge/Database-SQLite3-003B57.svg)](https://www.sqlite.org/)

**BridgePulse AIOps** is a lightweight, containerized infrastructure observability and automated incident remediation engine inspired by enterprise AIOps platforms (such as **Kyndryl Bridge**). It continuously collects live cross-platform OS telemetry (Linux/Windows), detects threshold anomalies with alert-storm suppression, executes automated L1/L2 remediation runbooks, and logs Root Cause Analysis (RCA) and Mean Time to Resolve (MTTR) metrics in a relational database.

![BridgePulse AIOps Command Console](docs/dashboard.png)

---

## Key Capabilities

* **Single-Pane-of-Glass NOC/SRE Console:** Real-time dark-mode dashboard polling live host CPU, memory, disk volume utilization, network I/O, and system uptime every 3 seconds.
* **Automated Self-Healing Runbooks:**
  * `RB-101` (**Service Availability**): Detects unresponsive worker services (`P1 - CRITICAL`), triggers graceful restarts, flushes stale socket descriptors, and validates HTTP 200 health.
  * `RB-204` (**Storage & OS Health**): Detects disk pressure (`P2 - HIGH`), purges orphaned temporary dumps (`*.tmp`), and reclaims filesystem capacity.
  * `RB-309` (**Compute Performance**): Detects sustained CPU saturation (`P2 - HIGH`) and rebalances background worker priority.
* **Alert-Storm Suppression (Cooldown Engine):** Enforces a 60-second deduplication window per anomaly class to prevent repetitive alert flooding during sustained threshold breaches.
* **SQL Incident & SLA Audit Trail:** Persists incident IDs, timestamps, severity tiers, root-cause diagnostics, runbook actions, and exact **MTTR (Mean Time to Resolve)** in SQLite (`aiops_incidents.db`).
* **Chaos & Fault Injection API:** Built-in `/api/simulate` endpoint to test runbook execution and SLA tracking on demand.

---

## System Architecture

```text
+-------------------------------------------------------------------+
|               BridgePulse Single-Pane-of-Glass UI                 |
|         (Live Telemetry Cards, Chaos Controls, SLA Table)         |
+---------------------------------+---------------------------------+
                                  | REST / JSON (3s Poll & POST)
                                  v
+-------------------------------------------------------------------+
|                   FastAPI Telemetry & API Layer                   |
|        GET /api/telemetry       |       POST /api/simulate        |
+----------------+----------------------------------+---------------+
                 |                                  |
                 v                                  v
+---------------------------------+  +------------------------------+
|     OS Telemetry Collector      |  |  Self-Healing Runbook Engine |
|  (psutil: CPU, RAM, Disk, Net)  |  |  RB-101 | RB-204 | RB-309    |
|  + 60s Cooldown Deduplication   |  |  + Automated RCA Generator   |
+---------------------------------+  +--------------+---------------+
                                                    |
                                                    v
                                     +------------------------------+
                                     |   SQLite Incident & SLA DB   |
                                     |    (MTTR, RCA, Audit Logs)   |
                                     +------------------------------+