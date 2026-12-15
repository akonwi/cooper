# Controls, layout, and focus

Start with the [greeting form](./getting-started.md#make-a-form). Use this guide
to choose controls, arrange them in rows and columns, and direct input to the
right field.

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

A Box stacks its children from top to bottom by default. Set
`flex_direction: ui::FlexDirection::row` in its style to place them side by
side. Nest a column inside a row to build a sidebar beside a main pane.

- Set `width` or `height` with `ui::cells(n)` for a size in terminal columns
  or rows. Use `ui::percent(100.0)` to fill a dimension when the parent gives
  that dimension a size.
- Use `gap` between children and `padding` between the children and the box's
  edges. Both can be specified in terminal cells.
- Set `flex_grow: 1.0` on a pane to let it take spare room along the parent's
  layout direction. Set `flex_shrink: 0.0` on a sidebar when it must keep its
  width; make sure the remaining pane can fit on a narrow terminal.

To try another orientation, change the greeting form's `ui::style` to:

```ard
ui::style(flex_direction: ui::FlexDirection::row, gap: ui::cells(1))
```

The input and greeting now appear side by side. Resize the terminal to check
that both remain usable. If they need their own lines on narrow terminals, keep
the column layout.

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
