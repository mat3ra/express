import unittest

import numpy as np

from express.parsers.utils import cartesian_to_crystal_kpoints, get_band_edges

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


class CrystalKpointsTest(unittest.TestCase):
    def test_converts_cartesian_kpoints_to_crystal_coordinates(self):
        # Simple cubic lattice of side 2 pi bohr: the reciprocal vectors have length 1/bohr, so crystal equals Cartesian
        lattice_vectors = 2 * np.pi * np.eye(3)
        kpoints = np.array([[0.5, 0.0, 0.0], [0.5, 0.5, 0.5]])
        np.testing.assert_allclose(cartesian_to_crystal_kpoints(kpoints, lattice_vectors), kpoints)
