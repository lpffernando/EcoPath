import geopandas as gpd
import matplotlib.pyplot as plt
import os

def plot_results():
    output_dir = "d:/MVP/EcoPath/output"
    sources_path = os.path.join(output_dir, "green_sources_pts_select.geojson")
    paths_path = os.path.join(output_dir, "paths_all.geojson")
    
    if not os.path.exists(sources_path) or not os.path.exists(paths_path):
        print("Output files not found.")
        return

    # Load data
    sources = gpd.read_file(sources_path)
    paths = gpd.read_file(paths_path)
    
    print(f"Sources count: {len(sources)}")
    print(f"Paths count: {len(paths)}")
    
    fig, ax = plt.subplots(figsize=(10, 10))
    
    # Plot Paths
    if not paths.empty:
        # Use variable linewidth mapped from 'val' (which is normalized cost)
        # alpha=0.3 allows stacking to show density
        # linewidths can be passed as a column or array
        lw = paths['val'] if 'val' in paths.columns else 2
        paths.plot(ax=ax, color='orange', linewidth=lw, alpha=0.3, label='Corridors')
        
    # Plot Sources
    if not sources.empty:
        sources.plot(ax=ax, color='green', markersize=50, alpha=0.9, label='Sources')
        
    ax.set_title("EcoPath Results Preview")
    ax.legend()
    ax.axis('off')
    
    out_img = os.path.join(output_dir, "result_preview.png")
    plt.savefig(out_img, dpi=150, bbox_inches='tight')
    print(f"Saved preview to {out_img}")

if __name__ == "__main__":
    plot_results()
