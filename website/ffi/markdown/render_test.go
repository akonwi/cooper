package markdown

import (
	"html"
	"regexp"
	"strings"
	"testing"
)

func TestRender(t *testing.T) {
	source := `# Example with ` + "`code`" + `

[Guide](./keymaps.md?from=guide#commands)
[Encoded](./keymaps&#46;md?from=guide&amp;mode=short#commands)
[On this page](#example-with-code)
[Source](../examples/main.ard#L3)
[ADRs](./adrs/)
[Offsite](https://ard.run/)
![Diagram](../screenshots/my%20diagram.png)

~~~ard
<a href="not-a-link.md">
~~~

<script>not rendered</script>
`
	out, err := render(source, "docs/declarative.md", "../../", "https://github.com/akonwi/cooper", map[string]string{
		"docs/keymaps.md": "/docs/keymaps/",
	}, nil)
	if err != nil {
		t.Fatal(err)
	}
	for _, want := range []string{
		`<h1 id="example-with-code">`,
		`href="../../docs/keymaps/?from=guide#commands"`,
		`href="../../docs/keymaps/?from=guide&amp;mode=short#commands"`,
		`href="#example-with-code"`,
		`href="https://github.com/akonwi/cooper/blob/main/examples/main.ard#L3"`,
		`href="https://github.com/akonwi/cooper/tree/main/docs/adrs"`,
		`href="https://ard.run/"`,
		`src="https://github.com/akonwi/cooper/blob/main/screenshots/my%20diagram.png?raw=true"`,
		`class="language-ard">&lt;a href=`,
	} {
		if !strings.Contains(out, want) {
			t.Errorf("expected %q in:\n%s", want, out)
		}
	}
	if strings.Contains(out, "<script>") {
		t.Error("raw HTML should not render")
	}
}

func TestHighlightedFencesEscapeCode(t *testing.T) {
	t.Chdir("../..") // Dope invokes the renderer from the website directory.
	const source = "~~~ard\n// comment\nlet count = 42\nlet markup = \"<aside>&</aside>\"\n~~~\n\n~~~sh\necho '<aside>&</aside>'\n~~~"
	out, err := Render(source, "docs/README.md", "../", "", nil)
	if err != nil {
		t.Fatal(err)
	}
	if strings.Contains(out, "<aside>") || strings.Count(out, `class="shiki mica"`) != 1 || !strings.Contains(out, `class="language-sh"`) {
		t.Fatalf("expected escaped code and Ard-only highlighting:\n%s", out)
	}
	for _, want := range []string{
		`color:var(--color-text-muted)">// comment`,
		`color:var(--color-accent)">let`,
		`color:var(--color-warn-text)">42`,
		`color:var(--color-success-text)">`,
	} {
		if !strings.Contains(out, want) {
			t.Errorf("expected Mica token %q in:\n%s", want, out)
		}
	}
	text := html.UnescapeString(regexp.MustCompile(`<[^>]+>`).ReplaceAllString(out, ""))
	for _, want := range []string{`let markup = "<aside>&</aside>"`, `echo '<aside>&</aside>'`} {
		if !strings.Contains(text, want) {
			t.Errorf("code lost %q in:\n%s", want, out)
		}
	}
}
