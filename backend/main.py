from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import json
import os

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/frontend", StaticFiles(directory=os.path.join(os.path.dirname(__file__), "..", "frontend")), name="frontend")
templates = Jinja2Templates(directory=os.path.join(os.path.dirname(__file__), "..", "frontend"))

# ── Data helpers ───────────────────────────────────────────────────────────

ALERTS_FILE = os.path.join(os.path.dirname(__file__), "data", "alerts.json")
NODES_FILE  = os.path.join(os.path.dirname(__file__), "data", "nodes.json")

def read_json(path):
    if os.path.exists(path):
        with open(path, "r") as f:
            return json.load(f)
    return []

def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f, indent=2)

# ── Models ─────────────────────────────────────────────────────────────────

class Node(BaseModel):
    name: str
    lat: float
    lng: float
    status: str
    icon: Optional[str] = "📍"
    model_config = {"extra": "ignore"}  # silently drop unknown fields like 'danger'

# ── HTML routes ────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/maps", response_class=HTMLResponse)
async def maps(request: Request):
    return templates.TemplateResponse("maps.html", {"request": request})

@app.get("/sensors", response_class=HTMLResponse)
async def sensors(request: Request):
    return templates.TemplateResponse("sensors.html", {"request": request})

@app.get("/alerts", response_class=HTMLResponse)
async def alerts(request: Request):
    return templates.TemplateResponse("alerts.html", {"request": request})

@app.get("/reports", response_class=HTMLResponse)
async def reports(request: Request):
    return templates.TemplateResponse("reports.html", {"request": request})

@app.get("/admin", response_class=HTMLResponse)
async def admin(request: Request):
    return templates.TemplateResponse("admin.html", {"request": request})

@app.get("/settings", response_class=HTMLResponse)
async def settings(request: Request):
    return templates.TemplateResponse("settings.html", {"request": request})

@app.get("/ai", response_class=HTMLResponse)
async def ai(request: Request):
    return templates.TemplateResponse("ai.html", {"request": request})

@app.get("/logout", response_class=HTMLResponse)
async def logout(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/dashboard/{station_id}", response_class=HTMLResponse)
async def station_dashboard(request: Request, station_id: int):
    nodes = read_json(NODES_FILE)
    node  = next((n for n in nodes if n.get("id") == station_id), None)
    if not node:
        raise HTTPException(status_code=404, detail="Station not found")
    return templates.TemplateResponse("station.html", {"request": request, "station": node})

# ── API: user & stats ──────────────────────────────────────────────────────

@app.get("/api/user")
def get_user():
    return {
        "name": "Admin",
        "last_alert": "12 mins ago",
        "avatar": "https://via.placeholder.com/32"
    }

@app.get("/api/stats")
def get_stats():
    return [
        {"title": "Alerts",         "value": 120, "change": "+15%", "color": "red"},
        {"title": "Incidents",      "value": 45,  "change": "-8%",  "color": "orange"},
        {"title": "Warnings",       "value": 60,  "change": "+5%",  "color": "yellow"},
        {"title": "Active Sensors", "value": 200, "change": "+20%", "color": "blue"},
        {"title": "Maps",           "value": 15,  "change": "-3%",  "color": "green"},
    ]

# ── API: alerts ────────────────────────────────────────────────────────────

@app.get("/api/alerts")
def get_alerts():
    return read_json(ALERTS_FILE)

@app.delete("/api/alerts/{alert_id}")
def delete_alert(alert_id: int):
    alerts = read_json(ALERTS_FILE)
    alerts = [a for a in alerts if a["id"] != alert_id]
    write_json(ALERTS_FILE, alerts)
    return {"status": "deleted"}

# ── API: nodes ─────────────────────────────────────────────────────────────

@app.get("/api/nodes")
def get_nodes():
    return read_json(NODES_FILE)

@app.post("/api/nodes", status_code=201)
def create_node(node: Node):
    nodes  = read_json(NODES_FILE)
    new_id = max((n.get("id", 0) for n in nodes), default=0) + 1
    new_node = {"id": new_id, **node.model_dump()}
    nodes.append(new_node)
    write_json(NODES_FILE, nodes)
    return new_node

@app.delete("/api/nodes/{node_id}")
def delete_node(node_id: int):
    nodes = read_json(NODES_FILE)
    nodes = [n for n in nodes if n.get("id") != node_id]
    write_json(NODES_FILE, nodes)
    return {"status": "deleted"}