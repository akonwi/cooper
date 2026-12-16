# Cooper examples

These applications exercise Cooper's accepted application API.

Every UI example imports the canonical `cooper` and `cooper/ui` entry points and
uses `App.context`, the permanent `App.root`, persistent public controls, and
explicit focus policy. Application-only fixtures import just `cooper`. Focused
imports are added only for specialized APIs such as animation and terminal
progress. Most examples use blocking `run()`; the lifecycle example demonstrates
nonblocking startup.

## First app

[`first_app.ard`](first_app.ard) is the greeting form from [Getting started](../docs/getting-started.md).
Run `ard run first_app.ard`, type a name, and press Enter to update the greeting.
Press Ctrl+C to quit.

## Quickstart

`quickstart.ard` recreates OpenTUI's imperative quickstart with nested styled
Boxes, inherited colors, mutable Text, application key listeners, and the
two-import application and UI surface.

```sh
ard run quickstart.ard
```

Use Left and Right to change the counter, or press Q to quit.

## Terminal screen modes

`screen_modes.ard` runs an editable retained UI in `alt`, `main`, `inline`, or
`split` mode. The default is a four-row split footer. In bounded modes, Ctrl+O
appends plain output and Ctrl+P appends a sample using the terminal's indexed
palette. Ctrl+S suspends for external output and resumes the same controls;
Escape quits. Inline preserves the final UI; the other modes use their default
clear/restore policies.

```sh
COOPER_SCREEN_MODE=split COOPER_SCREEN_HEIGHT=6 ard run screen_modes.ard
python3 test_screen_modes.py
```

The PTY test uses Vaxis's terminal model for cursor, mouse, resize, history,
and palette assertions. A separate protocol peer checks positioning failures and cleanup.
Set `COOPER_SCREEN_CAPTURE_DIR` to an existing directory to export readable SVG
captures of the emulator's text cells. These tests use the pinned Vaxis fork
dependency; no sibling Vaxis checkout is required.

## Declarative jobs

`declarative_jobs.ard` exercises the experimental `cooper/cui` framework.
Row factories receive ordinary typed props; persistent
components own editable notes and expandable details, while keyed reordering
preserves their component state, editor state, and focus.

```sh
ard run declarative_jobs.ard
python3 test_declarative_jobs.py
```

Type a note in Alpha, press F2 to expand details, F3 to reorder, and F4 to
remove/reinsert Beta. Press Ctrl+C to quit. See the
[framework guide](../docs/declarative.md) for identity and lifecycle contracts.

## CUI controls

`cui_controls.ard` is a declarative issue editor using TabSelect, Select, and
TextArea. Tab/Shift+Tab changes focus; arrows navigate choices; Enter commits a
choice or inserts a newline in the editor. F2 rejects edits through controlled
state, F3 reorders keyed fields without replacing them, and F4 clears selection
and text. Ctrl+C quits.

```sh
ard run cui_controls.ard
python3 test_cui_controls.py
```

The PTY test checks popup navigation across rerenders, controlled multiline
editing, keyed reorder, and compact layout. Set `CUI_CAPTURE_DIR` to record ANSI
snapshots.

## CUI Tinear

