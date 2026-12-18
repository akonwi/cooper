# Cooper website

A dope app that exports static HTML for [akonwi.io/cooper](https://akonwi.io/cooper/).
The docs overview and guides come from the repository's [Markdown](../docs/README.md);
edit those files, not generated HTML. [docs.ard](docs.ard) lists the routes in
navigation order. Links between those Markdown pages become relative site URLs;
source, examples, ADRs, and benchmarks stay on GitHub.

Mica 0.14.0 supplies styling and the responsive header from jsDelivr. Shiki
highlights Ard listings before export using Mica's color tokens, which adapt
to light and dark mode. The browser runs only Mica's header module. There is
no production server.

## Preview and check

Use Git, Go 1.27, Bun 1.4.4, and the Ard release specified in [ard.toml](ard.toml).
From `website/`, build the matching dope CLI from its release tag:

```sh
bash scripts/install-dope.sh .tools
export PATH="$PWD/.tools:$PATH"
ard deps fetch
ard deps verify
bun install --frozen-lockfile
dope dev --host 127.0.0.1         # reload after Markdown or snippet edits
```

Run `dope dev` and `dope export` from `website/` so the app can read the guides
and landing snippet. To check the static output:

```sh
dope export                      # replaces website/dist/
python3 -m unittest discover -s scripts -v
python3 -m http.server 4321 --bind 127.0.0.1 --directory dist
```

The tests check all exported pages, links, fragments, and assets at both `/`
and `/cooper/`. Keep directory links relative and end them with a slash so
the exporter and static host resolve them the same way.

## Publish

The existing [Website workflow](../.github/workflows/website.yml) builds and
checks the export on pull requests and on relevant changes to `main`. It
publishes only the checked `website/dist` from `main`, including manual runs.
GitHub Pages uses **GitHub Actions** as its build source.

## Content and captures

- The landing code block reads [snippets/hello.ard](snippets/hello.ard) directly.
  From `snippets/`, run `ard format --check hello.ard` and `ard check hello.ard`.
- From the repository root, update the recording with
  `cp screenshots/dashboard.gif website/public/dashboard.gif`.
- Reduced-motion visitors see `public/dashboard.png`, frame 45 of the recording.
  Regenerate it from the repository root with
  `ffmpeg -i screenshots/dashboard.gif -vf 'select=eq(n\,45)' -frames:v 1 -update 1 website/public/dashboard.png`.
- `public/first-app.png` captures [examples/first_app.ard](../examples/first_app.ard)
  after entering `Ada` and pressing Enter. Update it when the form changes.
- [highlight/ard.mjs](highlight/ard.mjs) is the vendored Ard grammar; see the
  [Ard license](highlight/ard-LICENSE). [highlight/theme.mjs](highlight/theme.mjs)
  maps Ard token scopes to Mica's colors.
