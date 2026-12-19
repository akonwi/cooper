# CUI: declarative components

CUI is Cooper's experimental, opt-in component layer. Use it when you want to
express a terminal interface as a function of application state. CUI reconciles
those descriptions onto retained Cooper controls. The controls still own
layout, focus, editing, and event delivery. You can use Cooper's imperative API
without adopting CUI.

If you haven't opened a Cooper app before, [build a greeting form](./getting-started.md)
first.
Read [About components](#about-components) before writing your first component,
then [build a controlled form](#build-a-controlled-form). To set up and tear
down a resource with a component, [use lifecycle hooks](#use-lifecycle-hooks).
Use the [CUI reference](#cui-reference) to look up lifetime, focus, and update
behavior.

## About components

A **view** describes what to display. It is not a handle to a control. A
**component** holds state and produces a view from that state and its **props**,
the inputs supplied by its parent. A **renderer** owns the live component tree
and applies each committed view to retained controls.

1. An event callback changes component state. For example, a text area reports
   the edited value to `on_input`.
2. The renderer schedules a render. The component describes the text area with
   the value it wants to keep.
3. The renderer matches the description to the mounted control and applies the
   new value. If the callback rejects the edit by leaving state unchanged, the
   renderer restores the previous value.

A **context** belongs to a mount. Use it for work whose results matter only
while that component exists. Component lifecycle hooks and view callbacks
receive a context; `render` does not. Constructors and `render` describe the
view without subscribing, starting workers, or acquiring resources.

## Identity and reconciliation

A component instance survives a commit when its identity matches in the same
retained parent. For a keyed child, identity is the key, concrete component type,
and props type. For an unkeyed child, position replaces the key. Changing the
factory function alone does not create a new instance. Primitive views match by
key and kind, or by position and kind when they have no key.

Use stable item IDs for reorderable siblings. Moving a keyed child within its
parent preserves component state and matching controls, including focus and
editor selection. Reparenting or committing a removal ends that identity.
A removal and reinsertion that occur before the same commit do not retire it.

| If a page should… | Describe it this way | What survives |
| --- | --- | --- |
| Keep its state while another page is active | Leave the keyed page in the tree and give its wrapper `ui::Display::none`. | State, refs, subscriptions, and queued work. Hidden pages can still render on updates. |
| Start fresh when reopened | Remove it from the committed tree. | No component state or context. Store any state that must survive in the owner. |

Describe focus only on the active page. For example, switch tabs by hiding the
inactive page, and close a tab by removing its page from the tree.

## Using CUI

### Build a controlled form

In an app set up with [Getting started](./getting-started.md#install-cooper),
replace `main.ard` with this version of the greeting form:

```ard
use cooper
use cooper/cui
use cooper/ui

struct Props {
  prompt: Str,
}

struct Form {
  props: &mut Props,
  name: Str,
  greeting: Str,
}

fn form(props: &mut Props) &mut Form {
  &mut Form{
    props,
    name: "",
    greeting: "Press Enter to say hello.",
  }
}

impl cui::Component for Form {
  fn mut render() cui::View {
    cui::box(
      [
        cui::input(
          self.name,
          placeholder: self.props.prompt,
          autofocus: true,
          on_input: fn(value: Str, ctx: cui::Context) {
            self.name = value
          },
          on_submit: fn(value: Str, ctx: cui::Context) {
            self.greeting = "Hello, {value}!"
          },
        ),
        cui::text(self.greeting),
      ],
      styles: ui::style(gap: ui::cells(1)),
    )
  }
}

fn main() {
  let app = cooper::app().expect("open terminal")
  defer app.destroy()
  let renderer = cui::mount(app, cui::child(form, Props{prompt: "Type your name"}))
  defer renderer.destroy()
  app.run().expect("run greeting app")
}
```

Run `ard run main.ard`, enter `Ada`, and press Enter. The greeting becomes
`Hello, Ada!`. Press Ctrl+C to quit. `on_input` stores each edit in `self.name`;
if you leave that state unchanged, CUI restores the previously described value.
`on_submit` changes the greeting state, and CUI updates the text control for
you. The renderer is destroyed before the app.

See [Inputs, refs, and validation](#inputs-refs-and-validation) for focus and
selection, or [bind a shortcut](./keymaps.md#register-a-scope) to a form action.

### Load data without blocking input

1. Start work from an event callback or `mounted`. Set the UI to show loading,
   capture the request inputs and `ctx.dispatch`, then start an `ard/async`
   worker. Access mutable component state only on the UI thread.
2. Dispatch the result back to the component. Replace the loading indicator
   with the data or an error and a retry action. If requests can overlap,
   compare the request generation inside the UI callback before applying it.
3. Let the mount own delivery when the result belongs to that screen. Hiding
   the screen leaves it mounted; removing it drops pending delivery. See
   [Lifecycle and resources](#lifecycle-and-resources) for canceling workers.

#### Completion owned by a longer-lived view

If an operation updates shared state after the initiating component has gone,
queue completion through the context of the state owner. For example, bind a
callback to the renderer and pass it through the child's props. The worker
invokes that callback directly; putting it inside the child's `ctx.dispatch`
would drop the shared update when the child unmounts. Check that the destination
record and request are still current after delivery, before applying the result.

### Virtual lists

Use a virtual list when you have more rows than you can afford to mount at once.
The list mounts the viewport, overscan, and any row pinned by keyboard focus.
It does not fetch data. Flatten nested data into the sequence you want to show.

Inside a component's `render`, use a bounded height and supply a stable key
for each item. For example, if `self.messages` is a list of records with
`id: Str` and `body: Str`, the list view can be:

```ard
cui::virtual_list(
  self.messages,
  item_key: fn(message: Message) Str { message.id },
  render_item: fn(message: Message) cui::View { cui::text(message.body) },
  styles: ui::style(height: ui::cells(16)),
)
```

Offscreen rows can unmount. Keep drafts, selection, and expansion state in the
owning model, keyed by item ID, so that they survive a row's removal. If the
owner frequently renders the same large collection, create a `virtual_list_source`
when the data changes and pass it to `virtual_list_from`. See
[Virtual list behavior](#virtual-list-behavior) for sizing and source changes.

## Use lifecycle hooks

Implement `cui::Lifecycle` alongside `cui::Component` on the same type. Keep
`render` for describing the view. In `mounted`, start work or register a
listener once per mount. In `unmounting`, release resources that CUI doesn't
own. Implement both methods, even if one has an empty body.

In the project from [Getting started](./getting-started.md#install-cooper),
save this as `main.ard`. The panel registers an app-wide listener when it opens
and removes the listener when it closes. The count lives outside the panel,
so closing the panel doesn't reset it.

`create_demo` and `create_panel` are functions defined below. Pass them to
`cui::child` without calling them: CUI calls the function with the props when
it creates the component.

```ard
use cooper
use cooper/cui
use cooper/event

struct Counter {
  presses: Int,
}

struct Props {
  app: cooper::App,
  counter: &mut Counter,
}

struct Panel {
  props: &mut Props,
  remove_key_listener: fn(),
}

fn create_panel(props: &mut Props) &mut Panel {
  &mut Panel{props, remove_key_listener: fn() {}}
}

impl cui::Component for Panel {
  fn mut render() cui::View {
    cui::text("Panel open. Press Ctrl+G to count.")
  }
}

impl cui::Lifecycle for Panel {
  fn mut mounted(ctx: cui::Context) {
    self.remove_key_listener = self.props.app.on_key(fn(key: &mut event::KeyEvent) {
      if key.event_type == event::KeyEventType::press and key.matches("g", ctrl: true) {
        key.prevent_default()
        self.props.counter.presses =+ 1
        ctx.invalidate_root()
      }
    })
  }

  fn mut unmounting(ctx: cui::Context) {
    self.remove_key_listener()
  }
}

struct Demo {
  props: &mut Props,
  show_panel: Bool,
}

fn create_demo(props: &mut Props) &mut Demo {
  &mut Demo{props, show_panel: true}
}

impl cui::Component for Demo {
  fn mut render() cui::View {
    let toggle = cui::input(
      "",
      placeholder: "Press Enter to toggle the panel",
      autofocus: true,
      on_submit: fn(value: Str, ctx: cui::Context) {
        self.show_panel = not self.show_panel
      },
    )
    let counter = cui::text("Count: {self.props.counter.presses}")
    if self.show_panel {
      cui::box([toggle, counter, cui::child(create_panel, self.props.*, key: "panel")])
    } else {
      cui::box([toggle, counter, cui::text("Panel closed.")])
    }
  }
}

fn main() {
  let app = cooper::app().expect("open terminal")
  defer app.destroy()
  let renderer = cui::mount(
    app,
    cui::child(create_demo, Props{app, counter: &mut Counter{presses: 0}}),
  )
  defer renderer.destroy()
  app.run().expect("run lifecycle demo")
}
```

1. Run `ard run main.ard`. With the panel open, press Ctrl+G: the count becomes 1.
2. Press Enter to close the panel, then press Ctrl+G. The count stays at 1.
3. Press Enter to reopen it. Press Ctrl+G again: the count becomes 2, because
   only the new panel's listener is registered. Press Ctrl+C to quit.

The app-wide `app.on_key` registration is not tied to the panel, so the panel
stores the remover returned in `mounted` and calls it directly in `unmounting`.
For a component's own Runtime subscriptions, prefer `ctx.on_key` and the other
[context subscription methods](#component-scoped-runtime-subscriptions): CUI
removes them automatically. This example calls `ctx.invalidate_root()` because
the counter is rendered by the parent, outside the panel's subtree.

The parent omits the panel from the next view to unmount it. Hiding it with
`ui::Display::none` would leave the panel and its listener active. See the
[`cui::Lifecycle` reference](./api-reference.md#cuilifecycle) for hook timing.

## CUI reference

### API shape

See the [CUI API reference](./api-reference.md#coopercui) for signatures.

- `cui::child` infers props and component types and calls the constructor when
  the identity mounts. Store the supplied `&mut Props` so the renderer can
  update it before rendering. Treat it as read-only input and keep mutable
  component state in separate fields. A copy of props taken in the constructor
  is only an initial snapshot. The returned value must implement `Component`;
  a bad factory is a programmer error, not a recoverable mount result.
- `cui::mount` renders synchronously and attaches retained controls to the app.
  Its root can be a primitive view or a child component.
- Duplicate sibling keys and duplicate or cross-renderer ref attachments are
  programmer errors. The renderer validates the expanded view before mutating
  controls or refs. It does not promise rollback of model changes made by
  application code that panics in a constructor, render, or lifecycle hook.

### Updates and effects

Managed input, submit, key, and mouse callbacks schedule a root render. For
other UI-thread work, use `renderer.update` to run a closure and schedule a
root render, or `renderer.invalidate` to schedule only. Repeated invalidations
coalesce; a dirty ancestor covers its dirty descendants.

For background work, choose dispatch by the lifetime of the state owner:

| API | Delivery ends at | Automatic invalidation after delivery |
| --- | --- | --- |
| `app.context.dispatch` | Runtime shutdown | None |
| `renderer.dispatch` | Renderer destruction or Runtime shutdown | Renderer tree |
| `ctx.dispatch` | Component unmount, renderer destruction, or Runtime shutdown | Owning component subtree |

Successful dispatch means queued. Teardown can discard previously queued work.
A retired component context rejects new posts, and a new mount does not
reactivate an old context. Build cleanup around the resource owner,
not around delivery of a completion callback.

A subtree render leaves ancestors and unrelated siblings alone. If a local
callback changes shared state read outside its subtree, call
`ctx.invalidate_root()` on the UI thread. It does nothing after unmount and
cannot extend a callback's lifetime. Subtree reconciliation does not bound the
work required to lay out or paint the retained tree.

### Lifecycle and resources

`mounted` runs child-first after controls and refs are attached. Layout might
not have run yet. When the subtree retires, CUI cancels its contexts first,
then disposes the subtree. `unmounting` runs after the component's descendants
retire; its own retained controls and refs are no longer available. The same
rules apply on renderer destruction or Runtime teardown.

Release component-owned resources directly in `unmounting`. Its context is
already canceled, so a cleanup posted to it will not run. Release resources
owned by a worker in that worker, for example with `defer`. Keep any shared
operation guard held until the operation actually finishes.

#### Cancellation and suspension

`ctx.cancellation` closes before unmount cleanup. A worker can select on it or
pass cancellation to a client that supports it. CUI cannot interrupt a blocking
call that ignores cancellation. Suspending the Runtime does not unmount
components or stop workers: wall-clock waits continue, while animation time
follows Runtime suspension.

### Component-scoped Runtime subscriptions

Use the [context subscription methods](./api-reference.md#component-context) from `mounted` or a
UI-thread callback. They observe Runtime-wide events; use a view's `on_key` for
keys routed through the focused view. A subscription observes future events
without replay. Read `terminal_focus()` or `current_selection()` when you need
an initial snapshot; an absent value means unknown focus or no selection, and
retired contexts return none.

Handlers run synchronously with delivery and invalidate the owning subtree.
Key and paste handlers can prevent defaults or stop propagation while handling
the event. The returned removal function is idempotent and UI-thread-only;
CUI also removes subscriptions before `unmounting`. Callbacks already in a
Runtime delivery snapshot are suppressed after removal. Hiding a component
leaves its subscriptions active.

### Component-owned animations and dragging

Call `ctx.animate` on the UI thread from a lifecycle or event callback. Supply a
positive duration in milliseconds; the default easing is linear. Frames
invalidate the owning subtree. Completion or unmount releases the callbacks.
The returned cancellation function is idempotent and UI-thread-only. A retired
context cannot start an animation.

Cooper captures left-button drags to the pressed retained node. The source
receives `drag_end`; the physical destination receives `drop`. Keep the source
attached through release so it can retain capture across matching renders.
Use refs and screen geometry if an overlay covers the physical destination.
Application state decides which drops to accept and what they change.

### Inputs, refs, and validation

| Intent | API | Behavior |
| --- | --- | --- |
| Drive focus from state | `focused` | `true` requests focus on reconciliation; `false` blurs the control. Omit the option to leave focus unmanaged. |
| Focus a new control once | `autofocus: true` | Attempts focus after attachment and Runtime startup. A keyed reorder or setting the flag on an already mounted control does not repeat it. |
| Request a focus jump | `ref.focus(ctx)` | Resolves the ref once after pending commits and before painting. Call on the UI thread. |

Describe at most one controlled focus target per active screen. If you need a
one-shot jump, remove a competing `focused: true` or the next controlled commit
can take focus back. Combining `autofocus: true` with any explicit `focused`
value on the same control is a contract violation. A missing, hidden, or
non-focusable target consumes the one-shot attempt. Request it again after the
target becomes eligible. `ref.focus(ctx)` returns an idempotent cancel function;
unmount of the requester or destruction of its renderer also cancels the request.

Refs borrow retained controls. The renderer populates them before `mounted`
and clears them on retirement. A ref does not make a box focusable. Give the
box an `on_key` handler or a focus option if it handles keyboard navigation.

Text inputs are controlled. Store accepted edits from `on_input`; equal or
normalized values avoid resetting cursor or selection. TextArea inserts a
newline on Enter by default; map a key to `ui::TextAreaAction::submit` if you
want `on_submit` without changing the value. See
[Remap controls](./keymaps.md#remap-controls-without-replacing-their-behavior).

Select and TabSelect keep committed selection separate from highlight. An
absent `selected_index` means no committed selection. Store an accepted
`on_change` or `on_submit` choice in your model; leaving it unchanged restores
the described selection without a feedback callback. Omit `highlighted_index`
to let the control handle navigation. Selected indexes clamp to the options;
empty options clear selection. Submitting the selected option still invokes
`on_submit`. Changing Select to TabSelect remounts the control.

### Text selection and links

`cui::text` is nonselectable by default so labels can leave pointer capture to
interactive ancestors. Set `selectable: true` for copyable content. An optional
`selection_style` callback patches the selected cells' style; leaving it out
keeps reverse video. For an application-defined link, use `on_link` and call
`link.prevent_default()` before handling its URL; otherwise Cooper still passes
it to the Runtime opener. Reconciliation updates the handler, and unmount
removes it.

### Virtual list behavior

A prepared source snapshots list elements shallowly. Prepare a new
source when order, values, or key inputs change. With the same source and
sizing, the mounted list reuses its index and uses the latest row builder.

| Option | Behavior |
| --- | --- |
| `estimated_height` | Positive initial height of an unmeasured row, in terminal rows. Default: 6. |
| `overscan` | Extra terminal rows to build on each side of the viewport. Default: 12; zero is valid. |
| `row_height` | Optional positive fixed height in terminal rows. Oversized content clips. Omit to measure each row. |
| `scrollbar_options` | Uses the core vertical scrollbar options. Updating this value does not remount the list. Hiding the bar returns the gutter to content. Glyphs must occupy one cell. |

The scroll anchor follows a stable item key through measurement, width changes,
and item changes. If the key disappears, the list picks a surviving successor,
then a predecessor. Until all heights are known, the scrollbar extent is an
estimate. A focused offscreen row stays mounted, but intervening rows do not.

Use `virtual_list_ref` for imperative jumps and visibility queries. `reveal`
uses nearest alignment; `visible_range()` includes its start and excludes its
end. `invalidate_item(key)` discards the cached height in favor of the estimate
and reports whether the mounted list accepted the key. Mounted rows are
remeasured when their layout changes.
