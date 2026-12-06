export function checkPdf(file: File): Promise<string | null> {
  if (!file.name.toLowerCase().endsWith('.pdf')) {
    return Promise.resolve('Only PDF files are supported.')
  }

  if (file.size > 5 * 1024 * 1024) {
    return Promise.resolve('File exceeds the 5 MB limit.')
  }

  return file.slice(0, 5).arrayBuffer().then((buffer) => {
    const header = new TextDecoder().decode(buffer)

    return header.startsWith('%PDF-')
      ? null
      : 'Invalid PDF file.'
  })
}