import os
import tempfile
import unittest

import numpy as np

from express.parsers.apps.berkeleygw.formats import band_structure_file
from express.parsers.apps.berkeleygw.parser import BerkeleyGWParser

# Two k-points and two bands for each of two spin channels, in the order inteqp.x writes them: spin, then band,
# then k-point. Columns: spin, band, kx, ky, kz, E(MF), E(QP), E(QP) - E(MF).
SPIN_POLARIZED_CONTENT = """\
# spin    band          kx          ky          kz          E(MF)          E(QP)        Delta E
#                        (Cartesian coordinates)             (eV)           (eV)           (eV)
     1       1     0.00000     0.00000     0.00000   -5.0   -5.5   -0.5
     1       1     0.10000     0.00000     0.00000   -4.0   -4.5   -0.5
     1       2     0.00000     0.00000     0.00000    1.0    1.5    0.5
     1       2     0.10000     0.00000     0.00000    2.0    2.5    0.5
     2       1     0.00000     0.00000     0.00000   -5.1   -5.6   -0.5
     2       1     0.10000     0.00000     0.00000   -4.1   -4.6   -0.5
     2       2     0.00000     0.00000     0.00000    1.1    1.6    0.5
     2       2     0.10000     0.00000     0.00000    2.1    2.6    0.5
"""


class BerkeleyGWBandStructureFileTest(unittest.TestCase):
    def setUp(self):
        self.work_dir = tempfile.TemporaryDirectory()
        file_path = os.path.join(self.work_dir.name, "bandstructure.dat")
        with open(file_path, "w") as band_structure:
            band_structure.write(SPIN_POLARIZED_CONTENT)
        self.rows = band_structure_file.read_band_structure_rows(file_path)

    def tearDown(self):
        self.work_dir.cleanup()

    def test_reads_both_spin_channels(self):
        self.assertEqual(band_structure_file.get_spin_channels(self.rows), [1, 2])

    def test_takes_the_kpoints_from_one_band_of_one_spin_channel(self):
        kpoints = band_structure_file.get_cartesian_kpoints(self.rows)
        np.testing.assert_allclose(kpoints, [[0.0, 0.0, 0.0], [0.1, 0.0, 0.0]])

    def test_arranges_energies_by_kpoint_and_band_for_each_spin(self):
        energies_by_spin = band_structure_file.get_energies_by_spin(self.rows, 2, energy_column=6)
        np.testing.assert_allclose(energies_by_spin[0.5], [[-5.5, 1.5], [-4.5, 2.5]])
        np.testing.assert_allclose(energies_by_spin[-0.5], [[-5.6, 1.6], [-4.6, 2.6]])

    def test_converts_cartesian_kpoints_to_crystal_coordinates(self):
        # Simple cubic lattice of side 2 pi bohr: the reciprocal vectors have length 1/bohr, so crystal equals Cartesian
        lattice_vectors = 2 * np.pi * np.eye(3)
        kpoints = np.array([[0.5, 0.0, 0.0], [0.5, 0.5, 0.5]])
        np.testing.assert_allclose(band_structure_file.cartesian_to_crystal_kpoints(kpoints, lattice_vectors), kpoints)


class BerkeleyGWParserMissingFilesTest(unittest.TestCase):
    def setUp(self):
        self.work_dir = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.work_dir.cleanup()

    def test_reports_a_missing_band_structure_file(self):
        with self.assertRaisesRegex(FileNotFoundError, "bandstructure.dat"):
            BerkeleyGWParser(work_dir=self.work_dir.name).eigenvalues_at_kpoints()

    def test_reports_a_missing_mean_field_xml(self):
        with open(os.path.join(self.work_dir.name, "bandstructure.dat"), "w") as band_structure:
            band_structure.write(SPIN_POLARIZED_CONTENT)
        with self.assertRaisesRegex(FileNotFoundError, "mean-field Quantum ESPRESSO"):
            BerkeleyGWParser(work_dir=self.work_dir.name).eigenvalues_at_kpoints()
