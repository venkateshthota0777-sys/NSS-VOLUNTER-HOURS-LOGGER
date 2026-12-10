"""
tests/test_core.py - Unit tests for database, validation, tracking, CSV export,
and PDF certificate generation.
"""

from datetime import date
from pathlib import Path
import tempfile
import unittest

from activities import (
    ACTIVITY_TYPES,
    TARGET_HOURS,
    activities_to_dataframe,
    calculate_volunteer_summary,
    filter_activities,
    get_sample_activities,
    prepare_csv_bytes,
    summarize_by_activity_type,
    validate_activity_input,
)
from certificate import generate_certificate_pdf
from database import (
    add_activity,
    clear_all_activities,
    delete_activity,
    get_activity_by_id,
    get_all_activities,
    get_student_profile,
    init_db,
    insert_activities_bulk,
    save_student_profile,
    update_activity,
)


class TestNSSVolunteerLogger(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_nss.db"
        init_db(self.db_path)

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_database_is_empty_on_startup(self) -> None:
        """Ensure sample data is never auto-inserted on startup."""
        self.assertEqual(get_all_activities(self.db_path), [])

    def test_crud_operations(self) -> None:
        activity_id = add_activity(
            activity_name="Campus Cleanliness Drive",
            activity_date="2026-09-10",
            activity_type="Cleanliness Drive",
            hours=5.5,
            description="Cleaned main quadrangle",
            db_path=self.db_path,
        )
        self.assertGreater(activity_id, 0)

        fetched = get_activity_by_id(activity_id, self.db_path)
        self.assertIsNotNone(fetched)
        self.assertEqual(fetched["activity_name"], "Campus Cleanliness Drive")
        self.assertEqual(fetched["hours"], 5.5)

        updated = update_activity(
            activity_id=activity_id,
            activity_name="Campus & Hostel Cleanliness Drive",
            activity_date="2026-09-11",
            activity_type="Community Service",
            hours=7.0,
            description="Updated scope",
            db_path=self.db_path,
        )
        self.assertTrue(updated)
        refetched = get_activity_by_id(activity_id, self.db_path)
        self.assertEqual(refetched["hours"], 7.0)
        self.assertEqual(refetched["activity_type"], "Community Service")

        deleted = delete_activity(activity_id, self.db_path)
        self.assertTrue(deleted)
        self.assertIsNone(get_activity_by_id(activity_id, self.db_path))

    def test_validation_rejects_invalid_and_negative_hours(self) -> None:
        ok, errs, _ = validate_activity_input("", date(2026, 9, 1), ACTIVITY_TYPES[0], 4.0)
        self.assertFalse(ok)
        self.assertTrue(any("name" in e.lower() for e in errs))

        for bad_hours in [0, -3.5, float("nan"), float("inf"), 500, "abc"]:
            ok, errs, _ = validate_activity_input(
                "Tree Drive", date(2026, 9, 1), "Tree Plantation", bad_hours
            )
            self.assertFalse(ok, f"Expected failure for hours={bad_hours}")

        ok, errs, _ = validate_activity_input(
            "Tree Drive", date(2026, 9, 1), "Invalid Type", 3.0
        )
        self.assertFalse(ok)

    def test_volunteer_summary_and_eligibility(self) -> None:
        empty_summary = calculate_volunteer_summary([])
        self.assertEqual(empty_summary["total_hours"], 0.0)
        self.assertEqual(empty_summary["remaining_hours"], TARGET_HOURS)
        self.assertFalse(empty_summary["is_eligible"])
        self.assertEqual(empty_summary["eligibility_status"], "Not Eligible")

        sample = get_sample_activities()
        partial_summary = calculate_volunteer_summary(sample)
        self.assertEqual(partial_summary["total_hours"], 95.0)
        self.assertEqual(partial_summary["remaining_hours"], 25.0)
        self.assertFalse(partial_summary["is_eligible"])

        # Add enough hours to exceed 120 and confirm remaining_hours stays 0.
        over_120 = sample + [
            {
                "id": 99,
                "activity_name": "7-Day NSS Special Camp",
                "activity_date": "2026-12-01",
                "activity_type": "Community Service",
                "hours": 35.0,
                "description": "Rural development camp",
            }
        ]
        eligible_summary = calculate_volunteer_summary(over_120)
        self.assertEqual(eligible_summary["total_hours"], 130.0)
        self.assertEqual(eligible_summary["remaining_hours"], 0.0)
        self.assertTrue(eligible_summary["is_eligible"])
        self.assertEqual(eligible_summary["eligibility_status"], "Eligible for Certificate")

    def test_sample_data_validity_and_bulk_insert(self) -> None:
        samples = get_sample_activities()
        self.assertEqual(len(samples), 8)
        for item in samples:
            ok, errs, _ = validate_activity_input(
                item["activity_name"],
                item["activity_date"],
                item["activity_type"],
                item["hours"],
                item["description"],
            )
            self.assertTrue(ok, f"Sample item failed validation: {errs}")

        count = insert_activities_bulk(samples, self.db_path)
        self.assertEqual(count, 8)
        all_rows = get_all_activities(self.db_path)
        self.assertEqual(len(all_rows), 8)

        grouped = summarize_by_activity_type(all_rows)
        self.assertEqual(len(grouped), 8)

        df = activities_to_dataframe(all_rows)
        filtered = filter_activities(df, search_query="blood", selected_types=["Blood Donation Camp"])
        self.assertEqual(len(filtered), 1)

        cleared = clear_all_activities(self.db_path)
        self.assertEqual(cleared, 8)
        self.assertEqual(get_all_activities(self.db_path), [])

    def test_csv_export(self) -> None:
        add_activity(
            "Health Checkup Camp",
            "2026-10-10",
            "Health Camp",
            6.0,
            "Assisted medical team",
            db_path=self.db_path,
        )
        rows = get_all_activities(self.db_path)
        csv_bytes = prepare_csv_bytes(rows)
        csv_text = csv_bytes.decode("utf-8-sig")
        self.assertIn("Activity name,Date,Activity type,Volunteer hours,Description", csv_text)
        self.assertIn("Health Checkup Camp,2026-10-10,Health Camp,6.0,Assisted medical team", csv_text)

    def test_certificate_generation_and_profile(self) -> None:
        save_student_profile("Ananya Verma", "ABC College of Engineering & Tech", self.db_path)
        profile = get_student_profile(self.db_path)
        self.assertEqual(profile["student_name"], "Ananya Verma")

        with self.assertRaises(ValueError):
            generate_certificate_pdf("Ananya Verma", "ABC College", 119.5)

        pdf_bytes = generate_certificate_pdf(
            student_name="Ananya Verma",
            college_name="ABC College of Engineering & Tech",
            total_hours=125.0,
        )
        self.assertTrue(pdf_bytes.startswith(b"%PDF-"))
        self.assertGreater(len(pdf_bytes), 1500)


if __name__ == "__main__":
    unittest.main()
