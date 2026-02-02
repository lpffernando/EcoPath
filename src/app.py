from fastapi import FastAPI, BackgroundTasks, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Dict
import uuid
import os
import sys
import json

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__)))

from main import run_ecopath_pipeline

app = FastAPI(title="EcoPath API", description="Ecological Corridor Construction Service")

class JobConfig(BaseModel):
    project_id: str
    min_area: float = 50000
    connect_neighbors: int = 5
    pairs_only: bool = True
    max_cost: float = 50000
    mspa_edge_width: float = 30
    resistance_factors: Optional[List[Dict]] = None
    # For MVP, file paths are assumed relative to data/ or absolute
    # In prod, we'd handle file uploads

jobs = {}

def run_job(job_id: str, config: dict):
    try:
        jobs[job_id]['status'] = 'running'
        run_ecopath_pipeline(config)
        jobs[job_id]['status'] = 'completed'
        jobs[job_id]['result'] = {
            "paths": f"output/paths_all.geojson",
            "sources": f"output/green_sources_pts_select.geojson"
        }
    except Exception as e:
        jobs[job_id]['status'] = 'failed'
        jobs[job_id]['error'] = str(e)
        print(f"Job {job_id} failed: {e}")

@app.post("/calculate")
async def create_job(config: JobConfig, background_tasks: BackgroundTasks):
    job_id = str(uuid.uuid4())
    config_dict = config.dict()
    config_dict['output_dir'] = 'output' 
    
    jobs[job_id] = {
        "id": job_id,
        "status": "pending",
        "config": config_dict
    }
    
    background_tasks.add_task(run_job, job_id, config_dict)
    
    return {"job_id": job_id, "status": "pending"}

@app.get("/jobs/{job_id}")
async def get_job_status(job_id: str):
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")
    return jobs[job_id]

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
