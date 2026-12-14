"""The offline frame view for newly numbered layout A build meetings."""

from base64 import b64encode
from functools import partial

from .html_controls import safe
from .meeting_language import translate
from .picture_bytes import PNG_SIGNATURE
from .screen_display import (
    app_notice, empty_screen_text, new_picture, picture_caption, picture_slots,
    screen_counts, state_label,
)


def counts_line(view):
    counts = screen_counts(view)
    counts[-1] = (counts[-1][0], state_label("not built", view.language))
    items = ' <span aria-hidden="true">·</span> '.join(
        f'<span><b>{count}</b> {label.lower()}</span>' for count, label in counts
    )
    hint = translate(view.language, "Press any screen to open it")
    return f'<p class="map-counts">{items} <span class="map-hint">{hint}</span></p>'


def picture_markup(row, picture, language):
    if not picture:
        return f'<span class="map-missing">{empty_screen_text(row, language)}</span>'
    data = picture["data"]
    if data is None:
        notice, _ = picture_caption(row, picture, language)
        return f'<span class="map-missing">{safe(notice)}</span>'
    kind = "png" if data.startswith(PNG_SIGNATURE) else "jpeg"
    description = "Design of {screen}" if picture["kind"] == "design" else "Screenshot of {screen}"
    alt = safe(translate(language, description, screen=row["name"]))
    return f'<img src="data:image/{kind};base64,{b64encode(data).decode("ascii")}" alt="{alt}">'


def caption(row, picture, language):
    if picture["data"] is None:
        return ""
    if picture["kind"] == "design":
        return translate(language, "Design · not built yet")
    _, taken = picture_caption(row, picture, language)
    label = translate(language, "Real screenshot · taken")
    return f'{label} <time datetime="{picture["taken_on"]}">{taken}</time>'


def screen_dialog(row, identifier, name, state, language):
    images = []
    detail = ""
    for position, picture in picture_slots(row):
        image = picture_markup(row, picture, language)
        text = caption(row, picture, language)
        note = f'<small>{text}</small>' if text else ""
        if position:
            images.append(f'<figure><figcaption>{translate(language, position)}</figcaption>'
                          f'{image}{note}</figure>')
        else:
            images.append(image)
            detail = note
    if not images:
        images.append(picture_markup(row, None, language))
    return (
        f'<div id="{identifier}" class="map-dialog" popover role="dialog" aria-labelledby="title-{identifier}">'
        f'<div class="map-open"><div class="map-large">{"".join(images)}</div>'
        f'<div class="map-detail"><span class="map-state">{state}</span>'
        f'<h4 id="title-{identifier}">{name}</h4>{detail}'
        f'<button type="button" tabindex="0" popovertarget="{identifier}" popovertargetaction="hide" autofocus>'
        f'{translate(language, "Close")}</button></div></div></div>'
    )


def screen_frame(view, row):
    language = view.language
    identifier = f'screen-{row["id"]}'
    name = safe(row["name"])
    state = state_label(row["state"], language)
    style = {"finished": "finished", "being built": "building", "not built": "unbuilt"}[row["state"]]
    current = row["current"]
    badge = ""
    if current and current["data"] is not None:
        if style == "unbuilt" and current["kind"] == "design":
            badge = f'<strong class="frame-design">{translate(language, "Design")}</strong>'
        elif new_picture(view, current, "Current"):
            badge = f'<strong class="screen-new">{translate(language, "New")}</strong>'
    return (
        f'<div class="map-item {style}">'
        f'<button type="button" tabindex="0" popovertarget="{identifier}" aria-haspopup="dialog">'
        f'<span class="map-frame">{picture_markup(row, current, language)}{badge}</span>'
        f'<span class="frame-bar {style}"></span><b>{name}</b><small>{state}</small></button>'
        f'{screen_dialog(row, identifier, name, state, language)}</div>'
    )


def try_panel(view):
    label = partial(translate, view.language)
    row = next((item for item in view.screen_map if item["state"] == "being built"), None)
    if row is None:
        row = next((item for item in reversed(view.screen_map) if item["state"] == "finished"), None)
    if row is None:
        image = f'<span class="map-missing">{label("No screenshot is available.")}</span>'
    else:
        image = picture_markup(row, row["current"], view.language)
    explanation = label("In the real meeting, this is the running app in the client's hands.")
    return (
        f'<section class="map-try"><div class="map-large">{image}</div>'
        f'<div><h3>{label("Try it yourself.")}</h3><p>{explanation}</p></div></section>'
    )


def render_frames(view):
    label = partial(translate, view.language)
    headline = f'<h3 class="map-title">{label("The whole app, screen by screen.")}</h3>'
    notice = app_notice(view)
    warning = f'<p class="map-notice">{notice}</p>' if notice else ""
    if not view.screen_map:
        return f'<div class="screen-frames">{headline}{warning}</div>'
    frames = "".join(screen_frame(view, row) for row in view.screen_map)
    # Like the meeting tabs, keep all map controls in WebKit's default Tab order.
    return (
        f'<div class="screen-frames">{headline}'
        f'<div class="map-switch" role="radiogroup" aria-label="{label("Screen map")}">'
        '<label><input type="radio" tabindex="0" name="map-view" value="all" checked>'
        f'<span>{label("All screens")}</span></label>'
        '<label><input type="radio" tabindex="0" name="map-view" value="try">'
        f'<span>{label("Try it yourself")}</span></label>'
        f'</div>{warning}<div class="map-all">{counts_line(view)}<div class="map-row">{frames}</div></div>'
        f'{try_panel(view)}</div>'
    )
