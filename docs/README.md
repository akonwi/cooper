# Cooper docs

Build terminal interfaces in Ard. Cooper provides controls for text, input,
selection, and scrolling. Manage controls directly or use CUI to describe the
interface from application state.

## Start here

1. [Build your first app](./getting-started.md): install Cooper, connect an
   input to a greeting, and run it in your terminal.
2. [Arrange controls and handle input](./building-interfaces.md): extend the
   form into two panes with a live preview and a separate submit action.

## Build an interface

- [Declarative components](./declarative.md): rebuild the form with CUI, then
  add background work or a virtual list when you need one.
- [Commands and keymaps](./keymaps.md): scope a shortcut to a focused control
  or remap a built-in editing action.

## Reference

- [`cooper`](./api-reference.md#cooper): app lifecycle, screen modes, and UI-thread dispatch.
- [`cooper/ui`](./api-reference.md#cooperui): retained controls and layout options.
- [`cooper/cui`](./api-reference.md#coopercui): mounting, component context, and updates.
- [`cooper/keymap`](./api-reference.md#cooperkeymap): commands, layers, and control maps.
