import { Link } from 'react-router-dom'
import Badge from './Badge.jsx'
import { mediaUrl } from '../api/client.js'
import PhotoImage from './PhotoImage.jsx'
import { kg, rupees } from '../lib/format.js'
import { LISTING_STATUS, label } from '../lib/labels.js'

/* One fabric lot as a card. `listing` is a ListingOut from the API.
   - the real photo when there is one, the lot's swatch colour behind it
     (and instead of it for the seeded demo lots, which have no photo)
   - `to`: where clicking the card goes (detail or edit page)
   - `action`: the button(s) in the bottom-right, chosen by the page
   - `showFactory`: buyers see who sells it; sellers don't need to */
export default function ListingCard({ listing, action = null, to, showFactory = false, extra = null }) {
  const status = label(LISTING_STATUS, listing.status)
  const total = listing.totalPrice ?? listing.pricePerKg * listing.weightKg

  const thumb = (
    <div className="listing-thumb" style={{ background: listing.swatch ?? 'var(--line)' }}>
      <PhotoImage src={mediaUrl(listing.thumbUrl)} fallbackSrc={mediaUrl(listing.photoUrl)} alt="" loading="lazy" className="listing-photo" />
      <span className="listing-thumb-tag">
        <Badge tone={status.tone} dot>{status.text}</Badge>
      </span>
      {listing.code && <span className="listing-code">{listing.code}</span>}
    </div>
  )

  return (
    <article className="listing">
      {/* the photo repeats the title link, so keyboard users only stop once */}
      {to ? <Link to={to} tabIndex={-1} aria-hidden="true">{thumb}</Link> : thumb}

      <div className="listing-body">
        <h4 className="listing-title">{to ? <Link to={to}>{listing.title}</Link> : listing.title}</h4>
        <div className="listing-meta">
          <span>{listing.fibre}</span>
          <span aria-hidden="true">·</span>
          <span>{kg(listing.weightKg)}</span>
          {listing.qualityGrade && (
            <>
              <span aria-hidden="true">·</span>
              <span>Grade {listing.qualityGrade}</span>
            </>
          )}
        </div>
        {showFactory && listing.factory && (
          <div className="text-xs text-muted">
            {listing.factory.name} · {listing.factory.city}
            {listing.factory.verified && <span className="verified-tick" title="Verified unit"> ✓</span>}
          </div>
        )}
        {listing.goodFor?.length > 0 && (
          <div className="text-xs text-muted">{listing.goodFor.slice(0, 3).join(' · ')}</div>
        )}
        {extra}
      </div>

      <div className="listing-foot">
        <div>
          <div className="listing-price">{rupees(total)}</div>
          <div className="text-xs text-muted">{rupees(listing.pricePerKg, { decimals: true })}/kg</div>
        </div>
        {action}
      </div>
    </article>
  )
}
