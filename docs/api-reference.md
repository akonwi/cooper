# API reference

Look up Cooper's public APIs by package. For a complete first program, see
[Getting started](./getting-started.md).

## Find an API

| Import | Go to |
| --- | --- |
| `cooper` | [Create an app](#cooperapp), [run or start the loop](#app), [configure the screen](#screen-configuration), [attach controls](#root), [dispatch from a worker](#runtimedispatch) |
| `cooper/ui` | [Control constructors](#controls), [input and focus methods](#input-and-focus), [layout options](#uistyle) |
| `cooper/cui` | [Mount a view](#cuimount-and-cuichild), [lifecycle hooks](#cuilifecycle), [component context](#component-context) |
| `cooper/keymap` | [Commands and bindings](#commands-and-bindings), [focus scopes](#focus-scopes), [control maps](#control-maps) |

Create controls with one app's Runtime and attach them to that app's tree.
Keep tree and control mutations on the UI thread. To update the UI from a
worker, [dispatch to the UI thread](#runtimedispatch).

## cooper

### `cooper::app`

```ard
fn app(exit_on_ctrl_c: Bool?, auto_focus: Bool?, use_mouse: Bool?, screen: screen::Config?) App!Error
```

Opens an interactive terminal and returns an `App` with `context` (its
Runtime) and `root` (its permanent container). If setup fails, the call
returns an error instead of an app. Use `defer app.destroy()` after creation.

`exit_on_ctrl_c`, `auto_focus`, and `use_mouse` default to `true`. Disable
`exit_on_ctrl_c` if you want to bind Ctrl+C yourself. `auto_focus` enables
focus on a left click that wasn't prevented. Call `focus()` explicitly to
choose the initial keyboard target. Omit `screen` for the alternate screen.

### `App`

| Method | Contract |
| --- | --- |
| `run() Void!Error` | Runs the event loop and waits for it to stop. Use this for a standalone app. |
| `start() Void!Error` | Waits for terminal startup, then returns while the event loop continues. |
| `wait() Void!Error` | After a successful `start()`, waits for shutdown to finish and reports any error. |
| `destroy()` | Requests shutdown if the loop is running. Use `wait()` after `start()` when you need to wait for cleanup. Repeated calls are safe. |
| `on_key(handler: fn(&mut KeyEvent)) fn()` | Adds an application-wide key listener. Call the returned function to remove it early. |
| `on_paste(handler: fn(&mut PasteEvent)) fn()` | Adds an application-wide paste listener and returns its remover. |
| `theme() Theme`, `on_theme_changed(handler: fn(Theme)) fn()` | Read the current theme or subscribe to changes. |

`KeyEvent.matches("s", ctrl: true)` matches a key and its modifiers. Check
`event_type` when a handler should distinguish a press, repeat, and release.
See [Where keymaps run](./keymaps.md#where-keymaps-run) for propagation and
prevention rules.

### Screen configuration

Import `cooper/screen` to pass `screen: screen::config(...)` to `cooper::app`.
`screen::Mode::alt` uses the alternate screen; `screen::Mode::main` uses the
main screen. For `inline` and `split`, supply a positive `height` in terminal
rows. `alt` and `main` do not accept a height. `clear_on_exit` defaults to false
for `inline` and true for other modes; `alt` requires it to be true.

### `Root`

`root.add(child, index: index)` attaches a control or reorders it at a
zero-based index. Omit `index` to add at the end. `root.remove(child)` detaches
the child and reports whether it was present. It does not destroy the control.
Box and ScrollBox also accept `add` and `remove`.

### `Runtime.dispatch`

`app.context.dispatch(work: fn())` returns `Void!DispatchError`. A successful
call queues work on the UI thread; it does not wait for it. Shutdown can discard
queued work. `DispatchError::stopped` means the queue rejected the callback.
Release worker-owned resources in the worker rather than relying on the UI
callback to release them. Runtime dispatch does not automatically
schedule a CUI render; see [CUI dispatch lifetimes](./declarative.md#updates-and-effects).

## cooper/ui

### Controls

The constructors below take `app.context` first and return retained controls.
Pass `styles: ui::style(...)` to set the layout. Constructor forms show common
arguments; optional styling and input options are covered below.

| Constructor | What it accepts and returns |
| --- | --- |
| `ui::box(ctx, styles: ..., title: ...)` | Returns a Box container. `add` and `remove` manage its children; `set_title` updates its title. |
| `ui::text(ctx, content: ...)` | Returns Text. Pass a string or `ui::styled_text` built from spans. Use `set_content` to replace it. `wrap` defaults to `ui::TextWrap::word`; `overflow` defaults to `ui::TextOverflow::clip`. |
| `ui::input(ctx, value: ..., placeholder: ...)` | Returns a single-line Input; its initial value defaults to an empty string. `min_length` and `max_length` count graphemes. Input shorter than `min_length` does not submit. |
| `ui::text_area(ctx, value: ..., placeholder: ...)` | Returns a multiline TextArea. Enter inserts a newline by default. Bind `ui::TextAreaAction::submit` to emit the value without editing it. |
| `ui::select_input(ctx, options, ...)` | Returns a Select with a menu. Build options with `ui::select_option(label)`. |
| `ui::tab_select(ctx, options, ...)` | Returns a Select presented as tabs. `selected_index` is a zero-based committed choice; `highlighted_index` tracks navigation. |
| `ui::scroll_box(ctx, styles: ...)` | Returns a ScrollBox. Give it a bounded viewport; `scroll_by(delta)` moves vertically by terminal rows and returns whether the position changed. `scroll_by_x(delta)` scrolls horizontally. |
| `ui::divider(ctx, styles: ...)` | Returns a divider that takes one layout row by default. |
| `ui::image(ctx, source, styles: ..., play: ..., matte: ..., width: ..., height: ..., on_error: ...)` | Shows a `ui::ImageSource`: a file path (`Str`), a file's bytes (`ui::encoded_image(bytes)`), decoded pixels (`ui::ImageData`), or a `ui::ImageAnimation`. Paths and bytes are read and decoded in the background; nothing paints until they load, and `on_error` reports one that can't be read or decoded. An animated GIF, PNG, or WebP of more than one frame plays unless `play` is false, which holds its first frame; other images show still. Without a size from `styles`, an image takes its natural size, its pixels in terminal cells, shrunk to fit the space it has and at most `width` by `height` cells. Where the terminal draws no images, cells blend translucent pixels over the background painted behind the image, or over `matte` (default black) where that isn't an RGB color. `set_source` replaces what it shows. |
| Animations | `ui::decode_animation(bytes, matte: ...)` reads an animated GIF's, PNG's, or WebP's size, frame count (`ui::image_frame_count`), delays, and play count from its headers without decoding frames, and is an error for a still PNG or WebP; `ui::image_animation(width, height, frames, matte: ..., loops: ...)` plays an application's own `ui::ImageFrame{rgba, delay}` frames. Their frames are decoded and composited as they play, so memory holds one picture whatever the animation's length; delays of 10 ms or less show for 100 ms, as browsers time animations. Playback runs on the Runtime clock, pauses while the terminal loses focus, and stops on the last frame after its loops (`loops` 0 plays forever). Frames upload to the terminal once and then switch by placement while they fit 64 MiB of RGBA (`ui::image_animation_fits`); larger animations and the cell fallback show a new frame at most every 100 ms. Use `ui::decode_image(bytes)` for a still image's pixels; it decodes an animated GIF or WebP to its first frame and an animated PNG to its default image. |

### Input and focus

Both Input and TextArea expose these methods:

| Method | Contract |
| --- | --- |
| `value() Str` | Reads the current text. |
| `set_value(value: Str)` | Replaces the text. If the normalized value changes, it notifies input listeners. |
| `on_input(handler: fn(Str)) fn()` | Reports edits and programmatic value changes. Returns a function that removes the listener. |
| `on_submit(handler: fn(Str)) fn()` | Reports the value on successful submit and returns a listener remover. Input can consume a submit key without notifying this listener if the value is shorter than `min_length`. |
| `focus() Bool` | Requests keyboard focus. Attach the control before calling it; the return value tells you whether the request succeeded. |
| `is_focused() Bool` | Reports whether the control currently has keyboard focus. |

Select's `on_change` and `on_submit` receive `ui::SelectSelection`, which holds
the choice's `index` and `option`. Use [control maps](#control-maps) to change
editing keys without replacing the control's behavior.

### `ui::style`

`ui::style` returns a `ui::Style`. Pass it to a constructor as `styles:` or
replace a retained control's style with `set_style`. Lengths use `ui::cells(n)`
for terminal cells, `ui::percent(n)` for percentages of the relevant available
size, and `ui::auto()` to let layout determine the size.

| Options | What they control |
| --- | --- |
| `width`, `height`, `min_width`, `min_height`, `max_width`, `max_height` | Preferred sizes and bounds. |
| `flex_direction`, `flex_wrap`, `flex_grow`, `flex_shrink` | Child layout and distribution. Defaults: column, no wrap, grow `0`, shrink `1`. |
| `align_items`, `align_self`, `justify_content` | Alignment within the available space. |
| `gap`, `padding`, `margin` | Space between children, inside the container edge, and outside it. Use `ui::edges` for padding and margin. |
| `display` | `ui::Display::none` hides the control and removes it from layout without destroying it. |

See [Controls, layout, and focus](./building-interfaces.md#arrange-controls-in-rows-and-columns)
for a layout you can resize in a terminal.

## cooper/cui

### `cui::mount` and `cui::child`

```ard
fn mount(application: cooper::App, view: View) Renderer
```

`cui::mount` renders the first view synchronously. Destroy the returned
renderer before the app. `cui::child(create, props, key: ...)` makes a view
from a factory that takes `&mut Props` and returns a mutable component. The
component supplies `fn mut render() cui::View`. Store the supplied props
reference to receive new values; keep editable state in your own fields.

Use `cui::input`, `cui::text_area`, `cui::text`, `cui::box`,
`cui::scroll_box`, and `cui::image` to describe controls. `cui::image` takes
the same sources and options as `ui::image`; it replaces what it shows only
when its `source_id` changes, which defaults to a path's and is required for
bytes, pixels, and animations. Their event handlers receive a
`cui::Context` as the final argument. For a large collection, pass items,
`item_key`, and `render_item` to [`cui::virtual_list`](./declarative.md#virtual-lists).

### `cui::Lifecycle`

An optional trait for a type that implements `cui::Component`. Implement both
hooks. Cooper calls them on the UI thread; neither runs on ordinary rerenders
of a retained component.

| Hook | When it runs |
| --- | --- |
| `fn mut mounted(ctx: cui::Context)` | Once per mount, child-first, after controls and refs are attached. Layout may not have run yet. |
| `fn mut unmounting(ctx: cui::Context)` | Once when that mount is retired, after descendants retire. Its context is canceled and its controls and refs are no longer available. Release resources directly; don't dispatch cleanup through this context. |

See the [runnable lifecycle example](./declarative.md#use-lifecycle-hooks) for
registering a listener and removing it on unmount.

### Component context

| Member | Contract |
| --- | --- |
| `dispatch(work: fn()) Void!DispatchError` | Queues a UI-thread callback scoped to this mount. Unmount can discard queued work. |
| `cancellation` | A `Receiver<Void>` that closes before unmount cleanup. Use it to stop a worker that supports cancellation. |
| `invalidate_root()` | Requests a renderer-wide update from a UI-thread callback when shared state changed. |
| `on_terminal_focus`, `on_selection_change`, `on_key`, `on_paste` | Subscribe to Runtime-wide events for this mount. Each registration returns an early remover. |
| `animate(duration, update, ease: ...)` | Animates on the UI thread for a positive duration in milliseconds. Returns a cancel function. |
| `shortcuts()`, `on_keys_change(handler)` | Read shortcut information and refresh the component when it changes. |

See [Lifecycle and resources](./declarative.md#lifecycle-and-resources) for
when controls and refs are available and when to release resources.

## cooper/keymap

### Commands and bindings

```ard
fn command(id: Str, title: Str, handler: fn($Args) Bool, enabled: (fn() Bool)?, group: Str?) TypedCommand<$Args>
fn binding(key: Key, invocation: Invocation, trigger: Trigger?) Binding
```

| Function | Contract |
| --- | --- |
| `command(id, title, handler, enabled: ..., group: ...)` | Creates a typed command. The handler takes one argument and returns whether it handled the invocation. |
| `simple_command(id, title, handler, enabled: ..., group: ...)` | Creates a command with no argument. The handler is `fn() Bool`. |
| `key(name, shift: ..., ctrl: ..., alt: ..., super: ...)` | Specifies exact modifiers, all false by default. Use names such as `return`, `left`, and `page_up`. |
| `binding(key, invocation, trigger: ...)` | Pairs a key with an invocation. The default trigger is `press`; alternatives are `press_or_repeat` and `release`. |
| `layer(bindings, scope: ..., commands: ..., priority: ..., enabled: ...)` | Creates a layer with application scope and priority `0` by default. |
| `register(runtime, layer)` | Registers the layer on the UI thread. The returned `fn()` removes it. |
| `shortcuts(runtime)`, `commands(runtime)` | Inspect effective shortcuts or the command catalog. Check `eligible` for current availability and treat `shadowed` as advisory. |

Use `with(args)` to supply a value or `with_lazy(provider)` to supply an
argument at invocation time. Use `with()` for a command without arguments.
See [Layer lifetime and precedence](./keymaps.md#layer-lifetime-and-precedence)
for how a key selects a binding.

### Focus scopes

Pass a scope to `keymap::layer` to decide when its bindings can run:

| Scope | When bindings are eligible |
| --- | --- |
| `keymap::application()` | Regardless of which control is focused. This is the default. |
| `keymap::focus(target)` | When `target` has focus. |
| `keymap::focus_within(target)` | When `target` or one of its descendants has focus. |

Scope controls eligibility, not focus movement. See the [scoped shortcut
example](./keymaps.md#register-a-scope) for registering and removing a layer.

### Control maps

Get a default action map with `ui::default_input_bindings()`,
`ui::default_text_area_bindings()`, `ui::default_select_bindings()`,
`ui::default_tab_select_bindings()`, `ui::default_scroll_box_bindings()`, or
`ui::default_scrollbar_bindings()`. Use the matching action type: `InputAction`,
`TextAreaAction`, `SelectAction`, `ScrollBoxAction`, or `ScrollbarAction`.

`keymap::rebind(map, action, keys, trigger: ...)` returns a new map. Apply it
with the retained control's `set_key_bindings`. CUI provides `key_bindings`
on `input`, `text_area`, `select_input`, `tab_select`, and `scroll_box`.
Use the retained Scrollbar setter for standalone scrollbars. See [Remap controls](./keymaps.md#remap-controls-without-replacing-their-behavior)
for a TextArea submit binding.
