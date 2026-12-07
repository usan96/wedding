import unittest
from datetime import date, datetime, time, timezone
from urllib.parse import parse_qs, urlsplit

import support  # noqa: F401  (puts scripts/ on sys.path)
from calendar_event import calendar_file, event_window_utc, google_calendar_url

START, END = event_window_utc(date(2027, 3, 13), time(14, 30))


class CalendarEvent(unittest.TestCase):
    def test_window_is_ninety_minutes_in_utc(self):
        self.assertEqual((START, END), (datetime(2027, 3, 13, 5, 30, tzinfo=timezone.utc),
                                        datetime(2027, 3, 13, 7, 0, tzinfo=timezone.utc)))

    def test_morning_ceremony_starts_the_previous_utc_day(self):
        start, _ = event_window_utc(date(2027, 3, 13), time(8, 0))
        self.assertEqual(start, datetime(2027, 3, 12, 23, 0, tzinfo=timezone.utc))

    def test_calendar_file(self):
        text = calendar_file("예시 신랑 ♥ 예시 신부 결혼식", "예시 웨딩홀 2층 예시 홀, 예시 주소",
                             "https://example.com/wedding/", "https://example.com/wedding/", START, END,
                             "wedding-20270313T053000Z@example.com")
        self.assertTrue(text.startswith("BEGIN:VCALENDAR\r\nVERSION:2.0\r\n"))
        self.assertTrue(text.endswith("END:VEVENT\r\nEND:VCALENDAR\r\n"))
        self.assertNotIn("\n", text.replace("\r\n", ""))
        for line in ("DTSTART:20270313T053000Z", "DTEND:20270313T070000Z", "DTSTAMP:20270313T053000Z",
                     "UID:wedding-20270313T053000Z@example.com", "SUMMARY:예시 신랑 ♥ 예시 신부 결혼식",
                     "LOCATION:예시 웨딩홀 2층 예시 홀\\, 예시 주소", "URL:https://example.com/wedding/"):
            self.assertIn(line + "\r\n", text)
        for line in text.split("\r\n"):
            self.assertLessEqual(len(line.encode("utf-8")), 75)

    def test_long_values_are_folded_and_unfold_back(self):
        text = calendar_file("가" * 60, "L", "D", "https://example.com/", START, END, "u@example.com")
        self.assertIn("SUMMARY:" + "가" * 60, text.replace("\r\n ", ""))
        folded = [line for line in text.split("\r\n") if line.startswith(" ")]
        self.assertGreaterEqual(len(folded), 2)
        for line in text.split("\r\n"):
            with self.subTest(line=line[:12]):
                self.assertLessEqual(len(line.encode("utf-8")), 75)

    def test_google_link(self):
        url = google_calendar_url("예시 신랑 ♥ 예시 신부 결혼식", "예시 웨딩홀, 예시 주소",
                                  "https://example.com/wedding/", START, END)
        self.assertTrue(url.startswith("https://calendar.google.com/calendar/render?action=TEMPLATE&"))
        query = parse_qs(urlsplit(url).query)
        self.assertEqual(query["dates"], ["20270313T053000Z/20270313T070000Z"])
        self.assertEqual(query["text"], ["예시 신랑 ♥ 예시 신부 결혼식"])
        self.assertEqual(query["location"], ["예시 웨딩홀, 예시 주소"])


if __name__ == "__main__":
    unittest.main()
