import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'

import api, { apiError, mediaUrl } from '../api/client.js'
import { uploadListingPhoto } from '../api/listingPhoto.js'
import useApi from '../hooks/useApi.js'
import { useToast } from '../components/Toast.jsx'
import GlassButton from '../components/GlassButton.jsx'
import PhotoField from '../components/PhotoField.jsx'
import StateView from '../components/StateView.jsx'
import Badge from '../components/Badge.jsx'
import ListingForm, { listingBody, listingFields, validateListing } from '../components/ListingForm.jsx'
import { LISTING_STATUS, label } from '../lib/labels.js'

/* ==========================================================================
   SellerListingEdit.jsx  —  EDIT ONE LOT  (/seller/listings/:id/edit)
   --------------------------------------------------------------------------
   GET /listings/{id} fills the same form Post scrap uses.
   Save -> PATCH /listings/{id} with only what changed (+ a new photo, which
   is uploaded first). Only draft and live lots can change; once a buyer has
   reserved or bought it the API answers 409 and this page says why.
   ========================================================================== */

export default function SellerListingEdit() {
  const { id } = useParams()
  const navigate = useNavigate()
  const toast = useToast()
  const { data: lot, error, loading, reload } = useApi(`/listings/${id}`)

  const [form, setForm] = useState(null)
  const [errors, setErrors] = useState({})
  const [newPhoto, setNewPhoto] = useState(null) // { file, previewUrl }
  const [uploaded, setUploaded] = useState(null)
  const [uploadProgress, setUploadProgress] = useState(null)
  const [photoError, setPhotoError] = useState('')
  const [busy, setBusy] = useState('')
  const [serverError, setServerError] = useState('')

  // fill the form once the lot arrives
  useEffect(() => {
    if (lot) setForm(listingFields(lot))
  }, [lot])

  useEffect(() => () => newPhoto && URL.revokeObjectURL(newPhoto.previewUrl), [newPhoto])

  if (loading && !lot) return <StateView status="loading" rows={6} label="Loading the lot…" />
  if (error) return <StateView status="error" message={error} onAction={reload} />
  if (!lot || !form) return null

  if (!lot.isMine) {
    return <StateView status="error" title="Not your lot" message="You can only edit lots your unit posted." actionLabel="My listings" onAction={() => navigate('/seller/listings')} />
  }

  const editable = lot.status === 'draft' || lot.status === 'live'
  const status = label(LISTING_STATUS, lot.status)

  // send only the fields that changed, so an untouched field is never rewritten
  function changes() {
    const before = listingBody(listingFields(lot))
    const after = listingBody(form)
    return Object.fromEntries(Object.entries(after).filter(([k, v]) => JSON.stringify(v) !== JSON.stringify(before[k])))
  }

  async function save(e) {
    e.preventDefault()
    const errs = validateListing(form)
    setErrors(errs)
    if (Object.keys(errs).length) {
      document.getElementById(`lf-${Object.keys(errs)[0]}`)?.focus()
      return
    }
    const body = changes()
    if (!newPhoto && Object.keys(body).length === 0) {
      toast.show('Nothing changed.')
      return
    }
    setBusy(newPhoto && !uploaded ? 'upload' : 'save')
    setUploadProgress(null)
    setServerError('')
    try {
      if (newPhoto) {
        const photo = uploaded ?? await uploadListingPhoto(newPhoto.file, setUploadProgress)
        setUploaded(photo)
        setBusy('save')
        body.photoUrl = photo.photoUrl
        body.swatch = photo.swatch
      }
      const { data: updated } = await api.patch(`/listings/${lot.id}`, body)
      toast.success(`${updated.code} saved.`)
      navigate('/seller/listings')
    } catch (err) {
      setServerError(apiError(err))
    } finally {
      setBusy('')
    }
  }

  function pickReplacement(file, problem) {
    setPhotoError(problem)
    if (problem) return
    setNewPhoto({ file, previewUrl: URL.createObjectURL(file) })
    setUploaded(null)
    setServerError('')
  }

  function discardReplacement() {
    setNewPhoto(null)
    setUploaded(null)
    setPhotoError('')
    setServerError('')
  }

  return (
    <>
      <div className="page-head">
        <div>
          <span className="eyebrow">Edit listing</span>
          <h2>{lot.code}</h2>
          <p className="text-sm text-muted">
            <Badge tone={status.tone} dot>{status.text}</Badge> · posted {lot.postedOn} · {lot.views} views · {lot.saves} saves
          </p>
        </div>
        <Link to="/seller/listings" className="btn">← My listings</Link>
      </div>

      {!editable && (
        <div className="notice notice--warn mb-5" role="status">
          This lot is {status.text.toLowerCase()}, so it can't be changed any more.
        </div>
      )}
      {serverError && <div className="notice notice--bad mb-5" role="alert">{serverError}</div>}

      <form className="post-step2" onSubmit={save} noValidate>
        <aside className="card post-photo">
          <PhotoField
            previewUrl={newPhoto?.previewUrl ?? mediaUrl(lot.photoUrl ?? lot.thumbUrl)}
            fallbackUrl={newPhoto ? null : mediaUrl(lot.thumbUrl)}
            disabled={!editable || Boolean(busy)}
            error={photoError}
            onPick={pickReplacement}
          />
          {newPhoto && (
            <button type="button" className="btn btn--link mt-3" disabled={Boolean(busy)} onClick={discardReplacement}>
              Discard replacement
            </button>
          )}
          {busy === 'upload' && (
            <p className="hint mt-3" role="status">
              Uploading photo{uploadProgress === null ? '…' : `… ${uploadProgress}%`}
            </p>
          )}
          {lot.aiKept != null && (
            <p className="text-xs text-muted mt-4">
              {lot.aiKept ? 'Published with the AI’s title and description unchanged.' : 'You edited the AI’s draft before publishing.'}
            </p>
          )}
        </aside>

        <div className="card">
          <ListingForm
            value={form}
            errors={errors}
            disabled={!editable || Boolean(busy)}
            onChange={(key, val) => {
              setForm((f) => ({ ...f, [key]: val }))
              setErrors((errs) => ({ ...errs, [key]: '' }))
            }}
          />
          {editable && (
            <div className="form-actions">
              <Link to="/seller/listings" className="btn">Cancel</Link>
              <GlassButton variant="primary" type="submit" disabled={Boolean(busy)}>
                {busy === 'upload' ? 'Uploading…' : busy === 'save' ? 'Saving…' : serverError ? 'Retry save' : 'Save changes'}
              </GlassButton>
            </div>
          )}
        </div>
      </form>
    </>
  )
}
