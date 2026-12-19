from tests.unit import UnitTestBase
from express.properties.scalar.scalar_property_context import ScalarPropertyFromContext

SPECIFIC_CONTACT_RESISTIVITY_P = {"units": "ohm*cm^2", "name": "specific_contact_resistivity_p", "value": 1272000000.0}
SPECIFIC_CONTACT_RESISTIVITY_N = {"units": "ohm*cm^2", "name": "specific_contact_resistivity_n", "value": 11.61}


class SpecificContactResistivityTest(UnitTestBase):
    def setUp(self):
        super().setUp()

    def tearDown(self):
        super().tearDown()

    def test_specific_contact_resistivity_p(self):
        property_ = ScalarPropertyFromContext("specific_contact_resistivity_p", None, value=1272000000.0)
        self.assertDeepAlmostEqual(property_.serialize_and_validate(), SPECIFIC_CONTACT_RESISTIVITY_P)

    def test_specific_contact_resistivity_n(self):
        property_ = ScalarPropertyFromContext("specific_contact_resistivity_n", None, value=11.61)
        self.assertDeepAlmostEqual(property_.serialize_and_validate(), SPECIFIC_CONTACT_RESISTIVITY_N)
