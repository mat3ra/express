import os
import tempfile
import unittest

import numpy as np

from express.parsers.apps.berkeleygw.formats import band_structure
from express.parsers.apps.berkeleygw.formats.txt import BerkeleyGWTXTParser
from express.parsers.apps.berkeleygw.parser import BerkeleyGWParser

# Two k-points, each with two bands for each of two spin channels: a header line (k-point in crystal coordinates and
# number of rows), then the rows. Columns of the rows: spin, band, E(MF), E(QP).
SPIN_POLARIZED_CONTENT = """\
  0.000000000  0.000000000  0.000000000       4
       1       1   -5.000000000   -5.500000000
       1       2    1.000000000    1.500000000
       2       1   -5.100000000   -5.600000000
       2       2    1.100000000    1.600000000
  0.100000000  0.000000000  0.000000000       4
       1       1   -4.000000000   -4.500000000
       1       2    2.000000000    2.500000000
       2       1   -4.100000000   -4.600000000
       2       2    2.100000000    2.600000000
"""


class BerkeleyGWBandStructureTest(unittest.TestCase):
    def setUp(self):
        self.work_dir = tempfile.TemporaryDirectory()
        with open(os.path.join(self.work_dir.name, "eqp.dat"), "w") as energies_handle:
            energies_handle.write(SPIN_POLARIZED_CONTENT)
        self.txt_parser = BerkeleyGWTXTParser(self.work_dir.name)
        self.blocks = self.txt_parser.quasiparticle_energy_blocks()

    def tearDown(self):
        self.work_dir.cleanup()

    def test_reads_both_spin_channels(self):
        self.assertEqual(band_structure.get_spin_channels(self.blocks), [1, 2])

    def test_reads_each_kpoint_once(self):
        kpoints = band_structure.get_crystal_kpoints(self.blocks)
        np.testing.assert_allclose(kpoints, [[0.0, 0.0, 0.0], [0.1, 0.0, 0.0]])

    def test_arranges_energies_by_kpoint_and_band_for_each_spin(self):
        energies_by_spin = band_structure.get_energies_by_spin(self.blocks, energy_column=3)
        np.testing.assert_allclose(energies_by_spin[0.5], [[-5.5, 1.5], [-4.5, 2.5]])
        np.testing.assert_allclose(energies_by_spin[-0.5], [[-5.6, 1.6], [-4.6, 2.6]])

    def test_arranges_energies_by_band_whatever_the_order_of_the_rows(self):
        blocks = self.blocks[:, [0, 4, 2, 3, 1]]
        energies_by_spin = band_structure.get_energies_by_spin(blocks, energy_column=3)
        np.testing.assert_allclose(energies_by_spin[0.5], [[-5.5, 1.5], [-4.5, 2.5]])
        np.testing.assert_allclose(energies_by_spin[-0.5], [[-5.6, 1.6], [-4.6, 2.6]])

    def test_reports_an_incomplete_file(self):
        with open(os.path.join(self.work_dir.name, "eqp.dat"), "w") as energies_handle:
            energies_handle.writelines(SPIN_POLARIZED_CONTENT.splitlines(keepends=True)[:-1])
        with self.assertRaisesRegex(ValueError, "eqp.dat is incomplete"):
            self.txt_parser.quasiparticle_energy_blocks()

    def test_reads_number_of_valence_bands_of_the_fine_grid(self):
        content = "number_val_bands_coarse 6\nnumber_val_bands_fine 4\nnumber_cond_bands_fine 10\n"
        self.assertEqual(self.txt_parser.number_of_valence_bands(content), 4)

    def test_reports_an_inteqp_input_without_number_of_valence_bands(self):
        with self.assertRaisesRegex(ValueError, "number_val_bands_fine"):
            self.txt_parser.number_of_valence_bands("number_cond_bands_fine 10\n")


class BerkeleyGWParserMissingFilesTest(unittest.TestCase):
    def setUp(self):
        self.work_dir = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.work_dir.cleanup()

    def test_reports_a_missing_quasiparticle_energies_file(self):
        with self.assertRaisesRegex(FileNotFoundError, "eqp.dat"):
            BerkeleyGWParser(work_dir=self.work_dir.name).eigenvalues_at_kpoints()


class BerkeleyGWParserFermiEnergyTest(unittest.TestCase):
    """
    The GW Fermi energy is the quasiparticle valence band maximum, or undetermined for a metal.
    """

    def setUp(self):
        self.work_dir = tempfile.TemporaryDirectory()
        with open(os.path.join(self.work_dir.name, "eqp.dat"), "w") as energies_handle:
            energies_handle.write(SPIN_POLARIZED_CONTENT)

    def tearDown(self):
        self.work_dir.cleanup()

    def write_inteqp_input(self, number_of_valence_bands: int) -> None:
        with open(os.path.join(self.work_dir.name, "inteqp.inp"), "w") as inteqp_input:
            inteqp_input.write(f"number_val_bands_fine {number_of_valence_bands}\nnumber_cond_bands_fine 1\n")

    def test_is_the_quasiparticle_valence_band_maximum(self):
        self.write_inteqp_input(1)
        self.assertEqual(BerkeleyGWParser(work_dir=self.work_dir.name).fermi_energy(), -4.5)

    def test_is_not_determined_for_a_metal(self):
        self.write_inteqp_input(1)
        metal_content = SPIN_POLARIZED_CONTENT.replace(
            "       1       1   -4.000000000   -4.500000000",
            "       1       1   -4.000000000    3.000000000",
        )
        with open(os.path.join(self.work_dir.name, "eqp.dat"), "w") as energies_handle:
            energies_handle.write(metal_content)
        with self.assertRaisesRegex(ValueError, "metal"):
            BerkeleyGWParser(work_dir=self.work_dir.name).fermi_energy()

    def test_reports_a_missing_inteqp_input(self):
        with self.assertRaisesRegex(FileNotFoundError, "inteqp.inp"):
            BerkeleyGWParser(work_dir=self.work_dir.name).fermi_energy()
