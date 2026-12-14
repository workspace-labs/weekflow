"""New layout A build maps use the same checked facts as the original map."""

from base64 import b64encode
from dataclasses import replace
from unittest import TestCase

from test_meeting_page import PageMarkup
from test_screen_render import picture, screen_view
from weekflow_tool.meeting_design import studio_design, validate_snapshot
from weekflow_tool.meeting_design_colors import chosen_palette, contrast
from weekflow_tool.page_html import render_html
from weekflow_tool.storage import Refusal


def framed_view(language="en", app_ran=True):
    view = screen_view(app_ran)
    design = replace(studio_design(language), page_layout="a", screen_map_layout="frames")
    return replace(view, project=dict(view.project, language=language), design=design)


def panel(view):
    return render_html(view).split('id="panel-2"', 1)[1].split('id="panel-3"', 1)[0]


def try_panel(view):
    return panel(view).split('class="map-try"', 1)[1].split('</section>', 1)[0]


class ScreenFrameTests(TestCase):
    def test_webkit_tab_order_includes_switch_frames_and_close_controls(self):
        controls = [attrs for tag, attrs in PageMarkup(panel(framed_view())).tags
                    if tag == "input" or tag == "button" and "popovertarget" in attrs]
        self.assertEqual(len(controls), 2 + 4 * 2)
        self.assertEqual({attrs.get("tabindex") for attrs in controls}, {"0"})

    def test_layout_marker_is_optional_and_only_valid_for_layout_a(self):
        snapshot = framed_view().design.snapshot
        self.assertEqual(snapshot["screen_map_layout"], "frames")
        validate_snapshot(snapshot)
        for invalid in (None, "other", True):
            with self.assertRaises(Refusal):
                validate_snapshot(dict(snapshot, screen_map_layout=invalid))
        del snapshot["page_layout"]
        with self.assertRaises(Refusal):
            validate_snapshot(snapshot)

    def test_new_step_uses_saved_order_counts_states_and_real_comparisons(self):
        view = framed_view()
        html = render_html(view)
        self.assertIn('class="step-title">See it working</span>', html)
        step = panel(view)
        for text in ('id="heading-2">See it working</h2>', "The whole app, screen by screen.",
                     "All screens", "Try it yourself", "Press any screen to open it",
                     "<b>1</b> finished", "<b>1</b> being built", "<b>2</b> not built yet",
                     "Bread &amp; rolls", "Design · not built yet", "No design is available."):
            self.assertIn(text, step)
        self.assertNotIn("<details", step)
        self.assertEqual(step.count('popover role="dialog"'), 4)
        self.assertEqual(step.count('popovertargetaction="hide"'), 4)
        self.assertEqual(step.count(">New<"), 1)
        self.assertEqual(step.count(">Design<"), 1)
        offset = 0
        for identifier, state, title in (("menu", "finished", "Finished"), ("orders", "building", "We are here"),
                                         ("kitchen", "unbuilt", "Not built yet"), ("pickup", "unbuilt", "Not built yet")):
            offset = step.index(f'popovertarget="screen-{identifier}"', offset)
            button = step[offset:].split("</button>", 1)[0]
            self.assertIn(f'class="frame-bar {state}"', button)
            self.assertIn(f'<small>{title}</small>', button)
        opened = step.split('id="screen-menu"', 1)[1].split('popovertargetaction="hide"', 1)[0]
        self.assertLess(opened.index("Earlier"), opened.index("Current"))
        self.assertEqual(opened.count("<img "), 2)
        self.assertEqual(opened.count("Real screenshot · taken"), 2)
        self.assertIn("4 March 2026", opened)
        self.assertIn("11 March 2026", opened)

    def test_missing_removed_and_unavailable_design_has_no_badge(self):
        for current, expected in (
            (None, "No design is available."),
            (picture(kind="design", removed="Removed <today>"), "Removed &lt;today&gt;"),
            (dict(picture((1, 2, 3), kind="design"), data=None, unavailable=True),
             "The picture is no longer available."),
        ):
            with self.subTest(expected=expected):
                view = framed_view()
                view.screen_map[2]["current"] = current
                step = panel(view)
                self.assertNotIn(">Design<", step)
                self.assertNotIn("Design · not built yet", step)
                self.assertIn(expected, step)

    def test_app_notice_no_new_badge_and_empty_map(self):
        view = framed_view(app_ran=False)
        for rows in (view.screen_map, []):
            step = panel(replace(view, screen_map=rows))
            self.assertIn("The app could not be run for this meeting.", step)
            self.assertNotIn(">New<", step)
            self.assertEqual("Press any screen" in step, bool(rows))

    def test_try_uses_first_in_progress_then_last_finished_then_no_screenshot(self):
        view = framed_view()
        menu, orders, kitchen, _ = view.screen_map
        for rows, chosen in (([orders, menu], orders), ([menu, dict(orders, state="finished")], orders),
                             ([menu, kitchen], menu), ([kitchen], None)):
            trial = try_panel(replace(view, screen_map=rows))
            self.assertIn("Try it yourself.", trial)
            self.assertIn("In the real meeting, this is the running app in the client's hands.", trial)
            self.assertNotIn("<button", trial)
            if chosen:
                self.assertIn(b64encode(chosen["current"]["data"]).decode("ascii"), trial)
            else:
                self.assertIn("No screenshot is available.", trial)

    def test_arabic_and_unsafe_screen_name(self):
        view = framed_view("ar")
        view.screen_map[0]["name"] = 'خبز <tag> "خاص"'
        step = panel(view)
        for label in ("شاهدوا التطبيق وهو يعمل", "التطبيق كاملًا، شاشةً تلو الأخرى.", "كل الشاشات",
                      "جرّبوه بأنفسكم", "اضغطوا على أي شاشة لفتحها", "وصلنا إلى هنا", "جديدة", "تصميم",
                      "لقطة شاشة فعلية · التُقطت في", "إغلاق", "السابقة", "الحالية", "خبز &lt;tag&gt; &quot;خاص&quot;"):
            self.assertIn(label, step)
        self.assertNotIn("<tag>", step)

    def test_map_colours_follow_checked_roles_including_light_main(self):
        view = framed_view()
        palette, _ = chosen_palette({"main": "#F5C400"})
        for design in (view.design, replace(view.design, **palette)):
            html = render_html(replace(view, design=design))
            for role, base in (("text", "background"), ("quiet", "background"), ("text", "card"),
                               ("quiet", "card"), ("on-main", "main")):
                self.assertGreaterEqual(contrast(design.colors[role], design.colors[base]), 4.5)
                self.assertIn(f"--color-{role}: {design.colors[role]}", html)
