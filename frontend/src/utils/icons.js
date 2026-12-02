export function faviconSources(link) {
  if (!link) return []
  const sources = []
  if (link.icon) sources.push(link.icon)
  try {
    const url = new URL(link.url)
    const encoded = btoa(url.origin)
    sources.push(`https://favicon.png.pub/v1/${encoded}`)
    sources.push(`https://www.google.com/s2/favicons?domain=${encodeURIComponent(url.hostname)}&sz=64`)
    sources.push(`https://icons.duckduckgo.com/ip3/${encodeURIComponent(url.hostname)}.ico`)
  } catch {
    /* invalid URL: nothing else to try */
  }
  return sources
}

export function initialOf(link) {
  const text = (link?.title || '').trim()
  return text ? text.slice(0, 1).toUpperCase() : '?'
}

const GRADIENTS = [
  ['#60a5fa', '#2563eb'],
  ['#34d399', '#059669'],
  ['#fbbf24', '#d97706'],
  ['#f472b6', '#db2777'],
  ['#a78bfa', '#7c3aed'],
  ['#22d3ee', '#0891b2'],
  ['#fb923c', '#ea580c'],
  ['#94a3b8', '#475569'],
]

export function gradientOf(text = '') {
  let hash = 0
  for (let i = 0; i < text.length; i += 1) hash = (hash * 31 + text.charCodeAt(i)) >>> 0
  const pair = GRADIENTS[hash % GRADIENTS.length]
  return `linear-gradient(135deg, ${pair[0]}, ${pair[1]})`
}

const BRAND_ICONS = new Set([
  'fa-html5',
  'fa-css3',
  'fa-css3-alt',
  'fa-js',
  'fa-vuejs',
  'fa-react',
  'fa-angular',
  'fa-node-js',
  'fa-npm',
  'fa-yarn',
  'fa-python',
  'fa-java',
  'fa-php',
  'fa-laravel',
  'fa-golang',
  'fa-rust',
  'fa-github',
  'fa-gitlab',
  'fa-bitbucket',
  'fa-docker',
  'fa-linux',
  'fa-windows',
  'fa-apple',
  'fa-android',
  'fa-chrome',
  'fa-firefox',
  'fa-edge',
  'fa-safari',
  'fa-wordpress',
  'fa-figma',
  'fa-stack-overflow',
  'fa-medium',
  'fa-dev',
  'fa-youtube',
  'fa-twitter',
  'fa-x-twitter',
  'fa-facebook',
  'fa-instagram',
  'fa-tiktok',
  'fa-weixin',
  'fa-weibo',
  'fa-bilibili',
  'fa-telegram',
  'fa-discord',
  'fa-whatsapp',
  'fa-shopify',
])

export function normalizeIcon(icon) {
  if (!icon) return 'fa fa-file'
  const value = String(icon).trim()
  if (value.startsWith('http')) return 'fa fa-image'
  const tokens = value.split(/\s+/).filter(Boolean)
  const names = tokens.filter((token) => token.startsWith('fa-'))
  if (names.some((name) => BRAND_ICONS.has(name))) {
    const rest = names.filter(
      (name) =>
        !['fa-solid', 'fa-regular', 'fa-brands', 'fa-light', 'fa-thin'].includes(name)
    )
    return ['fa-brands', ...rest].join(' ')
  }
  if (tokens.some((token) => ['fa', 'fas', 'fa-solid'].includes(token))) return tokens.join(' ')
  return ['fa', ...tokens].join(' ')
}
