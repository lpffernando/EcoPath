import os
import sys
import unittest

sys.path.append(os.path.join(os.path.dirname(__file__), "../src"))

from utils.geo_units import estimate_lonlat_pixel_area_m2


class GeoUnitsTests(unittest.TestCase):
    def test_estimates_hangzhou_lonlat_pixel_area(self):
        area = estimate_lonlat_pixel_area_m2(
            pixel_width_degrees=8.333333336016152e-05,
            pixel_height_degrees=8.333333333333334e-05,
            latitude_degrees=30.2741,
        )

        self.assertAlmostEqual(area, 74.07, places=2)


if __name__ == "__main__":
    unittest.main()
