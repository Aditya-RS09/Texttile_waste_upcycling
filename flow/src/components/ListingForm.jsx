import TagInput from './TagInput.jsx'
import { FIBRES, GRADES, GRADE_HINT, WEIGHT_CLASSES } from '../lib/labels.js'
import { rupees } from '../lib/format.js'

/* ==========================================================================
   ListingForm.jsx  —  EVERY EDITABLE FIELD OF ONE LOT
   --------------------------------------------------------------------------
   Used twice:  SellerPost.jsx (filled from the AI draft)
                SellerListingEdit.jsx (filled from the saved lot)
   The parent owns the values; this component only draws them.

     const [form, setForm] = useState(listingFields(draft))
     <ListingForm value={form} errors={errors} onChange={(k, v) => setForm({ ...form, [k]: v })} />
     api.post('/listings', { ...listingBody(form), photoUrl, ... })
   ========================================================================== */

// pick the editable fields out of an AI draft or a ListingOut (both use the same names)
export function listingFields(src = {}) {
  return {
    title: src.title ?? '',
    description: src.description ?? '',
    fibre: src.fibre ?? '',
    weave: src.weave ?? '',
    colour: src.colour ?? '',
    weightKg: src.weightKg ?? '',
    weightClass: src.weightClass ?? '',
    gsm: src.gsm ?? '',
    qualityGrade: src.qualityGrade ?? '',
    qualityNote: src.qualityNote ?? '',
    pricePerKg: src.pricePerKg ?? '',
    priceRange: src.priceRange ?? null,
    tags: src.tags ?? [],
    goodFor: src.goodFor ?? [],
    bestBuyers: src.bestBuyers ?? [],
  }
}

// form -> request body: trimmed text, real numbers, blank optional fields as null
export function listingBody(form) {
  const text = (v) => (v == null || String(v).trim() === '' ? null : String(v).trim())
  return {
    title: form.title.trim(),
    description: form.description.trim(),
    fibre: form.fibre.trim(),
    weave: text(form.weave),
    colour: text(form.colour),
    weightKg: Number(form.weightKg),
    weightClass: text(form.weightClass),
    gsm: text(form.gsm) == null ? null : Number(form.gsm),
    qualityGrade: text(form.qualityGrade),
    qualityNote: text(form.qualityNote),
    pricePerKg: Number(form.pricePerKg),
    priceRange: form.priceRange,
    tags: form.tags,
    goodFor: form.goodFor,
    bestBuyers: form.bestBuyers,
  }
}

// the same limits the API enforces (schemas/listing.py), checked before sending
export function validateListing(form) {
  const errors = {}
  if (form.title.trim().length < 3) errors.title = 'Give the lot a title (at least 3 characters).'
  if (form.description.trim().length < 10) errors.description = 'Describe the lot in at least 10 characters.'
  if (!form.fibre.trim()) errors.fibre = 'Pick the fibre.'
  const weight = Number(form.weightKg)
  if (!(weight > 0) || weight > 10000) errors.weightKg = 'Enter the weight in kg (up to 10,000).'
  const price = Number(form.pricePerKg)
  if (!(price > 0) || price > 100000) errors.pricePerKg = 'Enter a price per kg.'
  if (String(form.gsm ?? '').trim() !== '') {
    const gsm = Number(form.gsm)
    if (!Number.isInteger(gsm) || gsm < 10 || gsm > 2000) errors.gsm = 'GSM is a whole number, usually 10–2000.'
  }
  return errors
}

