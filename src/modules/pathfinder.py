import numpy as np
import geopandas as gpd
from shapely.geometry import LineString, Polygon, shape
from skimage.graph import MCP_Geometric
from typing import List, Tuple
import rasterio.features
from utils.geo_io import coord_to_pixel

import concurrent.futures
import multiprocessing

def _solve_single_path_safe(cost, start, end, global_offset=(0,0)):
    """
    Run MCP on a (potentially cropped) cost array.
    start, end: (r, c) in local coordinates of 'cost'
    global_offset: (r_off, c_off) to add to result pixels
    """
    try:
        mcp = MCP_Geometric(cost, fully_connected=True)
        cumulative_costs, _ = mcp.find_costs(starts=[start], ends=[end])
        path_pixels = mcp.traceback(end)
        
        # Get total cost of this path
        # cumulative_costs is array of same shape as offset cost
        # The cost at 'end' pixel is the total cumulative cost
        # end is (r, c) local
        total_cost = cumulative_costs[end[0], end[1]]
        
        # Add offset back
        r_off, c_off = global_offset
        global_path = []
        for r, c in path_pixels:
            global_path.append((r + r_off, c + c_off))
            
        return global_path, total_cost
    except Exception as e:
        print(f"Error in path: {e}")
        return None, None

def calculate_path_lines(
    resistance_surface: np.ndarray,
    pairs: List[Tuple[int, int]],
    sources_centroids: List[Tuple[float, float]], 
    transform
) -> List[dict]:
    """
    Find Least Cost Paths (LineStrings) for all pairs using Multi-threading and Bounding Box Cropping.
    """
    # Prepare cost array
    # We keep the full cost array in memory (numpy view)
    # But threads will only touch slices.
    full_cost = resistance_surface.astype(float).copy()
    full_cost[full_cost < 0] = np.inf
    
    from utils.geo_io import coord_to_pixel, pixel_to_coord
    
    indices = []
    for x, y in sources_centroids:
        r, c = coord_to_pixel(transform, x, y)
        indices.append((r, c))
        
    # Prepare tasks with cropping
    tasks = []
    H, W = full_cost.shape
    BUFFER_RATIO = 0.5 # Add 50% buffer around the bounding box of the pair
    MIN_BUFFER = 100   # Minimum pixels padding
    
    for idx_a, idx_b in pairs:
        r1, c1 = indices[idx_a]
        r2, c2 = indices[idx_b]
        
        # Bounds check
        if not (0 <= r1 < H and 0 <= c1 < W): continue
        if not (0 <= r2 < H and 0 <= c2 < W): continue
        if not (0 <= r1 < H and 0 <= c2 < W): continue # Just safety
        
        # Determine Bounding Box
        min_r, max_r = min(r1, r2), max(r1, r2)
        min_c, max_c = min(c1, c2), max(c1, c2)
        
        dr = max_r - min_r
        dc = max_c - min_c
        
        # Add buffer
        pad_r = max(int(dr * BUFFER_RATIO), MIN_BUFFER)
        pad_c = max(int(dc * BUFFER_RATIO), MIN_BUFFER)
        
        crop_min_r = max(0, min_r - pad_r)
        crop_max_r = min(H, max_r + pad_r)
        crop_min_c = max(0, min_c - pad_c)
        crop_max_c = min(W, max_c + pad_c)
        
        # Slice cost (View)
        # Note: In ThreadPool, passing a view is fine.
        # But we need to be careful if we pass the *same* view? 
        # Actually passing tuple of indices is safer, let worker slice?
        # No, creating view here is fine.
        
        # Local Coordinates
        local_start = (r1 - crop_min_r, c1 - crop_min_c)
        local_end = (r2 - crop_min_r, c2 - crop_min_c)
        
        # Task args: (slice tuple, start, end)
        # We pass slice INDICES to avoid pickling issues if using ProcessPool.
        # For ThreadPool, views are fine.
        # Let's pass indices and slice inside to be clean.
        tasks.append({
            'slice': (crop_min_r, crop_max_r, crop_min_c, crop_max_c),
            'start': local_start,
            'end': local_end
        })

    lines = []
    
    print(f"Processing {len(tasks)} paths with {max(1, multiprocessing.cpu_count() - 1)} threads (Optimization: BBox Cropping)...")
    
    # Use ThreadPoolExecutor
    # If GIL is an issue, we might switch to ProcessPool, but passing full_cost is hard.
    # With Cropping, each task is much smaller, so GIL might be less blocking (MCP init overhead dominated by small allocation).
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, multiprocessing.cpu_count() - 1)) as executor:
        future_to_task = {}
        for t in tasks:
            # Create the slice VIEW here or inside? 
            # Passing array view to other thread is safe in Python threads.
            r0, r1, c0, c1 = t['slice']
            cost_view = full_cost[r0:r1, c0:c1]
            future = executor.submit(
                _solve_single_path_safe, 
                cost_view, 
                t['start'], 
                t['end'],
                (r0, c0) # global offset
            )
            future_to_task[future] = t
            
        for future in concurrent.futures.as_completed(future_to_task):
            path_pixels, path_cost = future.result()
            
            if path_pixels:
                path_coords = []
                for r, c in path_pixels:
                    x, y = pixel_to_coord(transform, r, c)
                    path_coords.append((x, y))
                if len(path_coords) > 1:
                    lines.append({
                        'geometry': LineString(path_coords),
                        'cost': float(path_cost)
                    })
                    
    return lines
