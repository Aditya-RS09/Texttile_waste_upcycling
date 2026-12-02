/* ==========================================================================
   format.js  —  HOW NUMBERS, MONEY AND DATES ARE PRINTED (one place)
   --------------------------------------------------------------------------
   The API sends money in rupees (floats) and times as UTC ISO strings.
   It sends `null` when a number isn't known yet (e.g. CO₂ while the
   reference factors are placeholders); every helper here prints "—" for
   null, so a page never shows a made-up 0.
   ========================================================================== */

const whole = new Intl.NumberFormat('en-IN', { maximumFractionDigits: 0 })
const upTo2 = new Intl.NumberFormat('en-IN', { maximumFractionDigits: 2 })
const paise = new Intl.NumberFormat('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })

export const DASH = '—'

// 18400 -> "₹18,400" (Indian grouping: 1,86,000).
// decimals: 1344.5 -> "₹1,344.50" (money shows both paise digits), 5016 -> "₹5,016"
export function rupees(value, { decimals = false } = {}) {
  if (value == null) return DASH
  const exact = decimals && Math.round(value * 100) % 100 !== 0
  return '₹' + (exact ? paise : whole).format(value)
}

// big totals the Indian way: 186000 -> "₹1.86 L", 12500000 -> "₹1.25 Cr"
export function rupeesShort(value) {
  if (value == null) return DASH
  if (value >= 1e7) return `₹${trimZeros(value / 1e7)} Cr`
  if (value >= 1e5) return `₹${trimZeros(value / 1e5)} L`
  return rupees(value)
}

function trimZeros(n) {
  return n.toFixed(2).replace(/\.?0+$/, '')
}

// 12.5 -> "12.5 kg", 1240 -> "1,240 kg"
export function kg(value) {
  if (value == null) return DASH
  return `${upTo2.format(value)} kg`
}

export function number(value) {
  return value == null ? DASH : upTo2.format(value)
}

export function percent(value) {
  return value == null ? DASH : `${value}%`
}

/* The API's datetimes end in "Z" (UTC); plain dates ("2026-08-28") have no
   time. A datetime without a zone is treated as UTC too, never as local time. */
function toDate(value) {
  if (!value) return null
  if (value instanceof Date) return value
  const s = String(value)
  if (/^\d{4}-\d{2}-\d{2}$/.test(s)) return new Date(`${s}T00:00:00`) // a calendar date, shown as-is
  return new Date(/[zZ]|[+-]\d{2}:?\d{2}$/.test(s) ? s : `${s}Z`)
}

// "2026-08-28" -> "28 Aug 2026"
export function date(value) {
  const d = toDate(value)
  if (!d) return DASH
  return d.toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })
}

// -> "28 Aug 2026, 3:30 pm"
export function dateTime(value) {
  const d = toDate(value)
  if (!d) return DASH
  return d.toLocaleString('en-IN', { day: 'numeric', month: 'short', year: 'numeric', hour: 'numeric', minute: '2-digit' })
}

// -> "just now", "5 min ago", "3 h ago", "2 d ago", then the date
export function timeAgo(value, now = Date.now()) {
  const d = toDate(value)
  if (!d) return DASH
  const minutes = Math.round((now - d.getTime()) / 60000)
  if (minutes < 1) return 'just now'
  if (minutes < 60) return `${minutes} min ago`
  const hours = Math.round(minutes / 60)
  if (hours < 24) return `${hours} h ago`
  const days = Math.round(hours / 24)
  if (days < 7) return `${days} d ago`
  return date(d)
}

// minutes:seconds left until a moment (used for the 15-minute payment hold)
export function countdown(until, now = Date.now()) {
  const d = toDate(until)
  if (!d) return null
  const left = Math.max(0, Math.floor((d.getTime() - now) / 1000))
  return { seconds: left, text: `${Math.floor(left / 60)}:${String(left % 60).padStart(2, '0')}` }
}
