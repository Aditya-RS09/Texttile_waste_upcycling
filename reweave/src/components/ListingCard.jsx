/* ==========================================================================
   ListingCard.jsx  —  ONE FABRIC LOT, SHOWN AS A CARD
   --------------------------------------------------------------------------
   Used on BOTH dashboards:
     seller -> "my recent listings"
     buyer  -> "matched for you"

   The photo is faked with a coloured block (listing.swatch).
   When your FastAPI backend serves real uploads, swap the div for:
       <img src={listing.photoUrl} alt={listing.title} className="listing-thumb" />
   ========================================================================== */

import Badge from './Badge.jsx'

/* status -> badge colour */
const STATUS_TONE = {
  live: 'ok',
  reserved: 'warn',
  sold: 'dark',
  draft: '',
}

export default function ListingCard({ listing, action = null }) {
  // Math.round avoids ugly totals like 2437.5 when the weight has a decimal
  const price = Math.round(listing.pricePerKg * listing.weightKg)

  return (
    <article className="listing">
      {/* --- the "photo" --- */}
      <div className="listing-thumb" style={{ background: listing.swatch }}>
        <span className="listing-thumb-tag">
          <Badge tone={STATUS_TONE[listing.status]} dot>
            {listing.status}
          </Badge>
        </span>
      </div>

      {/* --- the details --- */}
      <div className="listing-body">
        <h4 className="listing-title">{listing.title}</h4>
        <div className="listing-meta">
          <span>{listing.fibre}</span>
          <span>·</span>
          <span>{listing.weightKg} kg</span>
          <span>·</span>
          <span>Grade {listing.qualityGrade}</span>
        </div>
        <div className="text-xs text-muted">
          {listing.goodFor.slice(0, 3).join(' · ')}
        </div>
      </div>

      {/* --- price + whatever button the parent passed in --- */}
      <div className="listing-foot">
        <div>
          <div className="listing-price">₹{price.toLocaleString('en-IN')}</div>
          <div className="text-xs text-muted">₹{listing.pricePerKg}/kg</div>
        </div>
        {action}
      </div>
    </article>
  )
}
