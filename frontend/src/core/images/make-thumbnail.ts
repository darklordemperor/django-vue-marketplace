/** Wide enough for a product card on a sharp phone screen. */
const MAX_WIDTH = 640
/** The server refuses bigger ones. */
const MAX_BYTES = 300 * 1024

/**
 * A smaller copy of a picture for product lists, made in the browser so the server needs no
 * image library. Returns null when a copy is not possible or would not save anything; the
 * full picture is then used everywhere.
 */
export async function makeThumbnail(file: File): Promise<Blob | null> {
  try {
    const picture = await createImageBitmap(file)
    const scale = Math.min(1, MAX_WIDTH / picture.width)
    const canvas = document.createElement('canvas')
    canvas.width = Math.round(picture.width * scale)
    canvas.height = Math.max(1, Math.round(picture.height * scale))
    canvas.getContext('2d')?.drawImage(picture, 0, 0, canvas.width, canvas.height)
    picture.close()
    // Browsers that cannot write WebP return a PNG instead, which is fine if it is small
    const copy = await new Promise<Blob | null>((done) => canvas.toBlob(done, 'image/webp', 0.8))
    return copy && copy.size < file.size && copy.size <= MAX_BYTES ? copy : null
  } catch {
    return null
  }
}
