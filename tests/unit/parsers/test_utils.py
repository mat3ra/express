import unittest

import numpy as np

from express.parsers.utils import get_band_edges

# Energies (eV) of two bands at two k-points for each spin, of shape (number of k-points, number of bands)
ENERGIES_BY_SPIN = {
    0.5: np.array([[-5.5, 1.5], [-4.5, 2.5]]),
    -0.5: np.array([[-5.6, 1.6], [-4.6, 2.6]]),
}


class BandEdgesTest(unittest.TestCase):
    def test_band_edges_span_both_spins(self):
        # Highest band-1 energy over both spins (-4.5, spin up) and lowest band-2 energy (1.5, spin up)
        self.assertEqual(get_band_edges(ENERGIES_BY_SPIN, 1), (-4.5, 1.5))

    def test_band_edges_need_a_conduction_band(self):
        with self.assertRaisesRegex(ValueError, "at least one conduction band"):
            get_band_edges(ENERGIES_BY_SPIN, 2)
