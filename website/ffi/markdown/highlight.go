package markdown

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"os/exec"
	"strings"
	"time"

	"github.com/yuin/goldmark/ast"
	"github.com/yuin/goldmark/renderer"
	"github.com/yuin/goldmark/util"
)

// HighlightArd renders the standalone Ard listing on the landing page.
func HighlightArd(source string) (string, error) {
	html, err := highlight([]string{strings.TrimSuffix(source, "\n")})
	if err != nil {
		return "", err
	}
	return html[0], nil
}

func highlight(snippets []string) ([]string, error) {
	input, err := json.Marshal(snippets)
	if err != nil {
		return nil, err
	}
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	cmd := exec.CommandContext(ctx, "bun", "run", "--no-install", "highlight/render.mjs")
	cmd.Stdin = bytes.NewReader(input)
	var stderr bytes.Buffer
	cmd.Stderr = &stderr
	output, err := cmd.Output()
	if ctx.Err() != nil {
		return nil, fmt.Errorf("highlight Ard: %w", ctx.Err())
	}
	if err != nil {
		return nil, fmt.Errorf("highlight Ard with Bun (run bun install --frozen-lockfile): %w: %s", err, strings.TrimSpace(stderr.String()))
	}
	var html []string
	if err := json.Unmarshal(output, &html); err != nil {
		return nil, fmt.Errorf("decode Shiki output: %w", err)
	}
	if len(html) != len(snippets) {
		return nil, fmt.Errorf("Shiki returned %d blocks, expected %d", len(html), len(snippets))
	}
	return html, nil
}

type highlightedFences struct {
	html  map[*ast.FencedCodeBlock]string
	plain renderer.Renderer
}

func (f highlightedFences) RegisterFuncs(reg renderer.NodeRendererFuncRegisterer) {
	reg.Register(ast.KindFencedCodeBlock, f.render)
}

func (f highlightedFences) render(w util.BufWriter, source []byte, node ast.Node, entering bool) (ast.WalkStatus, error) {
	if !entering {
		return ast.WalkContinue, nil
	}
	fence := node.(*ast.FencedCodeBlock)
	html, ok := f.html[fence]
	if ok {
		_, err := w.WriteString(html + "\n")
		return ast.WalkSkipChildren, err
	}
	// Goldmark registers just one renderer per kind; delegate untouched fences.
	return ast.WalkSkipChildren, f.plain.Render(w, source, fence)
}
