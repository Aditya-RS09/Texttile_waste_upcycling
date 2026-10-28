import api from '../api/client.js'

/* Downloads a file from the API with the login token attached (a plain
   <a href> can't send the Authorization header). Used for the seller's
   "Download report" CSV. The server names the file in Content-Disposition. */
export default async function downloadFile(path, fallbackName = 'download') {
  const res = await api.get(path, { responseType: 'blob' })
  const header = res.headers['content-disposition'] ?? ''
  const name = /filename="?([^";]+)"?/.exec(header)?.[1] ?? fallbackName
  const url = URL.createObjectURL(res.data)
  const link = Object.assign(document.createElement('a'), { href: url, download: name })
  document.body.appendChild(link)
  link.click()
  link.remove()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
  return name
}
