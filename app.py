import platform
import time
import psutil
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from database import init_db, get_recent_incidents, get_sla_metrics
from remediation import execute_runbook

app = FastAPI(title="BridgePulse AIOps Engine", version="1.0.0")
init_db()

BOOT_TIME = psutil.boot_time()
LAST_AUTO_TRIGGER = {"CPU_SPIKE": 0.0, "DISK_PRESSURE": 0.0}
COOLDOWN_SECONDS = 60.0

class ChaosRequest(BaseModel):
    incident_type: str  # SERVICE_DOWN, DISK_PRESSURE, CPU_SPIKE

@app.get("/")
def serve_dashboard():
    return FileResponse("static/index.html")

@app.get("/api/telemetry")
def get_live_telemetry():
    now = time.time()
    cpu_pct = psutil.cpu_percent(interval=0.2)
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage("/")
    net = psutil.net_io_counters()
    uptime_hours = round((now - BOOT_TIME) / 3600, 1)
    host_os = f"{platform.system()} {platform.release()}"

    # Proactive threshold check with 60s alert-storm cooldown
    auto_triggered = None
    if cpu_pct > 90.0 and (now - LAST_AUTO_TRIGGER["CPU_SPIKE"] > COOLDOWN_SECONDS):
        LAST_AUTO_TRIGGER["CPU_SPIKE"] = now
        auto_triggered = execute_runbook("CPU_SPIKE", host_os, f"{cpu_pct}% CPU")
    elif disk.percent > 99.0 and (now - LAST_AUTO_TRIGGER["DISK_PRESSURE"] > COOLDOWN_SECONDS):
        LAST_AUTO_TRIGGER["DISK_PRESSURE"] = now
        auto_triggered = execute_runbook("DISK_PRESSURE", host_os, f"{disk.percent}% Disk")

    # Proactive threshold check
    auto_triggered = None
    if cpu_pct > 90.0:
        auto_triggered = execute_runbook("CPU_SPIKE", host_os, f"{cpu_pct}% CPU")
    elif disk.percent > 92.0:
        auto_triggered = execute_runbook("DISK_PRESSURE", host_os, f"{disk.percent}% Disk")

    return {
        "host": {
            "hostname": platform.node(),
            "os": host_os,
            "architecture": platform.machine(),
            "uptime_hours": uptime_hours
        },
        "metrics": {
            "cpu_percent": cpu_pct,
            "memory_percent": mem.percent,
            "memory_used_gb": round(mem.used / (1024**3), 2),
            "memory_total_gb": round(mem.total / (1024**3), 2),
            "disk_percent": disk.percent,
            "disk_free_gb": round(disk.free / (1024**3), 2),
            "net_sent_mb": round(net.bytes_sent / (1024**2), 1),
            "net_recv_mb": round(net.bytes_recv / (1024**2), 1)
        },
        "sla": get_sla_metrics(),
        "incidents": get_recent_incidents(12),
        "auto_triggered": auto_triggered
    }

@app.post("/api/simulate")
def simulate_incident(req: ChaosRequest):
    host_os = f"{platform.system()} {platform.release()}"
    sample_values = {
        "SERVICE_DOWN": "HTTP 503 Timeout",
        "DISK_PRESSURE": "89.4% Volume Used",
        "CPU_SPIKE": "94.7% Core Saturation"
    }
    val = sample_values.get(req.incident_type, "Threshold Breach")
    result = execute_runbook(req.incident_type, host_os, val)
    return {"message": "Incident detected and remediated", "incident": result}