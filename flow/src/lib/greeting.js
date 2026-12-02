// "Good morning" / "Good afternoon" / "Good evening" by the viewer's clock
export default function greeting(now = new Date()) {
  const h = now.getHours()
  return h < 12 ? 'Good morning' : h < 17 ? 'Good afternoon' : 'Good evening'
}

// 22 -> "+22% vs last month", -5 -> "-5% vs last month", null -> undefined (no delta shown)
export function change(percent, suffix = 'vs last month') {
  if (percent == null) return undefined
  return `${percent > 0 ? '+' : ''}${percent}% ${suffix}`
}
