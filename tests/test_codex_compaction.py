import os
import tempfile
import unittest
from pathlib import Path

from codex_compaction import CodexCompaction, CompactionError


class CodexCompactionTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.console_dir = Path(folder.name)

    def test_is_off_until_someone_turns_it_on(self):
        self.assertEqual(CodexCompaction(self.console_dir).state(), {'enabled': False})

    def test_choice_is_kept_for_the_next_console_start(self):
        for enabled in (True, True, False, False):
            self.assertEqual(CodexCompaction(self.console_dir).change(enabled), {'enabled': enabled})
            self.assertEqual(CodexCompaction(self.console_dir).state(), {'enabled': enabled})
        self.assertEqual(os.listdir(self.console_dir), [])

    def test_choice_that_cannot_be_saved_is_an_error(self):
        with self.assertRaises(CompactionError) as error:
            CodexCompaction(self.console_dir / 'missing').change(True)
        self.assertEqual(error.exception.code, 'background_compaction_not_saved')


if __name__ == '__main__':
    unittest.main()
