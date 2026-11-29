"""Teste da interface real com display virtual e sem dados biométricos."""
import os
import time
import unittest

from face_capture.engines import DemoEngine


@unittest.skipUnless(os.environ.get("FACE_CAPTURE_GUI_TEST") == "1", "Requer display")
class GuiTests(unittest.TestCase):
    def test_demo_flow(self):
        import tkinter as tk
        from face_capture.ui import App

        root = tk.Tk()
        app = App(root, DemoEngine(), 0, simulated=True)
        try:
            root.update()
            self.assertEqual(str(app.compare_button.cget("state")), "disabled")
            app.enroll_button.invoke()
            self.wait_for_result(root, app)
            self.assertTrue(app.session.ready)
            app.compare_button.invoke()
            self.wait_for_result(root, app)
            self.assertIn("Compatível", app.result.get())
            app.other_button.invoke()
            self.wait_for_result(root, app)
            self.assertIn("Incompatível", app.result.get())
            self.assertEqual(app.session.attempts, 2)
            app.clear_button.invoke()
            self.assertFalse(app.session.ready)
            self.assertEqual(app.session.attempts, 0)
        finally:
            app.close()

    def wait_for_result(self, root, app):
        deadline = time.monotonic() + 5
        while app.future is not None and time.monotonic() < deadline:
            root.update()
            time.sleep(0.01)
        self.assertIsNone(app.future, "Operação não terminou dentro do limite")
