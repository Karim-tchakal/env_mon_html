from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Any
import json
import os
from collections import Counter
from datetime import datetime, timedelta

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Path Configuration ─────────────────────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# Data files located in the /data directory
SENSORS_FILE = os.path.join(BASE_DIR, "data", "sensors.json")
NODES_FILE   = os.path.join(BASE_DIR, "data", "nodes.json")
ALERT_FILE = os.path.join(BASE_DIR, "data", "alerts.json")
# Static and Template mounting
app.mount("/frontend", StaticFiles(directory=os.path.join(BASE_DIR, "..", "frontend")), name="frontend")
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "..", "frontend"))

# ── Data Helpers ───────────────────────────────────────────────────────────

def read_json(path):
    if os.path.exists(path):
        with open(path, "r") as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                return []
    return []

def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f, indent=2)

# ── Pydantic Models ────────────────────────────────────────────────────────

class Node(BaseModel):
    name: str
    lat: float
    lng: float
    status: str
    icon: Optional[str] = "📍"
    model_config = {"extra": "ignore"}

# ── HTML Routes ────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def dashboard(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/maps", response_class=HTMLResponse)
async def maps(request: Request):
    return templates.TemplateResponse("maps.html", {"request": request})

@app.get("/sensors", response_class=HTMLResponse)
async def sensors_page(request: Request):
    return templates.TemplateResponse("sensors.html", {"request": request})

@app.get("/alerts", response_class=HTMLResponse)
async def alerts_page(request: Request):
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

@app.get("/sense_dashboard", response_class=HTMLResponse)
async def sense(request: Request):
    return templates.TemplateResponse("sense_dashboard.html", {"request": request})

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

# ── API Endpoints ─────────────────────────────────────────────────────────

@app.get("/api/user")
def get_user():
    return {
        "name": "Admin",
        "last_alert": "Active Now",
        "avatar": "https://i.pravatar.cc/32"
    }

@app.get("/api/stats")
def get_stats():
    data = read_json(SENSORS_FILE)
    nodes = read_json(NODES_FILE)
    
    today_str = datetime.now().strftime('%Y-%m-%d')
    yesterday_str = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')
    
    t_counts = Counter()
    y_counts = Counter()
    total_counts = Counter()

    for item in data:
        raw_ts = item.get('timestamp')
        stat = item.get('status')
        if not raw_ts or not stat: continue
        day = raw_ts.split('T')[0]
        total_counts[stat] += 1
        if day == today_str: t_counts[stat] += 1
        elif day == yesterday_str: y_counts[stat] += 1

    def get_change(s):
        today_val = t_counts[s]
        yesterday_val = y_counts[s]
        if today_val == 0 and yesterday_val == 0: return "0.0%"
        if yesterday_val == 0: return "100.0%"
        res = (today_val / yesterday_val) * 100
        return f"{round(res, 1)}%"

    return [
        {"title": "Alerts",    "value": total_counts['alert'],    "change": get_change('alert'),    "color": "red"},
        {"title": "Incidents", "value": total_counts['incident'], "change": get_change('incident'), "color": "orange"},
        {"title": "Warnings",  "value": total_counts['warning'],  "change": get_change('warning'),  "color": "yellow"},
        {"title": "Active Sensors", "value": len([i for i in data if "readings" in i]), "change": "", "color": "blue"},
        {"title": "Maps", "value": len(nodes), "change": "", "color": "green"},
    ]

@app.get("/api/sensors")
def get_sensors():
    return read_json(SENSORS_FILE)

@app.get("/api/alerts")
def get_alerts():
    return read_json(ALERT_FILE)

@app.delete("/api/alerts/{item_id}")
@app.delete("/api/sensors/{item_id}")
def delete_item(item_id: str):
    data = read_json(SENSORS_FILE)
    new_data = [i for i in data if str(i.get("id")) != item_id]
    write_json(SENSORS_FILE, new_data)
    return {"status": "deleted"}

@app.get("/api/nodes")
def get_nodes():
    return read_json(NODES_FILE)

@app.get("/api/station/{station_id}")
def get_station_data(station_id: int):
    """Fetches real data specific to a single station/node"""
    nodes = read_json(NODES_FILE)
    node = next((n for n in nodes if n.get("id") == station_id), None)
    if not node:
        raise HTTPException(status_code=404, detail="Station not found")
    
    sensors = read_json(SENSORS_FILE)
    node_name = node.get("name", "").lower()
    
    node_sensors = [
        s for s in sensors 
        if str(s.get("node", "")).lower() == node_name or s.get("node_id") == station_id
    ]
            
    return {
        "info": node,
        "sensors": node_sensors
    }