from express import ExPrESS
from express.parsers.apps.berkeleygw.parser import BerkeleyGWParser
from tests.integration import IntegrationTestBase

# Silicon, inteqp.x of BerkeleyGW 4.0 onto the default face-centered cubic k-path of the web application:
# Γ-X-W-K-Γ-L-U-W-L | U-X, 10 steps between corners (101 k-points), 14 bands. The corners in crystal coordinates,
# as in the K_POINTS crystal_b card of the mean-field pw.x bands run (pw_bands_bgw_wfn_fi).
PATH_CORNERS = [
    [0.0, 0.0, 0.0],
    [0.5, 0.0, 0.5],
    [0.5, 0.25, 0.75],
    [0.375, 0.375, 0.75],
    [0.0, 0.0, 0.0],
    [0.5, 0.5, 0.5],
    [0.625, 0.25, 0.625],
    [0.5, 0.25, 0.75],
    [0.5, 0.5, 0.5],
    [0.625, 0.25, 0.625],
    [0.5, 0.0, 0.5],
]
STEPS_BETWEEN_CORNERS = 10
NUMBER_OF_KPOINTS = 101
NUMBER_OF_BANDS = 14
# E(QP) of the first rows of bandstructure.dat: band 1 at the first two k-points, and band 4 (the valence band
# maximum) at Γ
FIRST_BAND_QUASIPARTICLE_ENERGIES = [-6.022549087, -5.979415054]
VALENCE_BAND_INDEX = 3
# GW valence band maximum: the highest E(QP) of band 4 (number_val_bands_fine 4 in inteqp.inp), at Γ
QUASIPARTICLE_VALENCE_BAND_MAXIMUM = 5.821455659


class TestBerkeleyGWParser(IntegrationTestBase):
    def setUp(self):
        super().setUp()
        self.parser = BerkeleyGWParser(work_dir=self.workDir, stdout_file=self.stdoutFile, version="4.0")

    def test_berkeleygw_nspins(self):
        self.assertEqual(self.parser.nspins(), 1)

    def test_berkeleygw_number_of_kpoints_and_bands(self):
        eigenvalues_at_kpoints = self.parser.eigenvalues_at_kpoints()
        self.assertEqual(len(eigenvalues_at_kpoints), NUMBER_OF_KPOINTS)
        for eigenvalues_at_kpoint in eigenvalues_at_kpoints:
            self.assertEqual(len(eigenvalues_at_kpoint["eigenvalues"]), 1)
            self.assertEqual(len(eigenvalues_at_kpoint["eigenvalues"][0]["energies"]), NUMBER_OF_BANDS)

    def test_berkeleygw_kpoints_at_path_corners_in_crystal_coordinates(self):
        kpoints = [eigenvalues_at_kpoint["kpoint"] for eigenvalues_at_kpoint in self.parser.eigenvalues_at_kpoints()]
        # bandstructure.dat writes the Cartesian k-points with 5 decimals
        self.assertDeepAlmostEqual(kpoints[::STEPS_BETWEEN_CORNERS], PATH_CORNERS, places=4)

    def test_berkeleygw_quasiparticle_energies(self):
        eigenvalues_at_kpoints = self.parser.eigenvalues_at_kpoints()
        first_band_energies = [kpoint["eigenvalues"][0]["energies"][0] for kpoint in eigenvalues_at_kpoints[:2]]
        self.assertDeepAlmostEqual(first_band_energies, FIRST_BAND_QUASIPARTICLE_ENERGIES, places=6)
        valence_band_energies = [
            kpoint["eigenvalues"][0]["energies"][VALENCE_BAND_INDEX] for kpoint in eigenvalues_at_kpoints
        ]
        gamma_point_index = 4 * STEPS_BETWEEN_CORNERS
        self.assertEqual(max(valence_band_energies), valence_band_energies[gamma_point_index])

    def test_berkeleygw_fermi_energy_is_the_quasiparticle_valence_band_maximum(self):
        self.assertAlmostEqual(self.parser.fermi_energy(), QUASIPARTICLE_VALENCE_BAND_MAXIMUM, places=6)

    def test_berkeleygw_band_structure_property(self):
        band_structure = ExPrESS("berkeleygw", work_dir=self.workDir, stdout_file=self.stdoutFile).property(
            "band_structure"
        )
        self.assertEqual(band_structure["name"], "band_structure")
        self.assertEqual(len(band_structure["xDataArray"]), NUMBER_OF_KPOINTS)
        self.assertEqual(len(band_structure["yDataSeries"]), NUMBER_OF_BANDS)
        self.assertEqual(band_structure["spin"], [0.5] * NUMBER_OF_BANDS)
