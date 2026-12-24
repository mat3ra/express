import os
import tempfile
import unittest

import numpy as np

from express.parsers.apps.berkeleygw.formats import band_structure
from express.parsers.apps.berkeleygw.formats.txt import BerkeleyGWTXTParser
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


class BerkeleyGWBandStructureTest(unittest.TestCase):
    def setUp(self):
        self.work_dir = tempfile.TemporaryDirectory()
        with open(os.path.join(self.work_dir.name, "bandstructure.dat"), "w") as band_structure_handle:
            band_structure_handle.write(SPIN_POLARIZED_CONTENT)
        self.txt_parser = BerkeleyGWTXTParser(self.work_dir.name)
        self.rows = self.txt_parser.band_structure_rows()

    def tearDown(self):
        self.work_dir.cleanup()

    def test_reads_both_spin_channels(self):
        self.assertEqual(band_structure.get_spin_channels(self.rows), [1, 2])

    def test_takes_the_kpoints_from_one_band_of_one_spin_channel(self):
        kpoints = band_structure.get_cartesian_kpoints(self.rows)
        np.testing.assert_allclose(kpoints, [[0.0, 0.0, 0.0], [0.1, 0.0, 0.0]])

    def test_arranges_energies_by_kpoint_and_band_for_each_spin(self):
        energies_by_spin = band_structure.get_energies_by_spin(self.rows, 2, energy_column=6)
        np.testing.assert_allclose(energies_by_spin[0.5], [[-5.5, 1.5], [-4.5, 2.5]])
        np.testing.assert_allclose(energies_by_spin[-0.5], [[-5.6, 1.6], [-4.6, 2.6]])

    def test_band_edges_span_both_spins(self):
        energies_by_spin = band_structure.get_energies_by_spin(self.rows, 2, energy_column=6)
        # Highest band-1 energy over both spins (-4.5, spin up) and lowest band-2 energy (1.5, spin up)
        self.assertEqual(band_structure.get_band_edges(energies_by_spin, 1), (-4.5, 1.5))

    def test_band_edges_need_a_conduction_band(self):
        energies_by_spin = band_structure.get_energies_by_spin(self.rows, 2, energy_column=6)
        with self.assertRaisesRegex(ValueError, "at least one conduction band"):
            band_structure.get_band_edges(energies_by_spin, 2)

    def test_reads_number_of_valence_bands_of_the_fine_grid(self):
        content = "number_val_bands_coarse 6\nnumber_val_bands_fine 4\nnumber_cond_bands_fine 10\n"
        self.assertEqual(self.txt_parser.number_of_valence_bands(content), 4)

    def test_reports_an_inteqp_input_without_number_of_valence_bands(self):
        with self.assertRaisesRegex(ValueError, "number_val_bands_fine"):
            self.txt_parser.number_of_valence_bands("number_cond_bands_fine 10\n")

    def test_converts_cartesian_kpoints_to_crystal_coordinates(self):
        # Simple cubic lattice of side 2 pi bohr: the reciprocal vectors have length 1/bohr, so crystal equals Cartesian
        lattice_vectors = 2 * np.pi * np.eye(3)
        kpoints = np.array([[0.5, 0.0, 0.0], [0.5, 0.5, 0.5]])
        np.testing.assert_allclose(band_structure.cartesian_to_crystal_kpoints(kpoints, lattice_vectors), kpoints)


class BerkeleyGWParserMissingFilesTest(unittest.TestCase):
    def setUp(self):
        self.work_dir = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.work_dir.cleanup()

    def test_reports_a_missing_band_structure_file(self):
        with self.assertRaisesRegex(FileNotFoundError, "bandstructure.dat"):
            BerkeleyGWParser(work_dir=self.work_dir.name).eigenvalues_at_kpoints()

    def test_reports_a_missing_mean_field_xml(self):
        with open(os.path.join(self.work_dir.name, "bandstructure.dat"), "w") as band_structure_handle:
            band_structure_handle.write(SPIN_POLARIZED_CONTENT)
        with self.assertRaisesRegex(FileNotFoundError, "mean-field Quantum ESPRESSO"):
            BerkeleyGWParser(work_dir=self.work_dir.name).eigenvalues_at_kpoints()


class BerkeleyGWParserFermiEnergyTest(unittest.TestCase):
    """
    The GW Fermi energy is the quasiparticle valence band maximum, or undetermined for a metal.
    """

    def setUp(self):
        self.work_dir = tempfile.TemporaryDirectory()
        with open(os.path.join(self.work_dir.name, "bandstructure.dat"), "w") as band_structure_handle:
            band_structure_handle.write(SPIN_POLARIZED_CONTENT)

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
            "     1       1     0.10000     0.00000     0.00000   -4.0   -4.5   -0.5",
            "     1       1     0.10000     0.00000     0.00000   -4.0    3.0    7.0",
        )
        with open(os.path.join(self.work_dir.name, "bandstructure.dat"), "w") as band_structure_handle:
            band_structure_handle.write(metal_content)
        with self.assertRaisesRegex(ValueError, "metal"):
            BerkeleyGWParser(work_dir=self.work_dir.name).fermi_energy()

    def test_reports_a_missing_inteqp_input(self):
        with self.assertRaisesRegex(FileNotFoundError, "inteqp.inp"):
            BerkeleyGWParser(work_dir=self.work_dir.name).fermi_energy()
