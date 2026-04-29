import math


def estimate_lonlat_pixel_area_m2(
    pixel_width_degrees: float,
    pixel_height_degrees: float,
    latitude_degrees: float,
) -> float:
    """Estimate WGS84 lon/lat pixel area in square meters at a latitude."""
    phi = math.radians(latitude_degrees)
    meters_per_degree_lat = (
        111132.92
        - 559.82 * math.cos(2 * phi)
        + 1.175 * math.cos(4 * phi)
        - 0.0023 * math.cos(6 * phi)
    )
    meters_per_degree_lon = (
        111412.84 * math.cos(phi)
        - 93.5 * math.cos(3 * phi)
        + 0.118 * math.cos(5 * phi)
    )

    return (
        abs(pixel_width_degrees)
        * meters_per_degree_lon
        * abs(pixel_height_degrees)
        * meters_per_degree_lat
    )


def estimate_raster_pixel_area_m2(transform, crs, raster_height: int) -> float:
    """Estimate a raster pixel area in square meters from its transform and CRS."""
    pixel_width = float(transform.a)
    pixel_height = float(transform.e)

    epsg = crs.to_epsg() if crs is not None and hasattr(crs, "to_epsg") else None
    if epsg == 4326:
        center_row = raster_height / 2.0
        center_latitude = float(transform.f) + pixel_height * center_row
        return estimate_lonlat_pixel_area_m2(pixel_width, pixel_height, center_latitude)

    return abs(pixel_width * pixel_height)
