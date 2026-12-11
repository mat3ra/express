from tests.unit import UnitTestBase
from express import ExPrESS

WORK_FUNCTION = {"units": "eV", "name": "work_function", "value": 4.02}


class WorkFunctionTest(UnitTestBase):
    def setUp(self):
        super().setUp()

    def tearDown(self):
        super().tearDown()

    def test_work_function(self):
        self.assertDeepAlmostEqual(ExPrESS().property("work_function", value=4.02), WORK_FUNCTION)
