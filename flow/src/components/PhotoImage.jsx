import { useState } from 'react'

// A saved replacement has a new URL. Reset failed candidates when that URL changes.
export default function PhotoImage({ src, fallbackSrc, ...props }) {
  return <ImageWithFallback key={JSON.stringify([src, fallbackSrc])} src={src} fallbackSrc={fallbackSrc} {...props} />
}

function ImageWithFallback({ src, fallbackSrc, placeholder = null, ...props }) {
  const [attempt, setAttempt] = useState(0)
  const candidates = [...new Set([src, fallbackSrc].filter(Boolean))]
  const url = candidates[attempt]
  if (!url) return placeholder
  return <img key={url} src={url} decoding="async" onError={() => setAttempt(attempt + 1)} {...props} />
}
