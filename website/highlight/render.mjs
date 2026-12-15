import { createHighlighter } from 'shiki'
import ard from './ard.mjs'
import { ardTheme } from './theme.mjs'

const snippets = await Bun.stdin.json()
const [light, dark] = await Promise.all([ardTheme(false), ardTheme(true)])
const highlighter = await createHighlighter({ themes: [light, dark], langs: ard })

try {
  const html = snippets.map((code) => highlighter.codeToHtml(code, {
    lang: 'ard',
    themes: { light: light.name, dark: dark.name },
    defaultColor: 'light',
    transformers: [{ code(node) { this.addClassToHast(node, 'language-ard') } }],
  }))
  process.stdout.write(JSON.stringify(html))
} finally {
  highlighter.dispose()
}