`cui_tinear.ard` is a static-data adaptation of [tinear](https://github.com/akonwi/tinear).
It uses keyed issue cards, component-owned detail state, and declarative focus.
The Inbox uses a ScrollBoxRef for preview scrolling without changing focus.
Run `ard run cui_tinear.ard` or `python3 test_cui_tinear.py` here.

Use j/k or arrows for cards, h/l for columns, Enter to open/reuse an issue tab,
d/c for Description/Comments, and Escape to close the active issue tab.
Tab/Shift+Tab cycle through Inbox, My Issues, and open issue tabs; `1` opens Inbox
and `2` returns to My Issues.
Click tab labels to switch or their × to close. Closing an inactive tab leaves
the current page alone. Footer hints follow the active page.

`/` focuses the case-sensitive local
title/identifier filter; Enter accepts it, then Enter opens the selected result.
Escape clears the filter. Ctrl+C quits. A 126-column terminal shows all three
columns. Horizontal navigation preserves the row, clamps in shorter columns,
and skips empty columns. Selection scrolls fully into view on both axes; cards
can also be hovered and clicked to open. Column headings show result counts.
Open tabs retain their own section and loading/error state while hidden. Switching
does not cancel work; closing does. Reopening a closed tab starts fresh. The board
retains its filter and selection across tab switches.
Drag a card at least two cells to move it between visible workflow columns.
A floating card follows the grab point, the source remains a placeholder, and
the destination gets a heavy header rule. Releasing in the source column or
outside a column does nothing; Escape or terminal-focus loss cancels the gesture.
Small pointer jitter still counts as a click. Wheel scrolling works over the
ghost, including Shift+wheel for horizontal board scrolling.

A successful drop appends the card to the destination and keeps it selected.
The updated state appears in detail tabs and global search. A confirmation toast
slides in over 250ms using `ctx.animate` and expires after three seconds. The
toast owns its animation and expiration; replacing/unmounting it stops its work.
Moves update this process's static data only; there is no server mutation or
rollback. Run `python3 test_cui_tinear_drag.py` for pointer/animation PTY coverage;
`TINEAR_CAPTURE_DIR` optionally records ANSI snapshots.

This is not a full clone: document search, other issue editing, and session
restoration across process restarts are not implemented.

`?` opens global issue search from any page. Type a case-sensitive title or ID,
use ↑/↓ to select, and Enter or a click to open/reuse its issue tab. Escape
closes the dialog and restores the previous page's focus. Search debounces for
300ms with simulated async work; changing the query clears old results, and
closing the dialog cancels pending work. The dialog blocks background clicks
and tab navigation. Global search is independent of the board's local filter.

Inbox has three static notifications in a 35% list / preview split. Use j/k or
arrows to select, Enter to open the selected issue, Backspace to archive locally,
and r to simulate refresh (archived notices stay archived). Click a row to select
it. h/l scroll the preview one row, Space/Shift+Space page by ten rows. Preview
loads are simulated, cached, and ignore stale responses. Selection resets preview
scrolling; switching tabs preserves the Inbox. Empty Inbox remains navigable.

Detail loading is simulated with a 650ms delay. Press r to reload/retry, f to
simulate a failed request, or Escape while loading to exercise automatic
component cancellation. On the board, r simulates a 700ms refresh while leaving
the static issue data unchanged. Repeated refreshes are single-flight; detail
reloads ignore superseded responses using a request counter. Components use
ordinary `async::start` workers, select on mount cancellation, and deliver state
changes through `ctx.dispatch`. No networking is involved.

## CUI Hacker News

`cui_hackernews.ard` is a read-only client for the official Hacker News Firebase
API. It exercises real HTTP requests, component-owned
async scheduling, keyed lists, nested comments, focus reveal, and scrolling.

Keyboard actions use `cooper/keymap`: page-local focus scopes own selection,
expansion, scrolling, pagination, and retry; the outer scope owns feed switching
and Back. Typed commands carry movement amounts and feed names, and activation
uses `with_lazy` to read the current selected item. The footer discovers eligible
shortcuts, hiding Back in feeds and Open on empty pages. Ctrl+C retains the
Runtime's automatic exit behavior. See the [keymap guide](../docs/keymaps.md).

```sh
ard run cui_hackernews.ard
ard test hackernews
python3 test_cui_hackernews.py
```

Use 1/2/3/4 for Top/New/Ask/Show, j/k or arrows to select, Enter or a click to
open a story or collapse/expand a comment, and Escape to return to the feed.
Space/PageDown and Shift+Space/PageUp scroll ten rows without moving selection,
including within comments taller than the viewport. Ctrl+C quits. Story URLs
are terminal hyperlinks; comment markup is rendered as plain text, preserving
paragraphs, Unicode, and link labels (not inline link destinations).

Opening a story loads its first 30 top-level comments with their bodies visible
and replies collapsed. Expanding a comment loads only its first 30 direct
replies, never its whole subtree. Re-expansion reuses loaded items. Press m for
another 30 stories in the feed, or another 30 direct replies of the selected
expanded comment. Select the story header and press m for more top-level comments.
Press r to retry failures after current requests settle. Six workers per page and a shared
six-connection HTTP transport bound concurrency. Responses have a ten-second
timeout and a 2 MiB size cap. Successful items are cached for this process's
lifetime. Returning from a story retains the feed's selection and scroll;
switching feeds or closing a reader retires that component. The next read uses
the cache, but collapse state resets after closing a reader. Deleted/dead
comments retain their replies. Deep nesting caps visual indentation at 20 cells.

Ard 0.43 has no native HTTP/JSON modules, so those platform operations are
isolated in `hackernews/api.ard`. Workers use `ctx.dispatch`; unmount prevents
late UI updates and follow-on scheduling. **Already-running HTTP requests are
not actively aborted**: they finish or time out. This is not request cancellation.
The client is read-only: no authentication, voting, posting, or persistent cache.

The PTY test runs against a local HTTP fixture, not the public service. It checks
out-of-order completions, retries, cached expansion, deleted/dead comments,
nested replies, stale feed/reader completions, compact layout, and clean exit.
It also checks shortcut availability, exact modifiers, arrow/page-key aliases,
and lazy activation after changing the selected story.
`HN_API_ROOT` overrides the API base URL for fixtures. `HN_CAPTURE_DIR` optionally
records ANSI snapshots. Request-count assertions check that opening, expanding,
and paginating fetch only the requested level; collapsing hides replies but
preserves the parent body. Collapsing does not cancel an already-requested batch.
Feeds and expanded comments use `cui::virtual_list`: only viewport/overscan rows
and the focused row retain controls. The page model keeps cached data, expansion,
and selection independently of mounted rows. Scrollbar dragging can leave the
selection offscreen; keyboard selection reveals it again. The fixture checks
that navigating across the mounted window does not fetch additional items.
Use the [network-free virtualization benchmark](../docs/cui-virtual-list-benchmark.md)
to measure rendering latency and peak RSS separately from fetching.

## CUI following messages

`cui_following_messages.ard` is a simulated messaging feed that inserts a new
variable-height message every four seconds. It demonstrates `sticky_scroll`
at either list edge, automatic unpin/repin after user scrolling, one-shot edge
jumps, programmatic pinning, keyed viewport preservation, short-content
anchoring, resizing, and paused background work.

```sh
ard run cui_following_messages.ard
```

Press `1` to follow and prepend at the top or `2` to follow and append at the
bottom. `P` toggles following, `O` performs a one-shot jump to the opposite edge,
`A` adds a regular message, `L` adds a tall message, `C` resets to one short
message, and Space pauses the feed.
Arrow, Page Up/Down, Home, End, mouse-wheel, and scrollbar input continue to use
the VirtualList defaults. The status line reports following and first/last-item
visibility so each transition is observable.

## CUI virtual comments

`cui_virtual_comments.ard` exercises 4,000 already-loaded comments with variable
heights, nesting, and width-dependent wrapping. It makes no network requests.
Its blank scrollbar track and cyan block thumb demonstrate consumer-provided
`scrollbar_options`; they do not change Cooper's defaults.

```sh
ard run cui_virtual_comments.ard
python3 test_cui_virtual_comments.py
```

Use arrows/PageUp/PageDown to scroll, e to collapse/expand the top visible comment,
g to jump to comment 2000, t to return to the top, and Ctrl+C to quit. The PTY test
covers paging, jumps, rewrapping, and collapse/expansion. `CUI_CAPTURE_DIR` enables
ANSI captures. See the [virtual-list API](../docs/declarative.md#virtual-lists)
for row lifetime, stable keys, defaults, and scrollbar customization.

## Animation

`animation.ard` moves one retained Text control through a Runtime-owned typed
Timeline. It demonstrates easing, integer interpolation, a scheduled midpoint
callback, completion, and automatic return to demand-driven rendering.

```sh
ard run animation.ard
```

The animation starts automatically. Press Ctrl+C to quit after it completes.

## Spring comparisons

![Six spring presets responding to shared targets](../screenshots/spring-lab.gif)

`spring_lab.ard` compares six presets on a shared horizontal scale in an
80×24 or larger terminal:

| Preset | Angular frequency (rad/s) | Damping ratio |
| --- | --- | --- |
| Bouncy | 8 | 0.35 |
| Balanced | 8 | 0.7 |
| Critical | 8 | 1 |
| Heavy | 8 | 2 |
| Slow | 4 | 0.7 |
| Fast | 16 | 0.7 |

Each lane shows a whole-cell marker, a colored fill bar with eighth-cell
resolution, a target guide, current position/velocity, and active elapsed time.
The first four lanes isolate damping; Slow and Fast vary the frequency of
Balanced. All use the same settling tolerances. `SETTLED` holds the final time
so the different settling times remain comparable. Bars clamp to their track
only for display; spring values retain their overshoot.

```sh
ard run spring_lab.ard
```

In the lab, Left/Right send every lane to the same left/right target, C chooses
the center, and Space freezes/resumes all lanes. Changing the target also
resumes playback and resets each lane's elapsed counter without resetting its
position or velocity. Press Ctrl+C to quit. Run `python3 test_animation.py` for
PTY checks of the spring lab and the timeline examples.

The GIF is recorded with [VHS v0.11.0](https://github.com/charmbracelet/vhs)
using [`screenshots/spring-lab.tape`](../screenshots/spring-lab.tape), then
optimized with gifsicle. With VHS, ttyd, ffmpeg, gifsicle, and DejaVu Sans Mono
installed, regenerate it from the repository root:

```sh
(cd examples && ard build --out ../ard-out/spring_lab spring_lab.ard)
vhs screenshots/spring-lab.tape
gifsicle -O3 --colors 64 --batch screenshots/spring-lab.gif
```

## Layout playground

`layout_playground.ard` keeps four colored cards mounted while seven keyboard-
selectable presets replace their complete Styles. It demonstrates horizontal and
vertical flow, wrapping, grow and shrink, alignment, space distribution,
row reversal, absolute positioning, clipping, z-index, and automatic reflow when
the terminal is resized.

```sh
ard run layout_playground.ard
```

Press 1–7 to choose a preset, Space to advance, or Q to quit.

## Text gallery

`text_gallery.ard` is a selectable specimen sheet for rich spans, terminal text
attributes, foreground and background colors, Unicode graphemes, links, wrapping,
and overflow. Three retained Text controls render the same replaceable sample
with word, character, and no wrapping.

```sh
ard run text_gallery.ard
```

Press 1–3 to choose text samples, Space to advance, E to toggle clipping and
ellipsis, C to clear the selection, or Q to quit. Drag or double-click text to
inspect the logical selection; link activation is intercepted by the gallery.

## Image prototype

`image.ard` renders a static pixel-art landscape using native Kitty graphics
when available, or half-block cells otherwise. Use Up/Down to scroll, P to cover it with a popup, S to suspend/resume,
and Q to quit. Resize the terminal to exercise contain fitting and clipping.

```sh
ard run image.ard
# To supply a PNG/JPEG/WebP instead of the generated fixture:
ard build image.ard --out ../ard-out/image
../ard-out/image /path/to/photo.png
python3 test_image.py
python3 test_native_image.py
```

The provisional API separates source data from retained controls:

```ard
let source = ui::decode_image(encoded_bytes, matte: ui::rgb(20, 29, 46))
  .expect("decode PNG/JPEG/WebP")
let picture = ui::image(application.context, source, styles: ui::style(
  width: ui::cells(40),
  height: ui::cells(15),
))
application.root.add(picture)
```

`ui::image_data(width, height, pixels)` accepts row-major RGB `ui::Color` values
for generated content. The resource constructor and the control's constructor
and `set_source` snapshot their inputs. `set_style` changes layout without
replacing the node; detach preserves its source, while idempotent destruction
releases the node's copy. No separate resource disposal is required.

This prototype uses centered contain fitting inside border/padding insets.
On Kitty-compatible terminals such as Ghostty, it uploads original-resolution
pixels with alpha and lets the terminal scale them using reported cell pixel
dimensions. Ard computes clipping and excludes cells covered by later paint,
including popups. Crops round outward to whole source pixels, so split placements
can have small sampling seams. Uploads are reused until replacement, removal,
or terminal refresh; suspend/resume recreates terminal resources.

Other terminals and headless tests use `▀` with independent top/bottom RGB
colors, nearest-neighbor sampling, and a 1:2 cell aspect ratio. Images may scale
up or down. There is no intrinsic layout size: allocate both axes using ordinary
cell, percentage, or flex styles. Cell rounding limits accuracy at small sizes.

PNG/JPEG/WebP decoding is synchronous, with at most 64 MiB encoded input and 4096
pixels per axis. Decode failures return `Result`; malformed raw dimensions,
pixel counts, or non-RGB colors are programmer errors. PNG/WebP alpha is preserved
for native rendering and flattened in sRGB onto the supplied matte (black by
default) for cell fallback. File/network acquisition
and dispatch remain application responsibilities. EXIF orientation, animation,
color-profile conversion, and `cover`/`fill` modes are not implemented.

Native rendering uses Cooper's pinned [`github.com/akonwi/vaxis`](https://github.com/akonwi/vaxis)
fork, which adds exact cropped placements without moving Cooper's layout or
stacking behavior into Go. Applications do not need a Vaxis `replace` directive.
The backend extension is proposed in [upstream PR #51](https://github.com/rockorager/vaxis/pull/51).
Uploads use inline protocol data rather than
terminal-local files, making the transport suitable for SSH; a real SSH session
has not been tested. Sixel and tmux passthrough are not implemented.

## Operations dashboard

`dashboard.ard` is a live synthetic operations console built entirely from
persistent Box, Text, and ScrollBox controls. A cancellation-aware background
fiber posts periodic metric, sparkline, status, and bounded event-stream updates
through `Runtime.dispatch`. A retained theme picker switches between the live
terminal theme and derived dark or light presets. Its semantic colors start with
`application.theme()`; `application.on_theme_changed(...)` keeps the terminal
choice current when the host theme changes. The log follows new rows until the
operator scrolls or disables follow mode.

```sh
ard run dashboard.ard
```

Use the picker at the top (mouse or focus navigation) to choose Terminal, Dark,
or Light. Press Space to pause, F to toggle log following, A to insert a manual
alert, C to clear the event stream, or Q to quit. Arrow and paging keys scroll
the focused log; End restores follow mode.

## Stacking contexts

`stacking.ard` adapts OpenTUI's nested z-index and relative-positioning demos.
Three overlapping parent groups each own a shadow, panel, and `z=99` child badge;
the badge cannot escape its parent's sibling stacking order. Raising or moving a
parent updates the complete retained subtree, including paint and hit-test order.

```sh
ard run stacking.ard
```

Press 1–3 or Space to raise a layer, use arrows or H/J/K/L to move it, A to
toggle dispatched autoplay, R to reset the scene, or Q to quit. Exposed card
edges can also be clicked to raise their complete group.

## Input lab

`input_lab.ard` presents four retained single-line Inputs for minimum/maximum
lengths, app-owned email shape validation, Unicode grapheme limits, custom
selection styling, and editing with global selection disabled. Live diagnostics
separate input, change, submit, rejected submit, selection, and terminal paste
activity. The scrolling field panel reveals focused controls in compact windows.

```sh
ard run input_lab.ard
```

Press Tab or Shift+Tab to traverse, Return to submit, or Escape to clear the
selection. Mouse presses place the cursor and drags select text. Terminal paste
is normalized and still respects maximum length. Clipboard access remains a
separate App service rather than an Input command; multiline forms use the
separate retained TextArea control. Password Inputs remain unsupported. Press
Ctrl+C to quit.

## Mouse interaction demo

`event_inspector.ard` closely adapts OpenTUI's `mouse-interaction-demo.ts` with
Cooper's retained public controls. Four overlapping colored boxes can be raised,
dragged, scrolled, and dropped onto each other. Pointer movement leaves cyan
trail markers, captured drags leave orange markers, and empty-cell clicks toggle
a pink activation layer. The fourth box deliberately clips an oversized child.

```sh
ard run event_inspector.ard
```

Move and drag the pointer around the stage, click empty cells, or scroll over a
box. Press C to clear trail/activation markers, R to restore card positions, or
Ctrl+C to quit. Cooper uses opaque terminal colors and retained Text markers in
place of OpenTUI's alpha-blended framebuffer, fading trails, and timeline bounce,
but preserves the demo's primary interactive behaviors and visual organization.

## Interactive links

`links.ard` closely adapts OpenTUI's `link-demo.ts`: the same absolute header and
three colored project, documentation, and connection cards contain styled OSC 8
links. Cooper's destinations replace OpenTUI's, and opaque colors replace alpha
compositing. The header reports Cooper link activation directly.

```sh
ard run links.ard
```

With drag mode off, plain-click a link to open it with the host handler. Press D
to enable card dragging; cards preserve the pointer offset, clamp to terminal
bounds, and rise above siblings. Plain link activation is suppressed while drag
mode is on so grabbing linked text cannot launch a browser accidentally. Press D
again to restore link activation, or Ctrl+C to quit.

## Focus restore demo

`terminal_focus.ard` closely adapts OpenTUI's `focus-restore-demo.ts`. Its live
terminal-state panel tracks focus state, pointer coordinates, focus-in/out
counts, timestamps, and the first mouse event after each focus return. A bounded,
followed event log keeps the latest 20 focus and tracking-resume observations.

```sh
ard run terminal_focus.ard
```

Move the pointer, alt-tab away and back, then move it again. A `MOUSE RESUMED`
entry confirms the observable outcome without reaching through Cooper's public
API to count private backend mode-restoration calls. Terminals without DEC focus
reporting leave the state `UNKNOWN`. Press Ctrl+C to quit.

## Widget lab

`widgets.ard` combines Cooper's built-in Select and TabSelect controls with a
close app-local adaptation of OpenTUI's `slider-demo.ts`. F1 presents a
12-option horizontally scrolling TabSelect with separate highlight and
selection state. F2 presents a compact 20-option Select whose anchored menu has
descriptions, fast scrolling, wrapping, mouse activation, and an indicator. F3 presents three
horizontal and four vertical sliders with different ranges, dimensions, mouse
dragging, keyboard adjustment, reset, and two animated specimens.

```sh
ard run widgets.ard
```

Use F1–F3 or click the header controls to switch pages. Each page lists its own
keys; slider numbers 1–7 focus individual sliders. The choice-control pages
validate compact Select menu and TabSelect behavior.
Cooper uses Unicode block cells in place of OpenTUI's sub-cell slider renderer.
Press Ctrl+C to quit.

## Filesystem explorer

`explorer.ard` asynchronously reads the current working directory and creates
persistent public Box and Text controls through UI dispatch. Tab focuses the
first row, Enter and mouse presses activate rows, and the listing ScrollBox
handles wheel input.

```sh
ard run explorer.ard
```

## Test fixtures

Focused lifecycle and regression programs live in [`fixtures/`](./fixtures/)
rather than the public gallery. They preserve targeted ScrollBox, asynchronous
cancellation, application lifecycle, terminal focus, and end-to-end interaction
coverage without presenting overlapping showcase applications.

## PTY smoke tests

The harness builds generated executables in the repository-level `ard-out/`
directory.

```sh
python3 test_animation.py
python3 test_layout_playground.py
python3 test_text_gallery.py
python3 test_image.py
python3 test_dashboard.py
python3 test_stacking.py
python3 test_input_lab.py
python3 test_text_area.py
python3 test_event_inspector.py
python3 test_links.py
python3 test_terminal_focus.py
python3 test_widgets.py
python3 test_clipboard.py
python3 test_notification.py
python3 test_scroll_form.py
python3 test_horizontal_scroll.py
python3 test_select.py
python3 test_async.py
python3 test_lifecycle.py
python3 test_explorer.py
python3 test_interaction.py
```

The tests cover terminal startup/restoration, demand-driven animation frames,
retained layout reconfiguration,
rich text, wrapping, overflow, links, selection, live dispatched metrics,
bounded follow-mode logs, nested stacking and hit order, Input validation and
commit callbacks, multiline TextArea editing and paste, draggable z-index objects, pointer trails,
activated cells, drag/drop routing, interactive links, link-safe drag mode,
terminal focus transitions, post-focus mouse resumption, built-in Select menu
and TabSelect behavior, app-local sliders, OSC 52 clipboard requests and responses,
terminal-mediated desktop notification output, Ghostty terminal progress states,
overflow clipping, editing,
explicit focus policy, mouse input, two-axis scrolling and
scrollbar dragging, resize, App
cancellation, asynchronous UI dispatch, nonblocking startup,
suspension/resume, filesystem rows, drag capture/drop ordering, hover
reconciliation, terminal focus, text and editable selection, and clean exit.
