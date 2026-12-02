import { useRef, useState } from 'react'
import PhotoImage from './PhotoImage.jsx'

/* ==========================================================================
   PhotoField.jsx  —  PICK ONE PHOTO OF THE SCRAP
   --------------------------------------------------------------------------
   Click (or tap: phones offer "Camera" or "Gallery"), or drag a file onto it.
   Checks type and size here so the seller hears about a wrong file at once;
   the server checks again (services/storage.py), because headers can lie.
   ========================================================================== */
export const PHOTO_TYPES = ['image/jpeg', 'image/png', 'image/webp']
export const PHOTO_MAX_BYTES = 5 * 1024 * 1024

export function photoProblem(file) {
  if (!PHOTO_TYPES.includes(file.type)) return 'Use a JPG, PNG or WebP photo.'
  if (file.size > PHOTO_MAX_BYTES) return 'That photo is over 5 MB. Try a smaller one.'
  return ''
}

export default function PhotoField({ previewUrl, fallbackUrl, onPick, error, disabled = false }) {
  const input = useRef(null)
  const [dragging, setDragging] = useState(false)

  function take(file) {
    if (file && !disabled) onPick(file, photoProblem(file))
  }

  return (
    <div>
      <button
        type="button"
        className={'photo-drop' + (dragging ? ' photo-drop--over' : '') + (previewUrl ? ' photo-drop--filled' : '') + (error ? ' input--error' : '')}
        onClick={() => input.current?.click()}
        onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => { e.preventDefault(); setDragging(false); take(e.dataTransfer.files?.[0]) }}
        disabled={disabled}
        aria-describedby={error ? 'photo-error' : 'photo-hint'}
      >
        {previewUrl ? (
          <>
            <PhotoImage src={previewUrl} fallbackSrc={fallbackUrl} alt="Scrap photo preview"
              placeholder={<span className="photo-drop-empty">Photo preview unavailable</span>} />
            <span className="photo-drop-change">Change photo</span>
          </>
        ) : (
          <span className="photo-drop-empty">
            <span className="photo-drop-icon" aria-hidden="true">📷</span>
            <strong>Add a photo of the scrap</strong>
            <span className="text-xs text-muted">Tap to use your camera or gallery · or drop a file here</span>
          </span>
        )}
      </button>
      <input
        ref={input}
        type="file"
        disabled={disabled}
        accept={PHOTO_TYPES.join(',')}
        className="sr-only"
        tabIndex={-1}
        aria-hidden="true"
        onChange={(e) => { take(e.target.files?.[0]); e.target.value = '' /* picking the same file again still fires */ }}
      />
      {error ? (
        <span className="error" id="photo-error" role="alert">{error}</span>
      ) : (
        <span className="hint" id="photo-hint">JPG, PNG or WebP, up to 5 MB. Good light, whole pile in frame.</span>
      )}
    </div>
  )
}
