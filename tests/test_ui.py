"""
tests/test_ui.py - Streamlit AppTest integration tests covering all 6 pages.
"""

from pathlib import Path
import tempfile
import unittest

from streamlit.testing.v1 import AppTest

import database


class TestStreamlitPages(unittest.TestCase):
    def setUp(self) -> None:
        self.db_path = database.DEFAULT_DB_PATH
        self.existed_before = self.db_path.exists()
        self.backup_bytes = self.db_path.read_bytes() if self.existed_before else None
        if self.existed_before:
            self.db_path.unlink()

    def tearDown(self) -> None:
        if self.db_path.exists():
            self.db_path.unlink()
        if self.existed_before and self.backup_bytes is not None:
            self.db_path.write_bytes(self.backup_bytes)

    def test_all_pages_render_and_flows_work(self) -> None:
        app_path = Path(__file__).resolve().parent.parent / "app.py"
        at = AppTest.from_file(str(app_path), default_timeout=15)
        at.run()
        self.assertEqual(len(at.exception), 0, f"Dashboard exception: {at.exception}")

        # Navigate across all 6 pages when DB is empty.
        pages = [
            "🏠 Dashboard",
            "➕ Add Activity",
            "📋 Activity History",
            "📊 Analytics",
            "📥 Export Reports",
            "🎓 Certificate",
        ]
        for page_name in pages:
            at.sidebar.radio[0].set_value(page_name).run()
            self.assertEqual(len(at.exception), 0, f"Exception on {page_name}: {at.exception}")

        # Load sample activities via sidebar button (95.0 hours).
        at.sidebar.button[0].click().run()
        self.assertEqual(len(at.exception), 0, f"Exception after loading samples: {at.exception}")
        self.assertEqual(len(database.get_all_activities()), 8)

        # Navigate all pages with sample data loaded (not yet eligible).
        for page_name in pages:
            at.sidebar.radio[0].set_value(page_name).run()
            self.assertEqual(
                len(at.exception), 0, f"Exception on {page_name} with sample data: {at.exception}"
            )

        # Add a 30-hour Special Camp on Add Activity page to cross 120 hours.
        at.sidebar.radio[0].set_value("➕ Add Activity").run()
        at.text_input[0].set_value("7-Day NSS Special Camp")
        at.number_input[0].set_value(30.0)
        at.text_area[0].set_value("Rural village development camp")
        at.button[0].click().run()
        self.assertEqual(len(at.exception), 0, f"Exception adding activity: {at.exception}")
        self.assertEqual(len(database.get_all_activities()), 9)

        # Verify Certificate page now allows PDF generation.
        at.sidebar.radio[0].set_value("🎓 Certificate").run()
        self.assertEqual(len(at.exception), 0)
        at.text_input[0].set_value("Rohan Kulkarni")
        at.text_input[1].set_value("Government Engineering College")
        at.button[0].click().run()
        self.assertEqual(len(at.exception), 0, f"Exception generating certificate: {at.exception}")
        self.assertTrue(
            any("ready for download" in s.value for s in at.success),
            "Expected certificate ready success message",
        )


if __name__ == "__main__":
    unittest.main()
