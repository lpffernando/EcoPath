import numpy as np
from scipy import ndimage
from rasterio.features import shapes
from shapely.geometry import shape
import geopandas as gpd
from typing import List, Tuple

def extract_core_areas(
    landuse_arr: np.ndarray, 
    transform,
    resolution: float,
    foreground_codes: List[int],
    edge_width_meters: float,
    min_area_m2: float = 0.0,
    pixel_area_m2: float = None,
) -> Tuple[np.ndarray, gpd.GeoDataFrame]:
    """
    Extract Core Areas using Morphological Erosion (MSPA logic simplification).
    
    1. Binarize Landuse (Foreground=1)
    2. Erode by edge_width
    3. Filter patches by min_area
    """
    # 1. Binarize
    binary = np.isin(landuse_arr, foreground_codes).astype(int)
    
    # 2. Erode (if edge_width > 0)
    if edge_width_meters > 0:
        # Calculate kernel size (radius in pixels)
        # Using a Euclidean distance transform logic or simple structure element
        # For simplicity, using binary_erosion with a square or disk structure
        # pixel_radius = edge_width / resolution
        # To be more precise, we can use distance_transform_edt
        
        pixel_width = edge_width_meters / resolution
        iterations = int(round(pixel_width))
        
        if iterations > 0:
            # Struct: 4-connectivity or 8?
            # MSPA Guidelines usually imply 8-neighbor for structural connectivity
            structure = ndimage.generate_binary_structure(2, 2) # 8-connected
            core_arr = ndimage.binary_erosion(binary, structure=structure, iterations=iterations).astype(int)
        else:
            core_arr = binary
    else:
        core_arr = binary

    # 3. Label connected components to filter by area
    # Note: erosion might split patches
    labeled_array, num_features = ndimage.label(core_arr, structure=ndimage.generate_binary_structure(2, 2))
    
    # Calculate areas
    # np.bincount gives pixel count per label
    if num_features > 0:
        sizes = np.bincount(labeled_array.ravel())
        pixel_area = pixel_area_m2 if pixel_area_m2 is not None else resolution * resolution
        
        # Mask labels smaller than min_area
        # sizes[0] is background (label 0), ignore
        mask_sizes = (sizes * pixel_area) >= min_area_m2
        mask_sizes[0] = 0 # Ensure background is 0
        
        # Apply mask
        clean_core = mask_sizes[labeled_array].astype(int)
    else:
        clean_core = np.zeros_like(core_arr)

    # 4. Vectorize for output
    # rasterio.features.shapes returns a generator of (geojson_geometry, value)
    # Vectorize the original 8-connected labels so output sources match the
    # same connectivity and area units used by the min_area filter.
    mask = clean_core == 1
    if not np.any(mask):
        return clean_core, gpd.GeoDataFrame(columns=['geometry', 'area'], crs=None)

    shapes_gen = shapes(
        labeled_array.astype(np.int32),
        mask=mask,
        transform=transform,
        connectivity=8
    )
    
    geoms = []
    areas = []
    for geom_dict, val in shapes_gen:
        label_id = int(val)
        if label_id > 0 and mask_sizes[label_id]:
            geom = shape(geom_dict)
            geoms.append(geom)
            areas.append(float(sizes[label_id] * pixel_area))
            
    gdf = gpd.GeoDataFrame({'geometry': geoms, 'area': areas}, crs=None) 
    # CRS should be assigned by caller using the raster's CRS
    
    return clean_core, gdf
