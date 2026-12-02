import api from './client.js'

export async function uploadListingPhoto(file, onProgress) {
  const body = new FormData()
  body.append('file', file)
  const { data } = await api.post('/uploads/photo', body, {
    onUploadProgress: ({ progress }) => {
      if (progress != null) onProgress(Math.round(progress * 100))
    },
  })
  return data
}
