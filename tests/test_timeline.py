import unittest
from loglens.timeline import timeline, save_triage_note
class TimelineTests(unittest.TestCase):
    def test_empty_selection(self): self.assertEqual(timeline("unused.sqlite",[]),[])
    def test_selection_bound(self):
        with self.assertRaises(ValueError): timeline("unused.sqlite",["x"]*101)
    def test_archive_notes_fail_closed(self):
        with self.assertRaises(PermissionError): save_triage_note("unused.sqlite","a","reviewed")
if __name__=="__main__":unittest.main()
