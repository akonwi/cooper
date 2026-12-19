# Getting started

Build a terminal form that asks for your name and displays a greeting when you
press Enter. This example uses Cooper's controls directly; you don't need CUI.

## Install Cooper

Install [Ard](https://ard.run) 0.49.1 or later, Go 1.27 or later, and Git. Run the
app in an interactive terminal.

Create a directory for the app and save this file as `ard.toml`:

```toml
name = "hello_cooper"
ard = ">= 0.49.1"
```

From that directory, add Cooper:

```sh
ard add github.com/akonwi/cooper@latest
```

Commit `ard.toml` and `ard.lock` with your app so other checkouts can restore the
same dependency with `ard deps fetch`.

## Make a form

Save this program as `main.ard`:

```ard
use cooper
use cooper/ui

fn main() {
  let app = cooper::app().expect("open terminal")
  defer app.destroy()
  let runtime = app.context

  let form = ui::box(runtime, styles: ui::style(gap: ui::cells(1)))
  let name = ui::input(runtime, placeholder: "Type your name")
  let greeting = ui::text(runtime, content: "Press Enter to say hello.")
  form.add(name)
  form.add(greeting)
  app.root.add(form)
  name.focus()

  let _ = name.on_submit(fn(value: Str) {
    greeting.set_content("Hello, {value}!")
  })
  app.run().expect("run greeting app")
}
```

`cooper::app()` opens the terminal and gives you a Runtime (`app.context`) and
a root container (`app.root`). Create controls with that Runtime and attach
them under the root. Creating a control alone won't display it.

The box stacks its children vertically. It leaves one blank row between the
input and the greeting. Call `name.focus()` after attaching the input so it
receives keystrokes. The submit handler changes the existing text control;
it doesn't rebuild the form.

## Run the app

```sh
ard run main.ard
```

1. Type `Ada`, then press Enter. The message changes to `Hello, Ada!`
2. Press Ctrl+C to quit. `app.run()` returns and the deferred `app.destroy()`
   releases the app's resources.

![Terminal showing Ada in the focused input and Hello, Ada! below it.](../website/public/first-app.png)

If a control isn't visible, check that it's attached to `app.root` or a
container under it. If typing doesn't reach the input, check that you requested
focus after attaching it. If the program can't open the terminal, run it
without redirecting input or output.

Next, [turn this form into a two-pane app](./building-interfaces.md) and use
`on_input` for live updates without changing what Enter does. To look up the
startup or shutdown calls from this example, see the [`App` reference](./api-reference.md#app).
