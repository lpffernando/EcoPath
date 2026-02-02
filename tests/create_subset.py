import rasterio
from rasterio.windows import Window
import os

def create_subset():
    raw_dir = "d:/MVP/EcoPath/data/raw"
    limit = 1000 # 1000x1000
    
    files = ["landuse.tif", "resistance.tif"]
    
    for f in files:
        path = os.path.join(raw_dir, f)
        if not os.path.exists(path):
            continue
            
        with rasterio.open(path) as src:
            #Read top-left corner
            data = src.read(1, window=Window(0, 0, limit, limit))
            transform = src.window_transform(Window(0, 0, limit, limit))
            profile = src.profile.copy()
            
            profile.update({
                "height": limit,
                "width": limit,
                "transform": transform
            })
            
            out_name = f.replace(".tif", "_small.tif")
            out_path = os.path.join(raw_dir, out_name)
            
            with rasterio.open(out_path, "w", **profile) as dst:
                dst.write(data, 1)
            print(f"Created {out_path}")

if __name__ == "__main__":
    create_subset()
