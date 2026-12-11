import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import unittest
import numpy as np
from prepare_terrain import terrain_metrics

class TerrainTests(unittest.TestCase):
    def test_known_plane_slope_and_direction(self):
        y,x=np.mgrid[:15,:15]
        z=100+2*x*30+3*(-y*30)
        result=terrain_metrics(z.astype(float),30)
        np.testing.assert_allclose(result[1,2:-2,2:-2],np.degrees(np.arctan(np.sqrt(13))))
        np.testing.assert_allclose(result[2,2:-2,2:-2],-2/np.sqrt(13))
        np.testing.assert_allclose(result[3,2:-2,2:-2],-3/np.sqrt(13))

    def test_missing_neighbor_not_fabricated_slope(self):
        z=np.ones((9,9))*100;z[4,4]=np.nan
        result=terrain_metrics(z,30)
        self.assertTrue(np.isnan(result[1,3:6,3:6]).all())
        self.assertEqual(result[1,2,2],0)

if __name__=='__main__':unittest.main()
