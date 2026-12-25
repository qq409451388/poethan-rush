"""No engine, no gameplay dependencies. Test archive checks with a synthetic log."""
import unittest
from environment import stats

class TimingTests(unittest.TestCase):
    def setUp(self):
        self.rows=[f'ZJ_STATS {i} wall=20 game=1 render=8 gpu={i} rssMB={i+100} textureMB=512 poolMB=6144' for i in range(1,516)]

    def test_sample_window(self):
        profile=stats('\n'.join(self.rows))
        self.assertEqual(profile['fps'],50)
        self.assertEqual(profile['gpu_ms'],[348.5,496.])
        self.assertEqual(profile['peak_rss_mib'],615)

    def test_gaps(self):
        self.rows.pop(233)
        with self.assertRaises(AssertionError):stats('\n'.join(self.rows))

    def test_duplicate(self):
        self.rows[201]=self.rows[200]
        with self.assertRaises(AssertionError):stats('\n'.join(self.rows))

if __name__=='__main__':unittest.main()
