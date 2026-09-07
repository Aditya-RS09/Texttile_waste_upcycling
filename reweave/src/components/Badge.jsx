/* ==========================================================================
   Badge.jsx  —  A SMALL COLOURED PILL
   --------------------------------------------------------------------------
     <Badge>Live</Badge>                 grey
     <Badge tone="ok">Delivered</Badge>  green
     <Badge tone="warn">Pending</Badge>  amber
     <Badge tone="bad">Failed</Badge>    red
     <Badge tone="dark">Grade A</Badge>  black
     <Badge tone="ok" dot>Paid</Badge>   adds a little coloured dot
   ========================================================================== */

export default function Badge({ children, tone = '', dot = false }) {
  const classes = ['badge', tone ? `badge--${tone}` : '', dot ? 'badge--dot' : '']
    .filter(Boolean)
    .join(' ')

  return <span className={classes}>{children}</span>
}
