import tempfile
from pathlib import Path
from unittest.mock import MagicMock

import numpy as np

from express.parsers.apps.espresso.formats.txt import EspressoTXTParser
from express.properties.non_scalar.dielectric_tensor import DielectricTensor
from tests.unit import UnitTestBase

WHITESPACE_SEPARATED_CONTENT = """# energy grid [eV]     epsr_x  epsr_y  epsr_z
# plasmon frequences [eV]:    17.763649847   17.763705060   17.763291644
    0.000000000   20.137876673   20.137876704   20.137849785
    0.060120240   20.143821034   20.143821066   20.143794147
    0.120240481   20.161680126   20.161680158   20.161653237
"""

FUSED_AND_OVERFLOWED_CONTENT = """# energy grid [eV]     epsi_x  epsi_y  epsi_z
#
    0.001000000******************************    0.535568658
    0.01099875034751.87192167834751.855393020    0.052838001
    0.020997500-3698.162040701-3698.160281379   10.787009810
    0.040995000 8078.833597569 8078.829755096    0.028957706
"""

NAN_CONTENT = """# energy grid [eV]     epsr_x  epsr_y  epsr_z
    0.000000000            NaN            NaN   20.137849785
"""

# Quantum ESPRESSO 6.3 epsilon.x output for an Au(111) slab with the Drude intraband term: fused and overflowed fields
AU_SLAB_FIXTURE_DIRECTORY = Path("fixtures", "espresso", "v6_3", "test-010")
AU_SLAB_NUMBER_OF_ENERGIES = 801


class DielectricTensorGenericTest(UnitTestBase):
    def setUp(self):
        super().setUp()
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.parser = EspressoTXTParser(self.temporary_directory.name)

    def tearDown(self):
        self.temporary_directory.cleanup()
        super().tearDown()

    def parse_content(self, content: str) -> np.ndarray:
        dat_file = Path(self.temporary_directory.name, "epsr.dat")
        dat_file.write_text(content)
        return self.parser.dielectric_tensor_generic(dat_file)

    def parse_au_slab_fixture(self, filename: str) -> np.ndarray:
        return self.parser.dielectric_tensor_generic(Path(self.rootDir, AU_SLAB_FIXTURE_DIRECTORY, filename))

    def assert_rows(self, data: np.ndarray, expected_rows: list):
        self.assertEqual(data.dtype.names, ("energy", "eps"))
        self.assertEqual(len(data), len(expected_rows))
        for row, expected_row in zip(data, expected_rows):
            np.testing.assert_allclose([row["energy"], *row["eps"]], expected_row, rtol=0, atol=1e-9)

    def test_whitespace_separated_columns(self):
        self.assert_rows(
            self.parse_content(WHITESPACE_SEPARATED_CONTENT),
            [
                [0.000000000, 20.137876673, 20.137876704, 20.137849785],
                [0.060120240, 20.143821034, 20.143821066, 20.143794147],
                [0.120240481, 20.161680126, 20.161680158, 20.161653237],
            ],
        )

    def test_fused_fields_are_split_and_overflowed_fields_become_zero(self):
        self.assert_rows(
            self.parse_content(FUSED_AND_OVERFLOWED_CONTENT),
            [
                [0.001000000, 0.0, 0.0, 0.535568658],
                [0.010998750, 34751.871921678, 34751.855393020, 0.052838001],
                [0.020997500, -3698.162040701, -3698.160281379, 10.787009810],
                [0.040995000, 8078.833597569, 8078.829755096, 0.028957706],
            ],
        )

    def test_nan_values_become_zero(self):
        self.assert_rows(self.parse_content(NAN_CONTENT), [[0.0, 0.0, 0.0, 20.137849785]])

    def test_missing_file_returns_none(self):
        self.assertIsNone(self.parser.dielectric_tensor_generic(Path(self.temporary_directory.name, "epsr.dat")))

    def test_au_slab_real_and_imaginary_parts_share_energy_grid(self):
        real_part = self.parse_au_slab_fixture("epsr.dat")
        imaginary_part = self.parse_au_slab_fixture("epsi.dat")
        self.assertEqual(len(real_part), AU_SLAB_NUMBER_OF_ENERGIES)
        np.testing.assert_array_equal(real_part["energy"], imaginary_part["energy"])
        self.assertFalse(np.isnan(real_part["eps"]).any() or np.isnan(imaginary_part["eps"]).any())
        self.assert_rows(
            real_part[[0, -1]],
            [[0.001, -3861.134298075, -3861.132461237, 10.785534417], [8.0, -0.076776725, -0.076776513, 0.399427904]],
        )
        self.assert_rows(
            imaginary_part[[0, -1]], [[0.001, 0.0, 0.0, 0.535568658], [8.0, 1.561186918, 1.561190778, 1.977884468]]
        )

    def test_au_slab_dielectric_tensor_property_validates(self):
        parser = MagicMock()
        tensors = {filename: self.parse_au_slab_fixture(filename) for filename in ("epsr.dat", "epsi.dat")}
        parser.attach_mock(MagicMock(return_value=tensors), "dielectric_tensor")
        serialized = DielectricTensor("dielectric_tensor", parser).serialize_and_validate()
        self.assertEqual([value["part"] for value in serialized["values"]], ["real", "imaginary"])
        for value in serialized["values"]:
            self.assertEqual(len(value["frequencies"]), AU_SLAB_NUMBER_OF_ENERGIES)
            self.assertEqual(len(value["components"]), AU_SLAB_NUMBER_OF_ENERGIES)
