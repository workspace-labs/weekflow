# 039. Freeze the build screen map with the meeting

## Context

Clients need to see the whole app in order, open a screen or compare pictures, and switch to a reminder to try the running app. The meeting must keep its current step and decisions even with scripts disabled.

## Decision

Supersede [020](020-enlarge-screens-with-native-disclosure.md) only for newly numbered layout A build meetings. Save `screen_map_layout: "frames"` in their design snapshot. A draft refresh preserves the original choice, including absence. Follow [037](037-freeze-page-layout-and-owner-colours.md) when loading a saved week. Docs meetings never use this setting.

Use native radio controls and CSS for the switch. Use a button and an automatic HTML popover for each screen. Give the controls an explicit `tabindex="0"` so WebKit includes them when tabbing from the step heading. The browser handles Enter, Escape, Close and keyboard focus without a script or a second fragment.

Open comparisons label each saved slot and keep the pictures' proportions. Try it yourself shows the first screen being built, otherwise the last finished screen. Use the existing missing-picture text when there is no matching picture.

## Consequences

The new view requires a browser with HTML popovers and CSS `:has()`. Offline pages can be larger because the same checked picture appears in its frame, in the open view and sometimes in Try it yourself. These are embedded views of the same saved files. Picture checks and removal still apply to every slot.

The new marker selects HTML only. Exclude it from the shared meeting fingerprint to preserve the existing answer and PDF receipts, including for custom designs and Arabic. Verification still compares the entire HTML to the selected renderer. Pages without the marker keep their previous HTML, styling and disclosure controls. No records need migration.
