// Package markdown bridges Goldmark's options and AST to the site.
package markdown

import (
	"bytes"
	"net/url"
	"path"
	"strings"

	"github.com/yuin/goldmark/renderer"
	"github.com/yuin/goldmark/renderer/html"

	"github.com/yuin/goldmark"
	"github.com/yuin/goldmark/ast"
	"github.com/yuin/goldmark/extension"
	"github.com/yuin/goldmark/parser"
	"github.com/yuin/goldmark/text"
	"github.com/yuin/goldmark/util"
)

func Render(source, file, siteRoot, repo string, routes map[string]string) (string, error) {
	return render(source, file, siteRoot, repo, routes, highlight)
}

func render(source, file, siteRoot, repo string, routes map[string]string, highlightArd func([]string) ([]string, error)) (string, error) {
	md := goldmark.New(
		goldmark.WithExtensions(extension.GFM),
		goldmark.WithParserOptions(parser.WithAutoHeadingID()),
	)
	input := []byte(source)
	doc := md.Parser().Parse(text.NewReader(input))
	var fences []*ast.FencedCodeBlock
	var snippets []string
	if err := ast.Walk(doc, func(node ast.Node, entering bool) (ast.WalkStatus, error) {
		if entering {
			switch n := node.(type) {
			case *ast.Link:
				n.Destination = destination(n.Destination, file, siteRoot, repo, routes, false)
			case *ast.Image:
				n.Destination = destination(n.Destination, file, siteRoot, repo, routes, true)
			case *ast.FencedCodeBlock:
				if highlightArd != nil && string(n.Language(input)) == "ard" {
					var code strings.Builder
					for i := 0; i < n.Lines().Len(); i++ {
						line := n.Lines().At(i)
						code.Write(line.Value(input))
					}
					fences = append(fences, n)
					snippets = append(snippets, strings.TrimSuffix(code.String(), "\n"))
				}
			}
		}
		return ast.WalkContinue, nil
	}); err != nil {
		return "", err
	}
	if len(fences) > 0 {
		blocks, err := highlightArd(snippets)
		if err != nil {
			return "", err
		}
		highlighted := highlightedFences{
			html:  make(map[*ast.FencedCodeBlock]string, len(fences)),
			plain: renderer.NewRenderer(renderer.WithNodeRenderers(util.Prioritized(html.NewRenderer(), 1000))),
		}
		for i, fence := range fences {
			highlighted.html[fence] = blocks[i]
		}
		md.Renderer().AddOptions(renderer.WithNodeRenderers(util.Prioritized(highlighted, 100)))
	}
	var out bytes.Buffer
	err := md.Renderer().Render(&out, input, doc)
	return out.String(), err
}

func destination(value []byte, file, siteRoot, repo string, routes map[string]string, image bool) []byte {
	u, err := url.Parse(string(util.URLEscape(value, true)))
	if err != nil || u.IsAbs() || u.Host != "" || u.Path == "" || strings.HasPrefix(u.Path, "/") {
		return value
	}
	target := path.Join(path.Dir(file), u.Path)
	if asset, ok := strings.CutPrefix(target, "website/public/"); ok && image {
		u.Path = siteRoot + asset
		return []byte(u.String())
	}
	if route, ok := routes[target]; ok && !image {
		u.Path = siteRoot + strings.TrimPrefix(route, "/")
		return []byte(u.String())
	}
	kind := "blob"
	if strings.HasSuffix(u.Path, "/") || u.Path == "." || u.Path == ".." {
		kind = "tree"
	}
	u.Path = target
	if u.Path == "." {
		u.Path = ""
	}
	if image {
		query := u.Query()
		query.Set("raw", "true")
		u.RawQuery = query.Encode()
	}
	return []byte(repo + "/" + kind + "/main/" + u.String())
}
