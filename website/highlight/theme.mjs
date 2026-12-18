// Map Ard's TextMate scopes to the semantic colors used by Mica's docs.
// Mica's CSS tokens resolve against the page's light or dark color scheme.
const roles = {
  'text-muted': ['comment'],
  accent: ['keyword.control', 'keyword.declaration', 'storage.modifier', 'entity.name', 'support.type'],
  'warn-text': ['constant', 'variable.other.member'],
  'success-text': ['string'],
}

export default {
  name: 'mica',
  bg: 'var(--color-surface-raised)',
  fg: 'var(--color-text)',
  settings: Object.entries(roles).map(([role, scope]) => ({
    scope,
    settings: { foreground: `var(--color-${role})` },
  })),
}
