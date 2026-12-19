from tests.unit import UnitTestBase

from express import ExPrESS

SPECIFIC_CONTACT_RESISTIVITY_P = {"units": "ohm*cm^2", "name": "specific_contact_resistivity_p", "value": 1272000000.0}
SPECIFIC_CONTACT_RESISTIVITY_N = {"units": "ohm*cm^2", "name": "specific_contact_resistivity_n", "value": 11.61}


class SpecificContactResistivityTest(UnitTestBase):
    def setUp(self):
        super().setUp()

    def tearDown(self):
        super().tearDown()

    def test_specific_contact_resistivity_p(self):
        self.assertDeepAlmostEqual(
            ExPrESS().property("specific_contact_resistivity_p", value=1272000000.0), SPECIFIC_CONTACT_RESISTIVITY_P
        )

    def test_specific_contact_resistivity_n(self):
        self.assertDeepAlmostEqual(
            ExPrESS().property("specific_contact_resistivity_n", value=11.61), SPECIFIC_CONTACT_RESISTIVITY_N
        )
