import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'

import api, { apiError, mediaUrl } from '../api/client.js'
import { uploadListingPhoto } from '../api/listingPhoto.js'
import PhotoImage from '../components/PhotoImage.jsx'
import { useToast } from '../components/Toast.jsx'
import GlassButton from '../components/GlassButton.jsx'
import PhotoField from '../components/PhotoField.jsx'
import ListingForm, { listingBody, listingFields, validateListing } from '../components/ListingForm.jsx'
import { FIBRES } from '../lib/labels.js'

/* ==========================================================================
   SellerPost.jsx  —  POST SCRAP  (/seller/post)   target: under 60 seconds
   --------------------------------------------------------------------------
   Step 1  photo + weight + fibre + colour
             "Generate listing" -> POST /uploads/photo   (resized, swatch colour)
                                -> POST /ai/describe     (AI draft, or the rule-based
                                                          one when there's no key / AI fails)
   Step 2  the draft as an editable form
             "Publish" / "Save as draft" -> POST /listings with `aiDraftToken`,
             so the server can record whether the AI's words were kept (PPT KPI)
   Then    toast "L-1042 is live · posted in 34 s" -> My listings

   The draft is kept in sessionStorage, so clicking away (or a refresh) and
   coming back doesn't lose it. The photo is already on the server by then.
   ========================================================================== */

const STORE_KEY = 'reweave_post_draft'

function loadSaved() {
  try {
    return JSON.parse(sessionStorage.getItem(STORE_KEY)) ?? null
  } catch {
    return null
  }
}

