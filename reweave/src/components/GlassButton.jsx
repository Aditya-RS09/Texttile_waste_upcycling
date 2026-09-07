/* ==========================================================================
   GlassButton.jsx  —  THE APPLE-STYLE "LIQUID GLASS" BUTTON
   --------------------------------------------------------------------------
   The glass LOOK is 100% CSS (see section 5 of global.css).
   This component adds the one thing CSS cannot do on its own:

        the bright highlight that FOLLOWS YOUR CURSOR.

   How it works:
     1. onMouseMove we measure where the cursor is inside the button
     2. we write that as a percentage into two CSS variables --gx / --gy
     3. the .glass::after rule paints a soft radial highlight at (--gx, --gy)

   That is the whole trick. Everything else is styling.

   USAGE
     <GlassButton>Clear glass</GlassButton>
     <GlassButton variant="primary" size="lg" block>Log in</GlassButton>
     <GlassButton variant="light" onClick={...}>Export</GlassButton>
     <GlassButton as="link" to="/signup">Create account</GlassButton>

   PROPS
     variant : 'primary' | 'clear' | 'light' | 'dark'   (default 'clear')
     size    : 'sm' | 'md' | 'lg'                        (default 'md')
     block   : true -> full width
     as      : 'button' (default) | 'link'  -> renders a react-router <Link>
   ========================================================================== */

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
