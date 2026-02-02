import os
import sys
# Add src to pythonpath
sys.path.append(os.path.join(os.path.dirname(__file__), '../src'))

from utils import geo_io

def test_read_raster():
    path = "d:/MVP/EcoPath/data/raw/landuse.tif"
    print(f"Testing read from {path}")
    arr, transform, crs, nodata = geo_io.load_raster(path)
    print(f"Read success. Shape: {arr.shape}, CRS: {crs}")
    return arr, transform, crs

if __name__ == "__main__":
    try:
        test_read_raster()
        print("Test Passed!")
    except Exception as e:
        print(f"Test Failed: {e}")
        import traceback
        traceback.print_exc()
