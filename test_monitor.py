import os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from monitor import Monitor, collect, save_records, load_records

class Tests(unittest.TestCase):
    def test_01_metrics(self):
        x=collect(os.path.abspath(os.sep))
        for k in ('cpu','ram','disk'): self.assertTrue(0<=x[k]<=100)
        for k in ('free_gb','sent_mb','recv_mb'): self.assertGreaterEqual(x[k],0)
    def test_02_bad_path(self):
        with tempfile.TemporaryDirectory() as p:
            with self.assertRaises(OSError): collect(str(Path(p)/'missing'))
    def test_03_roundtrip(self):
        with tempfile.TemporaryDirectory() as p:
            f=Path(p)/'journal.json'; x=[collect(os.path.abspath(os.sep))]
            save_records(f,x); self.assertEqual(x,load_records(f))
    def test_04_bad_json(self):
        with tempfile.TemporaryDirectory() as p:
            f=Path(p)/'bad.json'; f.write_text('{bad')
            with self.assertRaises(ValueError): load_records(f)
            f.write_text('[{"time":"x"}]')
            with self.assertRaises(ValueError): load_records(f)
    def test_05_gui(self):
        app=Monitor()
        try:
            app.update(); self.assertEqual(len(app.tabs.tabs()),4)
            self.assertTrue(app.refresh()); app.add_record()
            self.assertEqual(len(app.tree.get_children()),1)
        finally: app.destroy()
    def test_06_gui_invalid_path(self):
        app=Monitor()
        try:
            with tempfile.TemporaryDirectory() as p, patch('monitor.messagebox.showerror') as error:
                app.path.set(str(Path(p)/'missing'))
                self.assertFalse(app.refresh()); self.assertIsNone(app.current); error.assert_called_once()
        finally: app.destroy()
if __name__=='__main__': unittest.main(verbosity=2)
