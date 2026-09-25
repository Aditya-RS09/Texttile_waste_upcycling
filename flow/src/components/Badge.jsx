export default function Badge({ children, tone = '', dot = false }) {
  const classes = ['badge', tone ? `badge--${tone}` : '', dot ? 'badge--dot' : '']
    .filter(Boolean)
    .join(' ')

  return <span className={classes}>{children}</span>
}
