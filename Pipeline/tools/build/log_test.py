from io import StringIO
from unittest import TestCase, main

from build.log import ConsoleLog, ProgressLine, columns


class Terminal(StringIO):
    def isatty(self):
        return True


class ProgressTest(TestCase):
    def test_live_status_does_not_pollute_log_and_clears_before_warning(self):
        terminal, logfile = Terminal(), StringIO()
        mirror = ConsoleLog(terminal, logfile, ProgressLine(terminal))
        mirror.progress("FIELD 대사", (1, "FSHIP_25.DAT"), cached=False)
        self.assertIn("Disc 1 | FSHIP_25.DAT", terminal.getvalue())
        self.assertEqual(logfile.getvalue(), "")
        mirror.write("경고: example\n")
        self.assertTrue(terminal.getvalue().endswith("\r경고: example\n"))
        self.assertEqual(logfile.getvalue(), "경고: example\n")

    def test_redirect_uses_plain_rate_limited_updates(self):
        console = StringIO()
        p = ProgressLine(console)
        p.update("FIELD 대사", (1, "A.DAT"), cached=False)
        p.update("FIELD 대사", (1, "B.DAT"), cached=False)
        p.update("메뉴", "C.MNU", cached=True)
        self.assertIn("A.DAT", console.getvalue())
        self.assertNotIn("B.DAT", console.getvalue())
        self.assertIn("C.MNU", console.getvalue())
        self.assertNotIn("\r", console.getvalue())

    def test_status_is_clipped_by_display_columns(self):
        self.assertEqual(columns("A가B", 2), ("A", 1))
        self.assertEqual(columns("A가B", 3), ("A가", 3))


if __name__ == "__main__":
    main()