export default function SellerPost() {
  const navigate = useNavigate()
  const toast = useToast()
  const saved = useRef(loadSaved()).current

  // ---- step 1 ----
  const [file, setFile] = useState(null)               // the picked File (not uploaded yet)
  const [previewUrl, setPreviewUrl] = useState(null)   // a local blob: URL for the preview
  const [photoError, setPhotoError] = useState('')
  const [basics, setBasics] = useState(saved?.basics ?? { weightKg: '', fibre: '', colour: '' })
  const [basicErrors, setBasicErrors] = useState({})

  // ---- step 2 ----
  const [uploaded, setUploaded] = useState(saved?.uploaded ?? null) // { photoUrl, thumbUrl, swatch }
  const [draft, setDraft] = useState(saved?.draft ?? null)          // what /ai/describe returned
  const [form, setForm] = useState(saved?.form ?? null)             // the seller's edited copy
  const [formErrors, setFormErrors] = useState({})

  const [busy, setBusy] = useState('')            // '' | 'upload' | 'describe' | 'publish'
  const [uploadProgress, setUploadProgress] = useState(null)
  const [serverError, setServerError] = useState('')
  const startedAt = useRef(saved?.startedAt ?? Date.now()) // the stopwatch for "posted in N s"

  // keep the work-in-progress so leaving the page doesn't lose it
  useEffect(() => {
    if (draft) {
      sessionStorage.setItem(STORE_KEY, JSON.stringify({ basics, uploaded, draft, form, startedAt: startedAt.current }))
    }
  }, [basics, uploaded, draft, form])

  // free the preview's memory when it changes or the page closes
  useEffect(() => () => previewUrl && URL.revokeObjectURL(previewUrl), [previewUrl])

  // warn before closing the tab mid-way (in-app navigation is covered by sessionStorage)
  useEffect(() => {
    if (!file && !draft) return
    const warn = (e) => e.preventDefault()
    window.addEventListener('beforeunload', warn)
    return () => window.removeEventListener('beforeunload', warn)
  }, [file, draft])

  function pickPhoto(picked, problem) {
    setPhotoError(problem)
    if (problem) return
    setFile(picked)
    setPreviewUrl(URL.createObjectURL(picked))
    setUploaded(null) // a new photo must be uploaded again
  }

  function setBasic(e) {
    const { name, value } = e.target
    setBasics((b) => ({ ...b, [name]: value }))
    setBasicErrors((errs) => ({ ...errs, [name]: '' }))
  }

  // ---------------- step 1 -> 2 ----------------
  async function generate(e) {
    e.preventDefault()
    const errs = {}
    const weight = Number(basics.weightKg)
    if (!(weight > 0) || weight > 10000) errs.weightKg = 'Enter the weight in kg.'
    if (!basics.fibre) errs.fibre = 'Pick the fibre.'
    setBasicErrors(errs)
    if (!file && !uploaded) setPhotoError('Add a photo first.')
    if (Object.keys(errs).length || (!file && !uploaded)) return

    setServerError('')
    try {
      let photo = uploaded
      if (!photo) {
        setBusy('upload')
        setUploadProgress(null)
        photo = await uploadListingPhoto(file, setUploadProgress)
        setUploaded(photo)
      }
      setBusy('describe')
      const { data } = await api.post('/ai/describe', {
        photoUrl: photo.photoUrl,
        weightKg: weight,
        fibre: basics.fibre,
        colour: basics.colour.trim() || null,
      })
      setDraft(data)
      setForm(listingFields(data))
      setFormErrors({})
    } catch (err) {
      setServerError(apiError(err))
    } finally {
      setBusy('')
    }
  }

  // ---------------- step 2: publish or keep as draft ----------------
  async function publish(status) {
    const errs = validateListing(form)
    setFormErrors(errs)
    if (Object.keys(errs).length) {
      document.getElementById(`lf-${Object.keys(errs)[0]}`)?.focus()
      return
    }
    setBusy('publish')
    setServerError('')
    try {
      const { data: lot } = await api.post('/listings', {
        ...listingBody(form),
        photoUrl: uploaded.photoUrl,
        swatch: uploaded.swatch,
        aiDraftToken: draft.draftToken,
        status,
      })
      const seconds = Math.round((Date.now() - startedAt.current) / 1000)
      sessionStorage.removeItem(STORE_KEY)
      toast.success(status === 'live' ? `${lot.code} is live · posted in ${seconds} s` : `${lot.code} saved as a draft`)
      navigate(status === 'live' ? '/seller/listings' : '/seller/listings?status=draft')
    } catch (err) {
      setServerError(apiError(err))
      setBusy('')
    }
  }

  function startOver() {
    sessionStorage.removeItem(STORE_KEY)
    setDraft(null)
    setForm(null)
    setUploaded(null)
    setFile(null)
    setPreviewUrl(null)
    setBasics({ weightKg: '', fibre: '', colour: '' })
    setServerError('')
    startedAt.current = Date.now()
  }

  const preview = previewUrl ?? (uploaded ? mediaUrl(uploaded.thumbUrl) : null)

  return (
    <>
      <div className="page-head">
        <div>
          <span className="eyebrow">Post scrap</span>
          <h2>{draft ? 'Check your listing' : 'One photo. AI writes the rest.'}</h2>
          <p className="text-sm text-muted">
            {draft
              ? 'Everything below is editable. Publish when it looks right.'
              : 'Photograph the scrap and tell us the weight, fibre and colour.'}
          </p>
        </div>
        <ol className="steps" aria-label="Progress">
          <li className={draft ? 'done' : 'current'} aria-current={draft ? undefined : 'step'}>1 · Photo</li>
          <li className={draft ? 'current' : ''} aria-current={draft ? 'step' : undefined}>2 · Check &amp; publish</li>
        </ol>
      </div>

      {serverError && (
        <div className="notice notice--bad mb-5" role="alert">{serverError}</div>
      )}

      {!draft ? (
        /* ======================= STEP 1 ======================= */
        <form className="card post-step1" onSubmit={generate} noValidate>
          <PhotoField previewUrl={preview} fallbackUrl={mediaUrl(uploaded?.photoUrl)}
            onPick={pickPhoto} error={photoError} disabled={Boolean(busy)} />

          <div className="col">
            <div className="field">
              <label className="label" htmlFor="weightKg">Weight (kg)</label>
              <input id="weightKg" name="weightKg" className={'input' + (basicErrors.weightKg ? ' input--error' : '')}
                type="number" inputMode="decimal" min="0.01" max="10000" step="0.01" placeholder="e.g. 12.5"
                value={basics.weightKg} onChange={setBasic} aria-invalid={Boolean(basicErrors.weightKg)}
                aria-describedby={basicErrors.weightKg ? 'weightKg-error' : undefined} />
              {basicErrors.weightKg && <span className="error" id="weightKg-error">{basicErrors.weightKg}</span>}
            </div>

            <div className="field">
              <label className="label" htmlFor="fibre">Fibre</label>
              <select id="fibre" name="fibre" className={'select' + (basicErrors.fibre ? ' select--error' : '')}
                value={basics.fibre} onChange={setBasic} aria-invalid={Boolean(basicErrors.fibre)}
                aria-describedby={basicErrors.fibre ? 'fibre-error' : undefined}>
                <option value="">Choose…</option>
                {FIBRES.map((f) => <option key={f}>{f}</option>)}
              </select>
              {basicErrors.fibre && <span className="error" id="fibre-error">{basicErrors.fibre}</span>}
            </div>

            <div className="field">
              <label className="label" htmlFor="colour">Colour <span className="text-muted">(optional)</span></label>
              <input id="colour" name="colour" className="input" placeholder="e.g. indigo, mixed pastels"
                maxLength={60} value={basics.colour} onChange={setBasic} />
            </div>

            <GlassButton variant="primary" size="lg" type="submit" block disabled={Boolean(busy)}>
              {busy === 'upload' ? 'Uploading photo…' : busy === 'describe' ? 'Writing your listing…' : serverError ? 'Retry generation' : '✨ Generate listing'}
            </GlassButton>
            <p className="hint text-center" aria-live="polite">
              {busy === 'upload' && uploadProgress !== null
                ? `${uploadProgress}% uploaded`
                : busy === 'describe' ? 'This usually takes a few seconds.' : 'You can change everything before it goes live.'}
            </p>
          </div>
        </form>
      ) : (
        /* ======================= STEP 2 ======================= */
        <div className="post-step2">
          <aside className="card post-photo">
            <div className="post-photo-img" style={{ background: uploaded?.swatch }}>
              <PhotoImage src={preview} fallbackSrc={mediaUrl(uploaded?.photoUrl)} alt="Your scrap photo" />
            </div>
            <div className="row mt-3">
              <span className="swatch-dot" style={{ background: uploaded?.swatch }} aria-hidden="true" />
              <span className="text-xs text-muted">Main colour {uploaded?.swatch}</span>
            </div>
            <div className="divider" />
            {/* where the text came from, said plainly */}
            {draft.source === 'ai' ? (
              <div className="notice notice--ok">Written by AI from your photo. Check it, then publish.</div>
            ) : (
              <div className="notice notice--warn">{draft.notice ?? 'A starter draft from our pricing rules. Please check the details.'}</div>
            )}
            {draft.priceAdjusted && (
              <div className="notice notice--warn mt-3">
                The suggested price was brought into the usual range for {draft.fibre.toLowerCase()} scrap.
              </div>
            )}
            <button type="button" className="btn btn--link mt-4" onClick={startOver} disabled={Boolean(busy)}>
              ← Start over with another photo
            </button>
          </aside>

          <div className="card">
            <ListingForm
              value={form}
              errors={formErrors}
              disabled={busy === 'publish'}
              onChange={(key, val) => {
                setForm((f) => ({ ...f, [key]: val }))
                setFormErrors((errs) => ({ ...errs, [key]: '' }))
              }}
            />
            <div className="form-actions">
              <Link to="/seller/listings" className="btn" title="Your draft stays here until you come back">Finish later</Link>
              <GlassButton variant="light" onClick={() => publish('draft')} disabled={Boolean(busy)}>
                Save as draft
              </GlassButton>
              <GlassButton variant="primary" onClick={() => publish('live')} disabled={Boolean(busy)}>
                {busy === 'publish' ? 'Publishing…' : 'Publish lot'}
              </GlassButton>
            </div>
          </div>
        </div>
      )}
    </>
  )
}
