import sys
import os
import json
import argparse
import numpy as np
import uuid
import shutil
import geopandas as gpd

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__)))

from utils import geo_io
from utils.geo_units import estimate_raster_pixel_area_m2
from modules import mspa_source
from modules import resistance
from modules import network
from modules import pathfinder

def run_ecopath_pipeline(config: dict):
    """
    Main pipeline execution based on config dict.
    """
    print("Starting EcoPath Pipeline...")
    project_id = config.get('project_id', str(uuid.uuid4()))
    output_dir = config.get('output_dir', 'output')
    os.makedirs(output_dir, exist_ok=True)

    # 1. Load Data
    # Assuming 'resistance_factors' provided. For MVP, we need a base raster.
    # If using standalone dev data:
    landuse_path = config.get('landuse_path', "data/raw/landuse.tif")
    resistance_path = config.get('resistance_path', "data/raw/resistance.tif")
    
    # In a real scenario, we might calculate resistance from factors.
    # For this MVP, if 'resistance.tif' exists, we use it directly as base, 
    # OR we use landuse and reclass it.
    
    print(f"Loading Raster Data from {landuse_path}...")
    landuse_arr, transform, crs, nodata = geo_io.load_raster(landuse_path)
    pixel_area_m2 = estimate_raster_pixel_area_m2(transform, crs, landuse_arr.shape[0])
    
    # 2. MSPA / Core Area Extraction
    print("Extracting Core Areas...")
    params = config.get('mspa_params', {})
    min_area = float(config.get('min_area', 50000))
    # Default foreground: assuming standard classification codes
    # 10=Cultivated, 20=Forest, 30=Grass, 40=Shrub, 80=OtherGreen?
    # 50=Water, 60=Built, 90=Ice?
    # We select 20, 30, 40, 80 as Sources (Green Space)
    foreground = params.get('foreground_values', [20, 30, 40, 80, 10]) 
    edge_width = float(config.get('mspa_edge_width', 30))
    
    core_arr, sources_gdf = mspa_source.extract_core_areas(
        landuse_arr, transform, 
        resolution=30.0, # Should read from transform
        foreground_codes=foreground,
        edge_width_meters=edge_width,
        min_area_m2=min_area,
        pixel_area_m2=pixel_area_m2,
    )
    
    # Add 'selected' column (all extracted are selected by definition of min_area, 
    # but we can mark them 't')
    sources_gdf['selected'] = 't'
    sources_gdf['id'] = range(len(sources_gdf))
    
    # Save Sources
    sources_out = os.path.join(output_dir, "green_sources_pts_select.geojson")
    
    # Create centroid points for output as per requirement
    # "green_sources_pts_select"
    # The requirement says "selected column... deep/light green"
    # We output points
    sources_pts = sources_gdf.copy()
    sources_pts['geometry'] = sources_pts.geometry.centroid
    
    print(f"Saving {len(sources_pts)} sources to {sources_out}")
    geo_io.save_vector(sources_pts.geometry.tolist(), sources_out, crs, 
                       attributes=sources_pts.drop(columns='geometry').to_dict('list'))

    if len(sources_gdf) < 2:
        print("Not enough sources for connectivity analysis.")
        return

    # 3. Resistance Surface
    # For MVP, reuse existing resistance.tif if available, else calc simple
    if os.path.exists(resistance_path):
        print(f"Loading Resistance Data from {resistance_path}...")
        res_arr, _, _, _ = geo_io.load_raster(resistance_path)
    else:
        # Simple reclass of landuse
        print("Calculating Resistance from Landuse...")
        # Low Res: Forest(20), Grass(30), Shrub(40), Other(80) -> 1
        # Med Res: Cultivated(10) -> 10
        # High Res: Built(60) -> 100
        # Barrier: Water(50)? Maybe 500?
        print("Using logic: 20/30/40/80=1, 10=10, 60=100, Others=50")
        
        res_arr = np.full_like(landuse_arr, 200, dtype=float) # Default High
        
        # Vectorized assignment
        res_arr[np.isin(landuse_arr, [20, 30, 40, 80])] = 1
        res_arr[np.isin(landuse_arr, [10])] = 10
        res_arr[np.isin(landuse_arr, [50])] = 50 # Water as corridor? or barrier?
        res_arr[np.isin(landuse_arr, [60])] = 100

    # 4. Network Building (Pairing)
    print("Building Connectivity Graph (K-NN)...")
    k = int(config.get('connect_neighbors', 5))
    pairs_only = config.get('pairs_only', True)
    
    # Needs centroids
    pairs = network.build_network(sources_gdf, k_neighbors=k, pairs_only=pairs_only)
    print(f"Generated {len(pairs)} pairs.")

    # Optional: Limit pairs for quick demo
    limit_pairs = config.get('limit_pairs', 0)
    if limit_pairs > 0 and len(pairs) > limit_pairs:
        print(f"Limiting to first {limit_pairs} pairs for demo...")
        # Maybe picking random or first? 
        # First pairs are from first sources (based on ID), might use 'shuffle' if needed.
        # For now just slice.
        pairs = pairs[:int(limit_pairs)]

    # 5. Circuit / Pathfinding (LCP Lines)
    print("Calculating Paths (Vectors)...")
    # Get centroids list
    centroids = [(p.x, p.y) for p in sources_gdf.geometry.centroid]
    
    # Calculate LineStrings directly
    # Calculate LineStrings directly (returns list of dicts with 'geometry' and 'cost')
    path_results = pathfinder.calculate_path_lines(
        res_arr, pairs, centroids, transform
    )
    
    print("Saving Paths...")
    paths_out = os.path.join(output_dir, "paths_all.geojson")
    
    # Create GeoDataFrame
    if path_results:
        paths_gdf = gpd.GeoDataFrame(path_results, crs=crs)
        
        # Calculate Weight for Visual Thickness
        # Logic: Low Cost = High Weight (Thick Line) = Better Corridor
        # Weight ~ 1 / Cost
        # Handle zeros? Cost usually > 0
        min_cost = paths_gdf['cost'].min()
        max_cost = paths_gdf['cost'].max()
        
        if max_cost > min_cost:
            # Normalize Cost to 0-1 (Low cost -> 1, High cost -> 0)
            # Normalized = (Max - Cost) / (Max - Min)
            paths_gdf['norm_weight'] = (max_cost - paths_gdf['cost']) / (max_cost - min_cost)
            
            # Map to Thickness Range (e.g., 1px to 5px)
            paths_gdf['val'] = 1 + paths_gdf['norm_weight'] * 4
        else:
            paths_gdf['val'] = 3.0 # Default if all same
            
    else:
        paths_gdf = gpd.GeoDataFrame(columns=['geometry', 'val', 'cost'], crs=crs)
    
    print(f"Saving {len(paths_gdf)} paths to {paths_out}")
    geo_io.save_vector(paths_gdf.geometry.tolist(), paths_out, crs, 
                       attributes=paths_gdf.drop(columns='geometry').to_dict('list'))

    print("Pipeline Completed Successfully.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', help='Path to config json')
    args = parser.parse_args()
    
    if args.config:
        with open(args.config, 'r') as f:
            cfg = json.load(f)
    else:
        # Default Test Config
        cfg = {
            "min_area": 1000, # Small for test
            "connect_neighbors": 3,
            "max_cost": 10000
        }
    
    run_ecopath_pipeline(cfg)
