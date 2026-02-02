import rasterio
from rasterio.transform import Affine
import geopandas as gpd
from shapely.geometry import LineString, Point, Polygon
import numpy as np
import os
from typing import Tuple, List, Union, Dict

def load_raster(path: str):
    """Load raster data, transform, crs and nodata value."""
    if not os.path.exists(path):
        raise FileNotFoundError(f"Raster file not found: {path}")
        
    with rasterio.open(path) as src:
        arr = src.read(1)
        transform = src.transform
        crs = src.crs
        nodata = src.nodata
    return arr, transform, crs, nodata

def save_raster(data: np.ndarray, out_path: str, transform: Affine, crs, nodata=None):
    """Save array as GeoTIFF."""
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    height, width = data.shape
    
    # Auto-detect best dtype if not specified (though usually input data controls it)
    # Here we trust input data.dtype
    
    with rasterio.open(
        out_path, 'w',
        driver='GTiff',
        height=height,
        width=width,
        count=1,
        dtype=data.dtype,
        crs=crs,
        transform=transform,
        nodata=nodata
    ) as dst:
        dst.write(data, 1)

def coord_to_pixel(transform: Affine, x: float, y: float) -> Tuple[int, int]:
    """
    Convert coordinate (x, y) to pixel indices (row, col).
    Note: rasterio affine multiplication ~transform * (x, y) returns (col, row).
    We return (row, col) to match numpy indexing.
    """
    col, row = ~transform * (x, y)
    return int(row), int(col)

def pixel_to_coord(transform: Affine, row: int, col: int) -> Tuple[float, float]:
    """Return pixel center coordinate."""
    return rasterio.transform.xy(transform, row, col, offset='center')

def save_vector(geometries: List[Union[LineString, Point, Polygon]], out_path: str, crs, attributes: List[Dict] = None):
    """Save geometries to GeoJSON/SHP."""
    if not geometries:
        print(f"Warning: No geometries to save to {out_path}")
        return

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    
    data = {'geometry': geometries}
    if attributes:
        import pandas as pd
        df_attrs = pd.DataFrame(attributes)
        # Combine
        for col in df_attrs.columns:
            data[col] = df_attrs[col].values
            
    gdf = gpd.GeoDataFrame(data, crs=crs)
    
    driver = 'GeoJSON'
    if out_path.lower().endswith('.shp'):
        driver = 'ESRI Shapefile'
        
    gdf.to_file(out_path, driver=driver)
