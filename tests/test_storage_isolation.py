"""
Tests verifying that automated test runs use an isolated test database
('data_test/cods.db') and never pollute the real/build database ('data/cods.db').
"""

import os
import tempfile
import unittest
from unittest.mock import patch

from services import storage_service


class TestStorageIsolation(unittest.TestCase):
    def test_unittest_uses_data_test_directory(self):
        self.assertTrue(storage_service.is_test_environment())
        self.assertEqual(os.path.basename(storage_service.DATA_DIR), "data_test")
        real_db = os.path.normcase(os.path.abspath(os.path.join(storage_service.get_app_dir(), "data", "cods.db")))
        active_db = os.path.normcase(os.path.abspath(storage_service.DB_FILE))
        self.assertNotEqual(active_db, real_db)

    def test_env_override_takes_precedence(self):
        with tempfile.TemporaryDirectory() as tmp_dir:
            with patch.dict(os.environ, {"CODS_DATA_DIR": tmp_dir}):
                resolved = storage_service.resolve_data_dir()
            self.assertEqual(os.path.normcase(os.path.abspath(resolved)), os.path.normcase(os.path.abspath(tmp_dir)))


if __name__ == "__main__":
    unittest.main()
