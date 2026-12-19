# Controls, layout, and focus

Extend the [greeting form](./getting-started.md#make-a-form) into a two-pane
app: type in one pane, see a live preview in the other, and press Enter to
confirm. This guide uses retained controls directly.

## Choose a control

Construct controls through [`cooper/ui`](./api-reference.md#cooperui) and pass them your app's
Runtime, `app.context`. Place controls directly under `app.root` or add them to
a container such as a Box or ScrollBox.

| To display or accept… | Use |
| --- | --- |
| A label, paragraph, or text with styled spans and links | `ui::text` |
| A single-line field with Enter to submit | `ui::input` |
| A multiline editor with Enter to insert a newline | `ui::text_area` |
| One choice from a menu or a row of tabs | `ui::select_input` or `ui::tab_select` |
| Content larger than its viewport | `ui::scroll_box` |
| A group of controls in a row or column | `ui::box` |

Use the [controls reference](./api-reference.md#controls) to look up constructor
options and methods.

## Arrange controls in rows and columns

In the project you set up in [Getting started](./getting-started.md#install-cooper),
replace `main.ard` with this version:

```ard
use cooper
use cooper/ui

fn main() {
  let app = cooper::app().expect("open terminal")
  defer app.destroy()
  let ctx = app.context

  let row = ui::box(
    ctx,
    styles: ui::style(flex_direction: ui::FlexDirection::row, gap: ui::cells(2)),
  )
  let form = ui::box(ctx, styles: ui::style(width: ui::cells(20), flex_shrink: 0.0))
  let name = ui::input(ctx, placeholder: "Type your name")
  let preview = ui::text(ctx, content: "Preview: (empty)")
  let status = ui::text(ctx, content: "Press Enter to confirm.")
  let output = ui::box(ctx, styles: ui::style(flex_grow: 1.0))

  form.add(name)
  output.add(preview)
  output.add(status)
  row.add(form)
  row.add(output)
  app.root.add(row)
  name.focus()

  let _ = name.on_input(fn(value: Str) {
    preview.set_content("Preview: {value}")
  })
  let _ = name.on_submit(fn(value: Str) {
    status.set_content("Confirmed: {value}")
  })
  app.run().expect("run preview app")
}
```

Run `ard run main.ard`. Type `Ada`: the right pane shows `Preview: Ada`, but
still says `Press Enter to confirm.` Press Enter to change the status to
`Confirmed: Ada`. Edit the name again to see that the preview changes without
replacing the confirmed value. Press Ctrl+C to quit.

The outer Box is a row; the inner Boxes stack children vertically by default.
The form stays 20 cells wide because it has a fixed width and `flex_shrink: 0.0`.
The output takes the spare width because it has `flex_grow: 1.0`. Resize the
terminal to see what happens as that space shrinks. If the panes need their own
lines on narrow terminals, switch the outer Box to `ui::FlexDirection::column`
and remove the form's fixed width.

For other layouts, use `ui::percent(100.0)` when the parent gives that dimension
a size. `gap` adds space between siblings; `padding` adds space inside the box.
See [layout options](./api-reference.md#uistyle) for defaults and sizing values.

## Move focus and handle input

Focus directs keyboard input to one control. Call `field.focus()` after adding
the field to the app. When you replace a panel, focus the new panel's first
field after attaching it. If a key doesn't reach a field, check that the field
is attached and visible and that it has focus.

Use `on_input` when you need the value as it changes, for example to filter a
list. Use `on_submit` to act on the value when the user commits it, as the
[greeting form](./getting-started.md#make-a-form) does. With a TextArea, Enter
inserts a newline. [Bind a separate submit key](./keymaps.md#remap-controls-without-replacing-their-behavior)
if the text area needs both actions.

For a form with several fields, keep track of which field the user is editing
and move focus when they navigate. Bind Tab and Shift+Tab to focus the next or
previous field. Use [keymaps](./keymaps.md#register-a-scope)
for shortcuts that should apply only while one panel or its children have focus.

## Scroll long content

Put a ScrollBox in a region with a bounded height, then add the content as
its children. The viewport must have less room than the content for vertical
scrolling to have an effect. If the container grows to fit all its children,
constrain its height or give it space in a bounded parent layout. For a log,
add `ui::text` entries to the ScrollBox; call `scroll_by` to move the viewport
without moving keyboard focus.

If you're building with CUI and the list is too large to mount every row, use a
[virtual list](./declarative.md#virtual-lists).

## Next steps

- [Bind a shortcut](./keymaps.md#register-a-scope) when an action needs its own key.
- [Build a controlled form with CUI](./declarative.md#build-a-controlled-form)
  if you want component state to drive updates instead of setting controls directly.
- [Look up constructors and methods](./api-reference.md#controls).
