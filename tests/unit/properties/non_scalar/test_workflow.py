from unittest import mock

from express.properties.workflow import PyMLTrainAndPredictWorkflow
from tests.fixtures.pyML.data import (
    ARGS,
    CONTEXT_DIR_RELATIVE_PATH,
    MOCK_BASENAMES,
    NAME,
    OBJECT_STORAGE_DATA,
    PARSER,
    UPLOAD_DIR,
    WORK_DIR,
    WORKFLOW_PREDICT,
    WORKFLOW_TRAIN,
)
from tests.unit import UnitTestBase


class WorkflowTest(UnitTestBase):
    def setUp(self):
        super().setUp()

    def tearDown(self):
        super().setUp()

    @mock.patch("express.properties.workflow.os.listdir")
    def test_pyml_workflow(self, mock_os_listdir):
        mock_os_listdir.return_value = MOCK_BASENAMES

        name = NAME
        parser = PARSER
        args = ARGS
        kwargs = {
            "work_dir": WORK_DIR,
            "upload_dir": UPLOAD_DIR,
            "object_storage_data": OBJECT_STORAGE_DATA,
            "context_dir_relative_path": CONTEXT_DIR_RELATIVE_PATH,
            "workflow": WORKFLOW_TRAIN,
        }

        property_ = PyMLTrainAndPredictWorkflow(name, parser, *args, **kwargs)
        self.assertDeepAlmostEqual(property_.serialize_and_validate(), WORKFLOW_PREDICT)
