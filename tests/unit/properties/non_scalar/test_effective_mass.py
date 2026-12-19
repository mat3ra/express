from tests.unit import UnitTestBase

from express import ExPrESS

EFFECTIVE_MASS_VALUES = [
    {"type": "valence", "bandIndex": 5, "kpoint": [0, 0, 0], "masses": [0.165, 0.165, 0.165]},
    {"type": "valence", "bandIndex": 7, "kpoint": [0, 0, 0], "masses": [0.536, 0.536, 0.536]},
    {
        "type": "conduction",
        "bandIndex": 9,
        "kpoint": [0.42, 0.42, 0],
        "masses": [0.956, 0.195, 0.195],
        "directions": [[0.8165, 0.5774, 0.0], [0.0087, -0.0123, -0.9999], [-0.5773, 0.8164, -0.015]],
    },
]
EFFECTIVE_MASS = {"name": "effective_mass", "values": EFFECTIVE_MASS_VALUES}


class EffectiveMassTest(UnitTestBase):
    def setUp(self):
        super().setUp()

    def tearDown(self):
        super().tearDown()

    def test_effective_mass_from_value(self):
        self.assertDeepAlmostEqual(ExPrESS().property("effective_mass", value=EFFECTIVE_MASS_VALUES), EFFECTIVE_MASS)
