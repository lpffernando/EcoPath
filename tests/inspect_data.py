import sys
import os
import numpy as np
sys.path.append(os.path.join(os.path.dirname(__file__), '../src'))
from utils import geo_io

def inspect():
    path = "d:/MVP/EcoPath/data/raw/landuse.tif"
    arr, transform, crs, nodata = geo_io.load_raster(path)
    print(f"Shape: {arr.shape}")
    print(f"Unique values: {np.unique(arr)}")
    print(f"Resolution: {transform[0]}")

if __name__ == "__main__":
    inspect()
