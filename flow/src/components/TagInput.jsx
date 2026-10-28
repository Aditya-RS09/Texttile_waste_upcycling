import { useState } from 'react'

/* ==========================================================================
   TagInput.jsx  —  A LIST OF SHORT WORDS AS REMOVABLE CHIPS
   --------------------------------------------------------------------------
   Used for tags, "good for", "best buyers" and a buyer's interests.
   Enter or a comma adds what's typed; Backspace in an empty box removes the
   last chip; × removes one. Values are kept lower-case and unique, the same
   way the API cleans them (schemas/listing.py _clean_tags).
   ========================================================================== */
export default function TagInput({ id, value = [], onChange, max = 12, placeholder = 'Type and press Enter', invalid = false, describedBy }) {
  const [text, setText] = useState('')

  function add(raw) {
    const word = raw.trim().toLowerCase().slice(0, 40)
    if (!word || value.includes(word) || value.length >= max) return
    onChange([...value, word])
  }

  function handleKeyDown(e) {
    if (e.key === 'Enter' || e.key === ',') {
      e.preventDefault() // Enter must not submit the whole form
      add(text)
      setText('')
    } else if (e.key === 'Backspace' && !text && value.length) {
      onChange(value.slice(0, -1))
    }
  }

  return (
    <div className={'tags-input' + (invalid ? ' input--error' : '')}>
      {value.map((tag) => (
        <span className="chip" key={tag}>
          {tag}
          <button type="button" className="chip-x" onClick={() => onChange(value.filter((t) => t !== tag))} aria-label={`Remove ${tag}`}>
            ×
          </button>
        </span>
      ))}
      <input
        id={id}
        value={text}
        onChange={(e) => setText(e.target.value)}
        onKeyDown={handleKeyDown}
        // typing a word and tabbing away still keeps it
        onBlur={() => { add(text); setText('') }}
        placeholder={value.length >= max ? `Up to ${max}` : placeholder}
        disabled={value.length >= max}
        aria-describedby={describedBy}
      />
    </div>
  )
}
