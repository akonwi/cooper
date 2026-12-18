import { createHighlighter } from 'shiki'
import ard from './ard.mjs'
import mica from './theme.mjs'

const snippets = await Bun.stdin.json()
const highlighter = await createHighlighter({ themes: [mica], langs: ard })

try {
  const html = snippets.map((code) => highlighter.codeToHtml(code, {
    lang: 'ard',
    theme: mica.name,
    transformers: [{ code(node) { this.addClassToHast(node, 'language-ard') } }],
  }))
  process.stdout.write(JSON.stringify(html))
} finally {
  highlighter.dispose()
}
