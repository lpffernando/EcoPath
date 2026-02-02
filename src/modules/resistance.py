import numpy as np

def calculate_resistance_surface(
    factor_layers: list[np.ndarray],
    weights: list[float]
) -> np.ndarray:
    """
    Weighted Sum of resistance factors.
    All layers must be normalized to same scale (e.g. 1-100) and same shape.
    """
    if not factor_layers:
        raise ValueError("No factor layers provided")
    
    if len(factor_layers) != len(weights):
        raise ValueError("Mismatch between layers and weights count")

    # Initialize with zeros
    total_resistance = np.zeros_like(factor_layers[0], dtype=float)
    
    for layer, weight in zip(factor_layers, weights):
        if layer.shape != total_resistance.shape:
            raise ValueError("Layer shapes do not match")
        
        # Add weighted layer
        # Ensure no nodata issues? 
        # Assuming Data Preprocessing handled Nodata -> np.nan or similar
        # Here we assume valid input arrays.
        total_resistance += layer * weight
        
    return total_resistance

def reclassify(array: np.ndarray, reclass_map: dict) -> np.ndarray:
    """
    Reclassify values based on range or value map.
    reclass_map: { (min, max): new_value, 'default': val }
    or encoding: { old_val: new_val }
    
    For MVP, supporting simple dict {value: new_value} for landuse codes.
    """
    # Create output array
    out = np.copy(array)
    
    # Fast vectorized replace for simple discrete mapping
    # Note: iterating is slow if map is huge, but for landuse (classification) it's fine
    for old_val, new_val in reclass_map.items():
        # Handle ranges if key is tuple?
        # For now, exact match
        out[array == old_val] = new_val
        
    return out
