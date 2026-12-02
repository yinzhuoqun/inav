const WEEKDAYS = ['星期日', '星期一', '星期二', '星期三', '星期四', '星期五', '星期六']

export function pad(value) {
  return String(value).padStart(2, '0')
}

export function formatClock(date) {
  return `${pad(date.getHours())}:${pad(date.getMinutes())}:${pad(date.getSeconds())}`
}

export function formatDateCn(date) {
  return `${date.getFullYear()} 年 ${date.getMonth() + 1} 月 ${date.getDate()} 日`
}

export function weekdayCn(date) {
  return WEEKDAYS[date.getDay()]
}

export function formatDate(dateLike, withTime = false) {
  if (!dateLike) return '—'
  const date = typeof dateLike === 'string' ? new Date(dateLike) : dateLike
  if (Number.isNaN(date.getTime())) return '—'
  const base = `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
  return withTime ? `${base} ${pad(date.getHours())}:${pad(date.getMinutes())}` : base
}

export function fromNow(dateLike) {
  if (!dateLike) return '—'
  const date = typeof dateLike === 'string' ? new Date(dateLike) : dateLike
  const diff = Date.now() - date.getTime()
  if (Number.isNaN(diff)) return '—'
  const minute = 60 * 1000
  const hour = 60 * minute
  const day = 24 * hour
  if (diff < minute) return '刚刚'
  if (diff < hour) return `${Math.floor(diff / minute)} 分钟前`
  if (diff < day) return `${Math.floor(diff / hour)} 小时前`
  if (diff < 30 * day) return `${Math.floor(diff / day)} 天前`
  return formatDate(date)
}

export function compactNumber(value) {
  const number = Number(value) || 0
  if (number >= 100000000) return `${(number / 100000000).toFixed(1)} 亿`
  if (number >= 10000) return `${(number / 10000).toFixed(1)} 万`
  if (number >= 1000) return number.toLocaleString('zh-CN')
  return String(number)
}

export function hostOf(url) {
  try {
    return new URL(url).host
  } catch {
    return url
  }
}
