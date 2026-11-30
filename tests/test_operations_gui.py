"""Integração da interface administrativa sem webcam e sem pessoas reais."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from face_capture.storage import Store


@unittest.skipUnless(os.environ.get("FACE_CAPTURE_GUI_TEST") == "1", "Requer display")
class OperationsGuiTests(unittest.TestCase):
    def test_manual_registration_and_report(self):
        import tkinter as tk
        from face_capture.operations import OperationsApp
        with tempfile.TemporaryDirectory() as directory:
            root = tk.Tk()
            app = OperationsApp(root, Store(Path(directory) / "data.sqlite3"))
            try:
                root.update()
                app.code.set("TESTE-99")
                app.name.set("Pessoa fictícia")
                app.role.set("Equipe teste")
                app.add_person()
                self.assertEqual(len(app.people_tree.get_children()), 1)
                app.manual.set("TESTE-99")
                with patch("face_capture.operations.messagebox.askyesno", return_value=True):
                    app.record_manual()
                self.assertEqual(len(app.history_tree.get_children()), 1)
                app.manual.set("TESTE-99")
                with patch("face_capture.operations.messagebox.askyesno", return_value=True):
                    app.record_manual()
                self.assertEqual(len(list(app.store.history())), 1)
            finally:
                app.close()

    def test_enrollment_actions_scroll_at_minimum_window_size(self):
        import tkinter as tk
        from face_capture.operations import OperationsApp
        with tempfile.TemporaryDirectory() as directory:
            root = tk.Tk()
            with patch.object(OperationsApp, "refresh_cloud", lambda self: None):
                app = OperationsApp(root, Store(Path(directory) / "layout.sqlite3"))
            try:
                root.geometry("960x690")
                app.tabs.select(app.people_tab)
                root.update()
                app.people_canvas.yview_moveto(1)
                root.update()
                button = app.people_last_action
                self.assertGreaterEqual(button.winfo_rooty(), app.people_canvas.winfo_rooty())
                self.assertLessEqual(button.winfo_rooty() + button.winfo_height(),
                                     app.people_canvas.winfo_rooty() + app.people_canvas.winfo_height())
            finally:
                app.close()
