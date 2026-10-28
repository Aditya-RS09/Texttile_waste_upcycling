/* Loads a third-party <script> once and resolves when it's ready.
   Used for Razorpay's Checkout.js, which is only needed when the server
   says payments are real (mode "razorpay"), so simulated mode never loads it. */
const pending = new Map()

export default function loadScript(src) {
  if (!pending.has(src)) {
    pending.set(
      src,
      new Promise((resolve, reject) => {
        const tag = document.createElement('script')
        tag.src = src
        tag.async = true
        tag.onload = () => resolve()
        tag.onerror = () => {
          pending.delete(src) // let a later click try again
          tag.remove()
          reject(new Error(`Could not load ${src}`))
        }
        document.body.appendChild(tag)
      })
    )
  }
  return pending.get(src)
}
