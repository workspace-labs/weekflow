"""Compare Layout A meetings with the public 0.2.2 command-line output."""

from functools import partial
from hashlib import sha256
import json
import unittest

import test_docs_meetings as docs
from test_english_render_baseline import require_baseline_pdf
from test_recorded_meeting import RecordedMeetingFixture
from test_screen_meetings import png
from test_weekflow import cli_date_setup


# Captured from disposable projects at 9091e10. PDF hashes include the receipt
# and use ReportLab 5.0.0. The custom palette puts the design in the fingerprint.
CLOCK = cli_date_setup("2026-12-14")
OLD_PAGE = "25d2ad2249538a4c60b0164dfb07ee68b411e0dd1cd94dacd68121cae9ccfa7e"
REFRESHED_PAGE = "12c89b57ce1026af429eb6e65e9bf8b083bc157dbe26ed07e7ccfca2f6bc0435"
REFRESHED_PDF = "8450dd78452456bb26256ef0fdae41cd7c5e4d125b4e941027a4c36196a26f78"
PREPARED_PDF = "ef455b61c6752ec4ad9e2760f8c56219c858bdc02a57727394be8c2f10c3fa4f"
RECORDED_PDFS = {
    "yes": "6dde4500937a3420d56ec2f683778de5d2ed300993b2c6a1aa93f3f8d72a2474",
    "later": "1f7c8ddc5074424e9f177070a0f1cc7c994ac0d00fd21b5608772f6774c1e764",
    "no": "60297a89dfec35bc1fe91e4f6c756f9cdcc95f92c152eb46948f480ff52962ef",
    None: "06902b791e26f5b2844f2ee7f7b05509b24e12044622316c87ab491bff57769c",
}
DOCS_PAGE = "cb60f2872b6cb237f968b188ef51f5adabea3d93219798ecfb2e48d4ffdffdef"
DOCS_PDF = "f405b1cd696f5fa42c83c94a04cca1689327811e30c244445d0a9bf4c66f31fe"


class ScreenMapCompatibilityTests(RecordedMeetingFixture, unittest.TestCase):
    def command(self, command, *args, setup="", expected=0):
        return super().command(command, *args, setup=CLOCK + setup, expected=expected)

    def prepare_map(self):
        self.start()
        self.add_change()
        self.command("screen", "--id", "menu", "--name", "Menu", "--state", "finished")
        picture = self.scratch / "menu.png"
        picture.write_bytes(png((11, 12, 13)))
        self.command("screen-picture", "--id", "menu", "--file", str(picture),
                     "--kind", "screenshot", "--taken-on", "2026-02-25")
        self.command("screen-check", "--id", "menu")
        self.write_json(self.draft, dict(self.read_json(self.draft), app_ran=True))
        self.command("prepare", "--date", self.meeting_date, "--content", str(self.draft),
                     "--main-color", "#F5C400")

    def test_saved_layout_a_without_marker_survives_refresh_record_and_lock(self):
        self.prepare_map()
        # Recreate an unconfirmed 0.2.x draft and verify its complete HTML.
        saved = self.read_json(self.content)
        saved["design"].pop("screen_map_layout", None)
        self.write_json(self.content, saved)
        self.prepare(confirm=False)
        self.assertNotIn("screen_map_layout", self.read_json(self.content)["design"])
        self.assertEqual(sha256(self.page.read_bytes()).hexdigest(), OLD_PAGE)
        self.command("confirm")
        self.assertEqual(sha256(self.page.read_bytes()).hexdigest(), OLD_PAGE)

        # Confirmed refresh freezes corrections, changing the original fingerprint.
        self.prepare()
        self.assertEqual(sha256(self.page.read_bytes()).hexdigest(), REFRESHED_PAGE)
        self.record_manual("C-001=yes")
        self.assertEqual(sha256(self.page.read_bytes()).hexdigest(), REFRESHED_PAGE)
        original = self.client_copy()
        self.command("sign", "--by", "the client", "--on", self.meeting_date)
        self.command("lock")
        self.pdf.unlink()
        self.assertEqual(self.client_copy(), original)
        self.assertEqual(sha256(self.page.read_bytes()).hexdigest(), REFRESHED_PAGE)
        with self.subTest(artifact="locked PDF"):
            require_baseline_pdf(self)
            self.assertEqual(sha256(original).hexdigest(), REFRESHED_PDF)

    def test_new_map_survives_draft_and_confirmed_refresh(self):
        self.prepare_map()
        self.prepare()
        self.prepare()
        self.assertEqual(self.read_json(self.content)["design"].get("screen_map_layout"), "frames")
        self.assertIn(b"See it working", self.page.read_bytes())

        # A page-only change must still fail the full HTML check.
        saved = self.read_json(self.content)
        del saved["design"]["screen_map_layout"]
        self.write_json(self.content, saved)
        self.assertIn("does not match", self.refuse("record", "--answer", "--attendee", "the owner"))

    def test_new_map_preserves_the_preparation_and_every_recorded_pdf(self):
        self.prepare_map()
        self.assertEqual(self.read_json(self.content)["design"].get("screen_map_layout"), "frames")
        self.assertIn(b"See it working", self.page.read_bytes())
        self.command("confirm")
        prepared = self.client_copy()
        recorded = {}
        for answer in RECORDED_PDFS:
            with self.subTest(answer=answer):
                if answer is None:
                    self.record_manual()
                else:
                    self.record_manual(f"C-001={answer}")
                recorded[answer] = sha256(self.client_copy()).hexdigest()
        with self.subTest(artifact="client PDFs"):
            require_baseline_pdf(self)
            self.assertEqual(sha256(prepared).hexdigest(), PREPARED_PDF)
            self.assertEqual(recorded, RECORDED_PDFS)


class DocsCompatibilityTests(unittest.TestCase):
    def recorded_meeting(self):
        meeting = docs.DocsMeetingTests()
        meeting.setUp()
        self.addCleanup(meeting.doCleanups)
        meeting.invoke = partial(meeting.invoke, setup=CLOCK)
        meeting.start()
        meeting.write_draft()
        meeting.prepare()
        meeting.invoke("confirm")
        meeting.record("D-001=the manager", "D-002=later")
        return meeting

    def test_docs_keeps_its_page_without_a_build_marker(self):
        meeting = self.recorded_meeting()
        content = meeting.page.with_name("week-3-content.json")
        saved = meeting.read(content)
        self.assertNotIn("screen_map_layout", saved["design"])
        self.assertEqual(sha256(meeting.page.read_bytes()).hexdigest(), DOCS_PAGE)
        saved["design"]["screen_map_layout"] = "frames"
        content.write_text(json.dumps(saved), encoding="utf-8")
        self.assertIn("Restore the design", meeting.invoke("client-copy", succeeds=False))

    def test_docs_keeps_its_pdf(self):
        require_baseline_pdf(self)
        meeting = self.recorded_meeting()
        meeting.invoke("client-copy")
        self.assertEqual(sha256(meeting.page.with_suffix(".pdf").read_bytes()).hexdigest(), DOCS_PDF)
