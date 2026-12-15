# Commands and keymaps

`cooper/keymap` lets you define a keyboard action once, bind it where it
applies, and show the current shortcut in your interface. A command can also
run without a key, for example from a menu. Keymaps use Cooper's existing focus
and event routing; they do not make controls focusable or implement Tab traversal.

Use an existing app with a Runtime. If you don't have one yet, follow
[Getting started](./getting-started.md).
Read [About commands and scopes](#about-commands-and-scopes) for dispatch order,
or jump to [Register a scope](#register-a-scope) to run the example. If you
only need to change a built-in editor key, skip command creation and
[remap the control](#remap-controls-without-replacing-their-behavior). Use the
[keymap reference](#keymap-reference) to look up precedence and discovery.

## About commands and scopes

A **command** describes an action, including its ID, title, and availability.
An **invocation** supplies the action's arguments, either as values or as a
function that supplies them when needed. A **binding** pairs an invocation with
a key and a trigger. A **layer** groups bindings and applies them within a
**scope** determined by focus. The Runtime owns registered layers.

### Commands are independent of keys

Consider an editor that can save when the text differs from the last saved
value. The Save command takes the text as an argument. Its `Ctrl+S` binding
looks up the current text when invoked; a menu can invoke the same command
without dispatching a key. After a save, the availability predicate disables
Save until the text changes again. Shortcut discovery checks the predicate
without reading the argument or running the action.

A handler reports whether it handled the invocation, not whether it changed
state. If it declines a key invocation, dispatch can try a later binding or the
control's default. This lets a scoped action handle a key only where it applies.

### Where keymaps run

The Runtime delivers raw listeners first, then applies automatic Ctrl+C exit.
Focused listeners and CUI bubbling come next, followed by keymaps and then
built-in control defaults. On a focused event, `prevent_default()` suppresses
mappings and defaults. `stop_propagation()` skips keymaps but leaves the
focused control's default in place. Disable the app's automatic Ctrl+C exit
policy before binding that press yourself.

## Using keymaps

### Register a scope

In an app set up with [Getting started](./getting-started.md#install-cooper),
save this program as `main.ard`:

```ard
use cooper
use cooper/keymap
use cooper/ui

fn main() {
  let app = cooper::app().expect("open terminal")
  defer app.destroy()
  let runtime = app.context

  let input = ui::input(runtime, placeholder: "Type a note")
  let status = ui::text(runtime, content: "Ctrl+S to keep this note on screen.")
  app.root.add(input)
  app.root.add(status)
  input.focus()

  let save = keymap::command("note.save", "Save note", fn(value: Str) Bool {
    status.set_content("Saved: {value}")
    true
  })
  let keys = keymap::layer(
    [
      keymap::binding(
        keymap::key("s", ctrl: true),
        save.with_lazy(fn() Str {
          input.value()
        }),
      ),
    ],
    scope: keymap::focus(input),
  )
  let remove = keymap::register(runtime, keys)
  defer remove()
  app.run().expect("run note app")
}
```

Run `ard run main.ard`, type `draft`, then press Ctrl+S. The label displays
`Saved: draft`. The note stays on screen; the program does not write a file.
Press Ctrl+C to quit.

`with_lazy` reads the input when the command runs. `keymap::focus(input)` makes
the binding eligible only while the input has focus. To include descendants
of a panel, use `keymap::focus_within(panel)`. See
[Layer lifetime and precedence](#layer-lifetime-and-precedence).

If a binding does not run, check availability and focus before adjusting
priority. If those are correct, check whether a raw handler prevents default
or whether an earlier binding handles the key.

### Remap controls without replacing their behavior

To submit a text area with Ctrl+S while retaining Enter for newlines, start with
its default map. Apply the returned map to your retained `area`, or pass it as
CUI's `key_bindings` property. This excerpt uses `cooper/keymap` and `cooper/ui`:

```ard
let bindings = keymap::rebind(
  ui::default_text_area_bindings(),
  ui::TextAreaAction::submit,
  [keymap::key("s", ctrl: true)],
)
area.set_key_bindings(bindings)
```

Verify that Enter inserts a newline and Ctrl+S invokes `on_submit` with the
current text without editing it. If an application binding consumes Ctrl+S
first, remove or rescope it. A control's map does not take precedence over an
application layer.

### CUI and shortcut discovery

Build help text from active bindings. Use `shortcut.key.label()` for the key
and `shortcut.command.title()` for the action. Check `shortcut.eligible` to
hide shortcuts that aren't available in the current focus scope.

Read `ctx.shortcuts()` from a CUI lifecycle or event context and subscribe with
`ctx.on_keys_change` to refresh the component as mappings change. In an
imperative app, use `keymap::shortcuts(runtime)` and `keymap::on_change`.
If a displayed shortcut stays stale after an imperative edit, call
`keymap::changed(runtime)` on the UI thread. See
[Discovery and notifications](#discovery-and-notifications) for when you must
notify explicitly.

## Keymap reference

See the [keymap API reference](./api-reference.md#cooperkeymap) for signatures.
Register, mutate, and dispose layers on the UI thread. CUI's keymap properties
use the [component lifecycle](./declarative.md#lifecycle-and-resources).

### Command construction and invocation

`command` infers its argument type from the handler; use a struct for several
arguments. `simple_command` takes no argument. Both expose `Command` metadata
and can share a catalog. IDs and titles must be nonempty, and catalog IDs must
be unique within each layer. Invalid declarations are programmer errors.

`with(args)` captures supplied arguments. `with_lazy(provider)` defers reading
arguments until the invocation runs. To read current state, capture a mutable
model; capturing a read-only scalar captures its current value. Both create an
`Invocation` you can use in a binding. `enabled` defaults to true and is tested
before calling a provider or handler, including during direct `invoke`. A
false result means disabled or declined; a true result means handled.

### Layer lifetime and precedence

| Scope | Eligible when |
| --- | --- |
| `application()` | Registered on the Runtime. This is the default for `keymap::layer`. |
| `focus(control)` | An attached, visible target has exact focus. |
| `focus_within(control)` | An attached, visible target or one of its descendants has focus. This is the default for CUI bindings. |

Eligible layers run by descending priority, then specificity (exact focus,
nearest focused ancestor, application), then newest registration. Bindings in
a layer run in declaration order. Keys use `KeyEvent` names such as `return`
and `page_up`, with exact modifier matching. Layer bindings default to `press`;
choose `press_or_repeat` or `release` when needed.

Update a registered layer in place to preserve registration order. Dispatch
snapshots bindings for the current key, but stops using a registration that
has been removed or whose focus route has become invalid. The returned
removal function is idempotent. Destroying the registered scope target removes
its layer; remove and register again to transfer ownership to a different
target. Runtime destruction removes all its registrations. CUI reconciles its
layers in place and removes them at unmount.

### Control action maps

See [Control maps](./api-reference.md#control-maps) for action types and default maps.
`perform(action)` retains the control's validation, callbacks, and selection
behavior. Its return value reports handling, not state change; ScrollBox only
handles a movement it can make, allowing nested scroll fallback.

Use the returned map from `bind`, `unbind`, or `consume`; the original map is
unchanged. `bind` replaces an exact key/trigger pair. `keymap::rebind` replaces
all aliases for an action. Use `unbind` to permit fallback or `consume` to
handle the key without an action. Empty maps disable mapped actions without
disabling ordinary text insertion. Control mappings default to `press_or_repeat`.

### Discovery and notifications

`shortcuts` returns registered bindings and the focused control's effective
map. `commands` also includes catalog entries without bindings. Queries read
current state. Discovery checks availability without executing providers or
handlers.

`shadowed` reports that an earlier eligible mapping covers the entire trigger.
A press-only binding does not wholly shadow press-and-repeat. Shadowing is
advisory: a handler can decline, and a raw listener can prevent dispatch.
Automatic Ctrl+C exit marks the corresponding press bindings ineligible.

Focus and registration changes notify subscribers automatically. Call
`keymap::changed(runtime)` after imperative map changes, layer edits, or a
change in state used by `enabled`. CUI tracks its own declarative maps and
availability on reconciliation. `ctx.bind_keys` and `ctx.on_keys_change`
attach registrations and subscriptions to the component mount; command
execution and keymap notifications invalidate that component.
