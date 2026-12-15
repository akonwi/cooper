# CUI: declarative components

`cooper/cui` is an **experimental, opt-in framework layer**.
It reconciles view descriptions onto Cooper controls; the imperative API
and Cooper's layout, focus, editing, event, and terminal behavior are unchanged.

The larger `ard run cui_tinear.ard` example is a static-data slice of
[tinear](https://github.com/akonwi/tinear): a three-column issue board, local
filtering, and focused detail components with Description/Comments sections.
Run `python3 test_cui_tinear.py` to exercise its keyboard workflow.

## API shape

A component stores ordinary mutable state and the mutable props reference passed
to its constructor, then implements one method:

```ard
use cooper/cui

struct CounterProps {
  label: Str,
}

struct Counter {
  props: &mut CounterProps,
  count: Int,
}

fn counter(props: &mut CounterProps) &mut Counter {
  &mut Counter{props: props, count: 0}
}

impl cui::Component for Counter {
  fn mut render() cui::View {
    cui::box([
      cui::text("{self.props.label}: {self.count}"),
      cui::input("", on_submit: fn(value: Str, ctx: cui::Context) {
        self.count =+ 1
      }),
    ])
  }
}

let view = cui::child(counter, CounterProps{label: "Count"})
let renderer = cui::mount(application, view)
defer renderer.destroy()
```

The central signatures are:

```ard
fn child(create: fn(&mut $P) &mut $C, props: $P, key: Str?) View
fn mount(application: cooper::App, view: View) Renderer
```

Both child types are inferred. Props are ordinary values, not framework wrappers.
The component stores the supplied `&mut Props` pointer so reconciliation can
update it before each render. The constructor runs only when that component
identity mounts. `mount` accepts either a primitive view or a child view as its
root, renders synchronously, and attaches retained controls.

`mount` takes the Runtime and Root from the application. Headless framework
tests can use the lower-level `cooper/cui/renderer::mount(runtime, root, view)`.

Treat props as read-only input. Ard requires `&mut Props` for the shared pointer,
but does not enforce a read-only view of it. Keep state in separate component
fields; copying props during construction creates an initial snapshot rather
than a field that receives subsequent props updates.

There is no compiler-enforced generic bound requiring `$C` to implement
`Component`; Cooper verifies the erased value with a checked cast internally.
The same implementation technique updates typed props and keeps recursive
`View` descriptions opaque. Invalid component/props combinations are programmer
errors.

## Identity and reconciliation

Within one retained parent, a keyed child component is identified by its key,
concrete component type, and props type. An unkeyed child is identified by its
position and those types. Factory function identity is deliberately not part of
identity: two factories returning the same concrete component type for the same
props type retain the existing instance, so the replacement initializer does
not run. Changing the parent creates a new identity.

Components may return components nested in arbitrary child lists. The renderer
automatically owns the expanded component tree; application code does not manage
separate child lifetimes. Keyed moves preserve component state and retained
control identity, including focus, selection, editor cursor, and scrolling.

For a collection, build an ordinary list of views:

```ard
let children = &mut List::new<cui::View>()
for job in self.jobs {
  children.push(cui::child(job_row, JobProps{job: job}, key: job.id))
}
cui::box(children.*)
```

Keys must be unique among siblings. Prefer stable item IDs to indexes when items
can move. A description that is never returned in the committed tree never mounts.

Reconciliation uses the next committed snapshot. Removing and reinserting an
identity before the next coalesced commit does not retire it. Once a removal is
committed, later reinsertion constructs a fresh component with fresh controls.

Hiding is different from removal. A keyed page wrapped in a box with
`display: ui::Display::none` stays mounted: component state, refs, and context
remain live, and queued work still delivers. Showing it again does not rerun
`mounted`. Remove the page from the returned list to close it and cancel its
context. The tinear example uses this distinction for retained issue tabs;
the application stores tab data and an active ID, not component instances.
Describe focus only on the active page. Hidden pages still render on updates;
this is retained identity, not an offscreen-rendering optimization.

Primitive identity uses key and kind, or unkeyed position and kind.

| Constructor | Supported properties |
| --- | --- |
| `text(content, ...)` | String or rich TextContent, style, TextStyle, wrapping, overflow, `on_link`, key |
| `input(value, ...)` | Controlled value, placeholder, style, focused, input/submit/key/mouse callbacks, InputRef, key |
| `box(children, ...)` | Children, style, title, focused, key/mouse callbacks, BoxRef, key |
| `scroll_box(children, ...)` | Children, style, scrollbar options, key/mouse callbacks, ScrollBoxRef, key |
| `text_area(value, ...)` | Controlled multiline value, wrapping, text/placeholder styles, scrollbar options, focus, callbacks, TextAreaRef, key |
| `select_input(options, ...)` / `tab_select(options, ...)` | Selection, configuration, appearance, focus, callbacks, SelectRef, key |
| `image(source, source_id, ...)` | ImageData, style-allocated rectangle, key; the source is replaced only when `source_id` changes |
| `virtual_list(items, ...)` | Stable item keys, row builder, height estimates, overscan, scrollbar options, VirtualListRef, key |

Styles and common values come from `cooper/ui`. A `View` is a description, not a
control handle.

## Updates and effects

Event callbacks mutate ordinary component fields. Cooper schedules one coalesced
root render after managed input, submit, key, or mouse delivery. External UI-thread
work uses:

```ard
renderer.update(fn() {
  model.replace(next)
})

renderer.invalidate()
```

`update` runs work and schedules rendering; `invalidate` only schedules. Both are
UI-thread operations. Dispatch is background-safe and queues a closure onto the
UI thread. Choose its lifetime according to the owner of the state being updated,
not the component that happens to start the worker:

| API | Delivery lifetime | Automatic CUI invalidation |
| --- | --- | --- |
| `app.context.dispatch` | Runtime | None |
| `renderer.dispatch` | Renderer | Entire renderer tree |
| `ctx.dispatch` | Component mount | Owning component subtree |

Use component dispatch for local loading state or results that no longer matter
after that component disappears. Use renderer dispatch for shared application
state that must survive a child unmount. Runtime dispatch is appropriate for work
owned by the Runtime independently of a renderer; it does not schedule CUI
reconciliation by itself.

**A successful dispatch means queued, not guaranteed delivery.** Component
dispatch rejects new posts after unmount and silently skips already-queued work
if the component unmounts before delivery. Renderer dispatch silently skips work
if its renderer is destroyed before delivery. Runtime shutdown discards pending
callbacks, including those from either CUI tier. No tier guarantees that a
completion or cleanup callback will run.

Constructors and `render` must be deterministic and effect-free. Rendering may
describe callbacks but must not subscribe, acquire resources, or mutate renderer
ownership.

Component `ctx.dispatch` callbacks, animation frames, and mounted hooks invalidate
only their owning component's subtree. Ancestors and unrelated siblings are not
rendered or reconciled. Descendants still receive props when their parent renders;
this is component-level scheduling, not property-level dependency tracking.
Repeated invalidations coalesce, and a dirty ancestor covers its dirty descendants.
Queued updates cannot revive an unmounted component.

Renderer `update`, `dispatch`, and `invalidate` remain tree-wide. Control event
callbacks also retain tree-wide invalidation: they may call parent-provided
closures or change shared state. For that same situation inside a local async or
animation callback, call `ctx.invalidate_root()` after changing the shared state:

```ard
let _ = ctx.dispatch(fn() {
  self.props.close()
  ctx.invalidate_root()
})
```

`invalidate_root` is UI-thread-only and does nothing after its component unmounts.
Use it only when readers outside the owning subtree need to update. Layout and
painting still follow Cooper's retained-tree rules; local reconciliation does not
imply constant-time layout for a large tree. Compare both update paths with
`ard run benchmarks/cui_local_update.ard` (dispatch through headless painting,
including component render counts; no network requests).

## Lifecycle and resources

`cui::Lifecycle` is optional:

```ard
impl cui::Lifecycle for Counter {
  fn mut mounted(ctx: cui::Context) {
    // Acquire this component's subscriptions or resources.
  }

  fn mut unmounting(ctx: cui::Context) {
    // Release resources acquired by this component.
  }
}
```

`mounted` runs child-first after controls and refs are attached. It is not a
geometry hook: layout has not necessarily run. Mutations in lifecycle hooks
schedule one follow-up render. On retirement, all callbacks in the retiring
subtree are canceled first; controls and refs are then disposed child-first, and
`unmounting` runs child-first. Root cleanup follows the same rules on explicit
renderer destruction or Runtime teardown; suspension does not unmount it.

The framework owns component children, dispatch lifetimes, animations, and
context subscriptions. Components own their workers and other external resources.
Cleanup functions should remain idempotent.

Release component-owned resources directly in `unmounting`, not by dispatching
from it: its context is already cancelled. Release worker-owned resources in the
worker itself, for example with `defer`. A shared operation guard must remain held
until the operation actually finishes; releasing it on component unmount could
allow another operation to start while the first request is still running.
Neither release should depend on a queued UI completion being delivered.

## Component-scoped Runtime subscriptions

Subscribe directly through the context, usually once in `mounted`:

```ard
fn mut mounted(ctx: cui::Context) {
  let _ = ctx.on_terminal_focus(fn(focus: cooper::TerminalFocus) {
    if focus == cooper::TerminalFocus::lost {
      self.cancel_drag()
    }
  })
}
```

No application-level listener, stored context, or `unmounting` cleanup is needed.
Available methods mirror Runtime: `on_terminal_focus`, `on_selection_change`,
`on_key`, and `on_paste`. Each returns an idempotent removal function if you need
to unsubscribe early. Registration, delivery, queries, and removal are UI-thread
operations; workers must use `ctx.dispatch`.

Callbacks run synchronously with the original Runtime event and automatically
invalidate the owning component's subtree. Key and paste handlers can prevent
defaults or stop propagation immediately. These are **global Runtime listeners**,
not focused-control listeners; prefer a view's `on_key` for ordinary local input.
If a callback changes ancestor/shared state, use `ctx.invalidate_root()`.

Subscriptions are removed before `unmounting`, on renderer destruction, and on
Runtime teardown. Even callbacks already captured in a Runtime delivery snapshot
are suppressed after removal. Hidden components remain mounted and subscribed;
keyed identity retains subscriptions rather than registering them again. A retired
context cannot register a new listener.

Subscriptions report future changes, without replaying the current value. Read
`ctx.terminal_focus()` or `ctx.current_selection()` for a snapshot when needed.
Both return optional values (unknown focus or no selection); retired contexts
return none. Do not register subscriptions from `render()`.

## Simulated asynchronous operations

Lifecycle hooks receive `Context`. All built-in event callbacks receive it as
their final argument: `on_input(value, ctx)`, `on_submit(value, ctx)`,
`on_key(event, ctx)`, `on_mouse(event, ctx)`, and `on_link(event, ctx)`.
`render()` stays context-free.
For example, an event handler can call `self.load(ctx, false)` directly without
storing context or binding a function in `mounted`.

Each component has one context lifetime, whether or not it implements Lifecycle.
Primitive descendants inherit their nearest enclosing component's context;
primitives outside components use the renderer lifetime. Keyed moves retain the
context, while removal retires it. `unmounting(ctx)` receives that same context
after cancellation, so dispatch from cleanup is rejected.

Components start ordinary `ard/async` workers; CUI provides no task runner or
timer abstraction. For example, with an application-defined `fetch_issue`:

```ard
fn mut mounted(ctx: cui::Context) {
  let issue_id = self.props.issue.id
  let dispatch = ctx.dispatch
  async::start(fn() {
    let result = fetch_issue(issue_id)
    let _ = dispatch(fn() {
      self.result = result
      self.loading = false
    })
  })
}
```

Capture request inputs and the dispatch function before starting the worker.
Access mutable component state only inside the dispatched callback. `dispatch`
is background-safe, returns `Void!DispatchError`, and automatically schedules a
subtree render after delivery. A successful return means queued, not guaranteed delivery.
The mount is checked both when posting and when executing: unmount suppresses
already-queued callbacks as well as rejecting new posts. Old handles never become
valid again after reinsertion. Renderer and Runtime destruction also retire them.

### Completion owned by a longer-lived view

When completion must update shared state after the initiating child disappears,
provide a callback through the child's props. The owner binds that callback to
its own dispatch lifetime. For example, these application fragments use a
renderer-owned model and an application-defined `fetch_issue` returning `Str`:

```ard
// Owner: capture this before passing on_complete in the child's props.
let dispatch = renderer.dispatch
let on_complete = fn(result: Str) {
  let _ = dispatch(fn() {
    model.result = result
  })
}
```

```ard
// Child: props includes on_complete: fn(Str).
fn mut mounted(ctx: cui::Context) {
  let issue_id = self.props.issue.id
  let on_complete = self.props.on_complete
  let dispatch = ctx.dispatch
  async::start(fn() {
    let result = fetch_issue(issue_id)
    on_complete(result)
    let _ = dispatch(fn() {
      self.loading = false
    })
  })
}
```

The owner callback queues through the renderer directly, rather than being called
inside the child's dispatch. Thus child unmount suppresses only the local loading
update, not the owner's completion. Mutable owner state is still accessed only
on the UI thread. If the owner can start overlapping requests or dispose the
target record, check the request generation or record validity inside that
owner-dispatched callback before applying the result. The callback still cannot
outlive its renderer or Runtime. For an ancestor-component owner instead, bind
the callback to that ancestor's context and its lifetime.

Calling `ctx.invalidate_root()` cannot extend a callback's lifetime: it changes
which components rerender, not whether the callback is delivered.

### Cancellation and suspension

`ctx.cancellation` is a receiver closed before unmount cleanup. Workers may select
on it to stop waiting, or adapt it to a network client's cancellation mechanism.
Dispatch safety does not require the worker to cooperate, but unmount cannot
forcibly interrupt an arbitrary blocking request. Within a still-mounted component,
use a request counter or explicit cancellation to ignore superseded responses.

Suspension does not unmount a component or stop its workers; wall-clock waits
continue, unlike the removed animation-clock timer API. UI dispatch follows the
Runtime's suspension behavior. Tests can synchronize worker completion with
channels and then call `flush()` without wall-clock sleeps.

The tinear example simulates detail loading (650ms), failure (250ms), retry, and
board refresh (700ms). Press r to refresh/reload, or f in detail to inject a
failure. No network calls occur; the issue data stays static.

## Component-owned animations and dragging

Start a one-shot animation from a lifecycle or event callback:

```ard
let cancel = ctx.animate(
  250,
  fn(frame: animation::Frame) {
    self.offset = animation::lerp_int(40, 0, frame.progress)
  },
  ease: animation::out_quad,
)
```

Import `cooper/animation` for frames, easing, and interpolation. Duration is
positive milliseconds and easing defaults to linear. Frames run on the UI
thread and invalidate their component subtree automatically. `cancel()` is idempotent; retaining it
is optional because completion, component unmount, and renderer destruction
release the animation's callbacks. Starting an animation on a retired context
does nothing. Both `animate` and cancellation are UI-thread-only; workers must
use `ctx.dispatch`. Animation time follows Runtime suspension, unlike a
wall-clock async wait. Hidden components remain mounted and keep animating.

The Tinear confirmation toast demonstrates animation state without a timer loop
or manual unmount cleanup. Each replacement has a new key, so the old toast's
animation and async expiration cannot affect the replacement.

Drag handling uses ordinary `on_mouse` callbacks. Cooper captures left-button
drags to their pressed retained node, sends `drag_end` to the source, and sends
`drop` to the physical destination. CUI preserves that capture across matching
renders. Keep the source attached until release; use refs and screen geometry
when a floating overlay obscures the physical destination. App-specific drag
thresholds, drop eligibility, and data mutation remain component state.

`cui::text` is nonselectable by default so labels do not take pointer capture
away from interactive ancestors. Use `cui::text(..., selectable: true)` for
content that users should be able to select and copy. Its optional
`selection_style` callback patches the text style for selected cells; omission
keeps reverse-video selection. Both properties update during reconciliation.

```ard
cui::text(
  body,
  selectable: true,
  selection_style: fn(style: &mut ui::TextStyle) {
    style.foreground = Maybe::new(theme.foreground)
    style.background = Maybe::new(theme.selection)
    style.reverse = false
  },
)
```

Use `on_link` to handle clicks on linked spans, including app-defined link
values. The handler receives the span's original `link.url` and the owning
component's context. Call `link.prevent_default()` to handle the link in-app;
otherwise Cooper still passes the URL to the runtime opener. Reconciliation
uses the latest handler. Omitting it restores default-only behavior, and
unmounting removes the listener.

```ard
cui::text(
  ui::styled_text([ui::span("server.go:42", link: "kit-file:src/server.go#L42-L50")]),
  on_link: fn(link: &mut ui::LinkEvent, ctx: cui::Context) {
    link.prevent_default()
    open_file(link.url, ctx) // App-defined handler
  },
)
```

## Inputs, refs, and validation

Choose focus according to intent:

| Intent | API | Behavior |
| --- | --- | --- |
| Maintain focus from state | `focused: selected` | Reapplied whenever this subtree is reconciled |
| Focus a newly mounted control once | `autofocus: true` | One attempt after attachment and Runtime startup |
| Move focus once from an event or completion | `ref.focus(ctx)` | One attempt after pending commits, before painting |

`focused: true` retakes focus if the user moved it elsewhere; `focused: false`
blurs that control on reconciliation. **Omitted is not false:** omitting the
property leaves focus unmanaged. In a controlled form, update the selected field
in state when handling Tab or other navigation, then describe each participant's
`focused` value. Imperatively focusing another control will not override a
continuously asserted `focused: true`. Local updates reconcile only the owning
subtree, not all components. Declare at most one true target per active screen.

`box`, `input`, `text_area`, `select_input`, and `tab_select` accept optional
`autofocus` (default false). It belongs to the retained control's mount, not the
parent component's mount, so it works when an async result first introduces a
field. Rerenders and keyed reorders do not repeat it; committed removal followed
by reinsertion creates a new attempt. Changing `autofocus` to true on an existing
control does not request focus. Combining `autofocus: true` with either explicit
`focused` value is a contract violation.

```ard
cui::input(self.title, autofocus: true, on_input: fn(value, ctx) {
  self.title = value
})
```

For an explicit jump, store a ref and request focus from a UI-thread callback:

```ard
// The next render includes the field with ref: self.editor.
self.editing = true
let _ = self.editor.focus(ctx)
```

`InputRef`, `TextAreaRef`, `SelectRef`, `BoxRef`, and `ScrollBoxRef` expose
`focus(ctx)`. The request resolves the ref after pending commits, rather than
reading `ref.current` immediately. It also works for an already-mounted target.
It returns an optional-to-use, idempotent cancellation function. Unmounting the
requesting context or destroying its renderer cancels delivery. Workers must
dispatch to the UI thread before requesting focus.

Both one-shot APIs attempt focus once in the layout phase before painting. A
missing, hidden, removed, or non-focusable target consumes the attempt; requests
do not linger for a future appearance. Call `ref.focus(ctx)` again when a hidden
target becomes visible. Avoid mixing competing controlled and one-shot targets;
a subsequent controlled-focus commit can take focus back.

A box with `focused`, `autofocus: true`, or an `on_key` handler is focusable.
Merely supplying a ref does not make it focusable. Focus also reveals the control
through nested scroll containers after layout. Existing `focused` users need no
migration; replace pending-focus flags and dispatch-based resets with `autofocus`
when their intent is initial focus only.

CUI key callbacks run from the focused view outward through its declared
ancestors, including across component boundaries. Each callback receives its
own component's context. `stop_propagation()` stops ancestor callbacks;
`prevent_default()` separately suppresses the focused control's built-in action
(such as input editing). This is CUI routing, not a change to Cooper's imperative
key dispatch. Mouse events retain Cooper's existing bubbling behavior.

Inputs and TextAreas remain selection-enabled by default, including while they
show placeholders. They are controlled: write accepted `on_input` values into
component state. If a callback leaves the model unchanged, reconciliation
restores the described value. Equal and normalized values avoid unnecessary
setters, preserving cursor and selection state.

`cui::text_area(value, ...)` adds multiline editing with `placeholder`, `wrap`,
`text_style`, `placeholder_style`, `selectable`, `selection_style`, and
`scrollbar_options`. Its selection-style callback has the same patch semantics
and reverse-video default as `cui::text`. Enter inserts a newline by default.
Applications can map a key to `ui::TextAreaAction::submit` and receive the current
value through `on_submit`; submission does not mutate the value.
`text_area_ref()` exposes the retained TextArea for selection, paste listeners,
and other imperative editing APIs.

`cui::select_input(options, ...)` and `cui::tab_select(options, ...)` use ordinary
`ui::SelectOption` values. Their `config` arguments accept `ui::SelectConfig` and
`ui::SelectTabConfig`, respectively; both accept `ui::SelectAppearance`.

```ard
cui::select_input(
  [ui::select_option("Low"), ui::select_option("High")],
  selected_index: self.priority,
  on_change: fn(choice: ui::SelectSelection, ctx: cui::Context) {
    self.priority = Maybe::new(choice.index)
  },
)
```

`selected_index` is controlled: absent/none means no committed selection.
Accept a choice in `on_change` or `on_submit`; leaving the model unchanged
restores its previous selection without firing feedback callbacks. Selection
indexes clamp to the current options, matching retained construction; empty
options clear selection. Highlight is separate: omit `highlighted_index` to
retain keyboard/mouse navigation locally, or provide a valid index to control
it. `on_highlight`, `on_change`, and `on_submit` receive `ui::SelectSelection`
plus the owning component's Context. Submitting an already selected option
still fires `on_submit`.

`select_ref()` serves both Select presentations. Equal option/config values do
not reset an open menu or its navigation during rerenders. Changed configuration
uses the retained control's close/reset behavior. Switching between constructor
kinds remounts the control; keyed reordering within one kind preserves it.
Both new ref types follow the same exclusive ownership and cleanup rules as
InputRef. All three controls accept `focused`, `autofocus`, `on_key`, and `on_mouse`.

Use `cui::input_ref()` for imperative capabilities such as focus. A ref does not
own its control, is populated before lifecycle mounting, and is cleared when the
view retires. It cannot be attached to two expanded inputs simultaneously.

`cui::box_ref()` provides the same lifetime rules for a `box`. A box with an
`on_key` handler is focusable; use `ref.current.map(fn(panel) { panel.focus() })`
after mounting when imperative focus is needed. This lets a component own
keyboard navigation without a dummy input or a global listener. Merely providing
a ref does not make a box focusable. Removing the handler and `focused`
property, with `autofocus` false or omitted, removes focusability.

`cui::scroll_box_ref()` exposes a ScrollBox under the same ownership rules. Use
`ref.current.map(fn(panel) { panel.scroll_by(10) })` to scroll a preview without
moving focus from a list. Reconciliation preserves scroll position; removal
clears the ref and destroys the control. Duplicate and cross-renderer attachment
are rejected before the retained tree is mutated.

Duplicate sibling keys and duplicate refs are validated across the fully expanded
component view before controls or refs are mutated. Violations panic. Exceptions
from application constructors, rendering, or lifecycle hooks are also programmer
errors; Cooper makes no transactional model rollback or recovery promise.

Custom control adapters, fine-grained scheduling, and a framework-managed
background executor are not exposed.

## Virtual lists

`cui::virtual_list` describes a scrolling collection without building every row:

```ard
cui::virtual_list(
  comments,
  item_key: fn(comment: Comment) Str { comment.id.to_str() },
  render_item: fn(comment: Comment) cui::View {
    cui::text(comment.body, selectable: true)
  },
)
```

Give the list a bounded viewport through its parent layout or `styles`. Keys
must be unique across the collection. The builder runs only for mounted rows:
the viewport, overscan, and any offscreen row retaining keyboard focus.

For large lists whose owner rerenders during scrolling, prepare the items when
loading or changing them, and store the `cui::VirtualListSource<Comment>` in
owner state:

```ard
let source = cui::virtual_list_source(comments, item_key: fn(comment: Comment) Str {
  comment.id.to_str()
})
// On each render, pass the retained source and the current row builder.
cui::virtual_list_from(source, render_item: fn(comment: Comment) cui::View {
  cui::text(comment.body, selectable: true)
})
```

`virtual_list_from` accepts the same options as `virtual_list`. It reuses the
mounted key index while the source and sizing settings stay unchanged, and
uses the latest row builder, styles, and callbacks. Prepare a new source when
item values or order change, or when anything used to compute the keys changes.
The source snapshots the list shallowly: it copies the elements, not the data
behind references they contain. Preparing inside every render offers no savings.
For a one-off or small list, `virtual_list` prepares the source for you.

Sizing options are optional and measured in terminal rows:

- `estimated_height`: 6 by default; positive initial height for unmeasured items.
- `overscan`: 12 by default on each side; zero is supported.
- `row_height`: optional positive fixed height, clipping oversized content. Omit
  it for automatically measured, variable-height rows.

Both `cui::virtual_list` and `cui::scroll_box` accept optional
`scrollbar_options: ui::ScrollbarOptions`. This uses the core scrollbar API
unchanged: configure visibility, arrows, scroll step, glyphs, and independent
track/thumb/arrow styles. For example:

```ard
scrollbar_options: ui::scrollbar_options(
  appearance: ui::scrollbar_appearance(
    track_glyph: " ",
    thumb_glyph: "█",
    thumb_style: ui::span_style(foreground: ui::indexed(6), bold: false),
  ),
)
```

Omitting options preserves the core defaults. Updated options apply without
remounting the list; hidden visibility returns the scrollbar gutter to content.
Glyphs must occupy one terminal cell. These options configure the vertical bar.

The list preserves a stable-key scroll anchor as rows are measured, reordered,
inserted, removed, or rewrapped after a width change. Removing the anchor picks
a surviving successor, then predecessor. The scrollbar's total extent is an
estimate until all heights are known; it can change during scrolling.

Pass `ref: cui::virtual_list_ref()` when imperative navigation is needed. Through
`ref.current.map(...)`, the mounted list supports `scroll_to_key(key, alignment)`
with `cui::ScrollAlignment::{start, center, end, nearest}` (default `start`),
`reveal(key)` (nearest), `scroll_by(cells)`, and `focus()`. It also exposes
`visible_range()` (start inclusive, end exclusive), `scroll_top()`,
`total_height()`, and `mounted_count()`. `invalidate_item(key)` discards the
cached height in favor of the estimate and requests measurement when mounted;
it returns whether an active list accepted the key. Mounted rows are measured
automatically when their layout changes.

**Offscreen rows unmount.** Their component contexts and scoped resources retire
normally. Keys preserve identity while mounted, not arbitrary offscreen local
state. Keep durable editing, selection, expansion, and fetched data in the owning
model, keyed by item identity. A focused row stays mounted until focus moves;
this does not mount intervening rows or prevent scrolling away from it.

Nested trees are flattened by application code into the currently expanded
sequence, with indentation rendered inside each row. Virtualization does not
fetch data or prescribe a tree model. The `cui_virtual_comments` example exercises
4,000 already-loaded comments, nested collapse, key jumps, and width-dependent
wrapping without any networking:

```sh
cd examples
ard run cui_virtual_comments.ard
python3 test_cui_virtual_comments.py
```

`cui_hackernews` uses the same list for feeds and expanded comments. Its page
model retains fetched items, selection, and expansion state; scrolling does not
schedule requests. The HTTP/PTY test checks offscreen selection and navigation
back through cached rows. See the [isolated rendering benchmark](cui-virtual-list-benchmark.md)
for latency and peak RSS comparisons without networking.

Source replacement rebuilds the key/height index in O(n); scrolling reuses it.
Offset lookup and height updates use a Fenwick tree in O(log n). Data and cached
height metadata still occupy O(n) memory; only retained row controls are bounded
by the visible working set. The current height-overflow guard targets 64-bit Int.
