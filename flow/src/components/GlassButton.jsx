import { Link } from 'react-router-dom'

export default function GlassButton({
  children,
  variant = 'clear',
  size = 'md',
  block = false,
  as = 'button',
  className = '',
  ...rest                    // onClick, type, disabled, to, ... pass straight through
}) {
  /* ---- 1 + 2: track the cursor and store it in CSS variables ---- */
  function handleMouseMove(e) {
    const box = e.currentTarget.getBoundingClientRect()
    const x = ((e.clientX - box.left) / box.width) * 100   // 0% .. 100%
    const y = ((e.clientY - box.top) / box.height) * 100
    e.currentTarget.style.setProperty('--gx', x + '%')
    e.currentTarget.style.setProperty('--gy', y + '%')
  }

  // when the cursor leaves, park the highlight back at the top-centre
  function handleMouseLeave(e) {
    e.currentTarget.style.setProperty('--gx', '50%')
    e.currentTarget.style.setProperty('--gy', '0%')
  }

  /* ---- build the class list ---- */
  const classes = [
    'glass',                       // the material
    'gbtn',                        // button shape + spring animation
    `gbtn--${variant}`,            // colour variant
    size !== 'md' ? `gbtn--${size}` : '',
    block ? 'gbtn--block' : '',
    className,
  ]
    .filter(Boolean)
    .join(' ')

  const shared = {
    className: classes,
    onMouseMove: handleMouseMove,
    onMouseLeave: handleMouseLeave,
    ...rest,
  }

  // render a router <Link> when asked, otherwise a real <button>
  if (as === 'link') return <Link {...shared}>{children}</Link>
  return <button {...shared}>{children}</button>
}
