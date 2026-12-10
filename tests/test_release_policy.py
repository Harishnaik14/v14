import unittest
from datetime import datetime
from unittest.mock import patch
from zoneinfo import ZoneInfo

import release_policy


class ReleasePolicyTests(unittest.TestCase):
    def test_release_window_is_closed_before_scheduled_time(self):
        now = datetime(2026, 12, 11, 0, 17, tzinfo=ZoneInfo("Asia/Kolkata"))

        with patch.object(release_policy, "get_current_time", return_value=now):
            self.assertFalse(release_policy.verify_release_time())

    def test_release_window_opens_at_scheduled_time(self):
        now = datetime(2026, 12, 11, 0, 18, tzinfo=ZoneInfo("Asia/Kolkata"))

        with patch.object(release_policy, "get_current_time", return_value=now):
            self.assertTrue(release_policy.verify_release_time())

    def test_release_window_closes_after_configured_duration(self):
        now = datetime(2026, 12, 11, 1, 49, tzinfo=ZoneInfo("Asia/Kolkata"))

        with patch.object(release_policy, "get_current_time", return_value=now):
            self.assertFalse(release_policy.verify_release_time())


if __name__ == "__main__":
    unittest.main()