export default function ListingForm({ value, onChange, errors = {}, disabled = false }) {
  const set = (key) => (e) => onChange(key, e.target.value)
  const fibreChoices = value.fibre && !FIBRES.includes(value.fibre) ? [value.fibre, ...FIBRES] : FIBRES
  const total = Number(value.weightKg) * Number(value.pricePerKg)

  // one labelled field + its error, wired for screen readers
  function Field({ name, label, hint, wide, children }) {
    return (
      <div className={'field' + (wide ? ' span-all' : '')}>
        <label className="label" htmlFor={`lf-${name}`}>{label}</label>
        {children}
        {errors[name] ? (
          <span className="error" id={`lf-${name}-error`}>{errors[name]}</span>
        ) : (
          hint && <span className="hint" id={`lf-${name}-hint`}>{hint}</span>
        )}
      </div>
    )
  }
  const aria = (name) => ({
    id: `lf-${name}`,
    'aria-invalid': Boolean(errors[name]),
    'aria-describedby': errors[name] ? `lf-${name}-error` : `lf-${name}-hint`,
  })
  const cls = (base, name) => base + (errors[name] ? ` ${base}--error` : '')

  return (
    <fieldset className="form-grid" disabled={disabled}>
      {Field({ name: 'title', label: 'Title', wide: true, children:
        <input className={cls('input', 'title')} value={value.title} onChange={set('title')} maxLength={160} {...aria('title')} /> })}

      {Field({ name: 'description', label: 'Description', wide: true, hint: 'What it is, piece sizes, condition. Buyers read this first.', children:
        <textarea className={cls('textarea', 'description')} rows={4} value={value.description} onChange={set('description')} maxLength={4000} {...aria('description')} /> })}

      {Field({ name: 'fibre', label: 'Fibre', children:
        <select className={cls('select', 'fibre')} value={value.fibre} onChange={set('fibre')} {...aria('fibre')}>
          <option value="">Choose…</option>
          {fibreChoices.map((f) => <option key={f}>{f}</option>)}
        </select> })}

      {Field({ name: 'weave', label: 'Weave / knit', hint: 'e.g. poplin, twill, single jersey', children:
        <input className="input" value={value.weave ?? ''} onChange={set('weave')} maxLength={60} {...aria('weave')} /> })}

      {Field({ name: 'colour', label: 'Colour', children:
        <input className="input" value={value.colour ?? ''} onChange={set('colour')} maxLength={60} {...aria('colour')} /> })}

      {Field({ name: 'weightKg', label: 'Weight (kg)', children:
        <input className={cls('input', 'weightKg')} type="number" inputMode="decimal" min="0.01" max="10000" step="0.01" value={value.weightKg} onChange={set('weightKg')} {...aria('weightKg')} /> })}

      {Field({ name: 'weightClass', label: 'Fabric weight', hint: 'how heavy the cloth feels', children:
        <select className="select" value={value.weightClass ?? ''} onChange={set('weightClass')} {...aria('weightClass')}>
          <option value="">Not sure</option>
          {WEIGHT_CLASSES.map((w) => <option key={w}>{w}</option>)}
        </select> })}

      {Field({ name: 'gsm', label: 'GSM', hint: 'optional', children:
        <input className={cls('input', 'gsm')} type="number" inputMode="numeric" min="10" max="2000" step="1" value={value.gsm ?? ''} onChange={set('gsm')} {...aria('gsm')} /> })}

      {Field({ name: 'qualityGrade', label: 'Quality grade', hint: value.qualityGrade ? `Grade ${value.qualityGrade}: ${GRADE_HINT[value.qualityGrade]}` : 'A, B or C', children:
        <select className="select" value={value.qualityGrade ?? ''} onChange={set('qualityGrade')} {...aria('qualityGrade')}>
          <option value="">Not graded</option>
          {GRADES.map((g) => <option key={g} value={g}>{g} · {GRADE_HINT[g]}</option>)}
        </select> })}

      {Field({ name: 'qualityNote', label: 'Quality note', children:
        <input className="input" value={value.qualityNote ?? ''} onChange={set('qualityNote')} maxLength={120} {...aria('qualityNote')} /> })}

      {Field({ name: 'pricePerKg', label: 'Price per kg (₹)',
        hint: value.priceRange ? `Suggested ${rupees(value.priceRange[0])}–${rupees(value.priceRange[1])} per kg` : 'what a buyer pays per kg',
        children:
        <input className={cls('input', 'pricePerKg')} type="number" inputMode="decimal" min="1" max="100000" step="0.01" value={value.pricePerKg} onChange={set('pricePerKg')} {...aria('pricePerKg')} /> })}

      <div className="field">
        <span className="label">Buyer pays for the whole lot</span>
        <div className="form-total" aria-live="polite">{total > 0 ? rupees(total) : '—'}</div>
        <span className="hint">Reweave keeps 5%; you receive the rest after delivery.</span>
      </div>

      {Field({ name: 'tags', label: 'Tags', wide: true, hint: 'Buyers search and get matched on these.', children:
        <TagInput id="lf-tags" value={value.tags} onChange={(v) => onChange('tags', v)} describedBy="lf-tags-hint" /> })}

      {Field({ name: 'goodFor', label: 'Good for', hint: 'what it can be made into', children:
        <TagInput id="lf-goodFor" value={value.goodFor} onChange={(v) => onChange('goodFor', v)} describedBy="lf-goodFor-hint" /> })}

      {Field({ name: 'bestBuyers', label: 'Best buyers', hint: 'who should hear about it', children:
        <TagInput id="lf-bestBuyers" value={value.bestBuyers} onChange={(v) => onChange('bestBuyers', v)} describedBy="lf-bestBuyers-hint" /> })}
    </fieldset>
  )
}
