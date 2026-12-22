/**
 * Opens the browser's print dialog for a same-origin PDF without leaving the page. Where the
 * browser cannot print from a hidden frame, the PDF opens in a new tab instead.
 */
export function printPdf(url: string): void {
  const frame = document.createElement('iframe')
  frame.setAttribute('aria-hidden', 'true')
  frame.tabIndex = -1
  Object.assign(frame.style, { position: 'fixed', right: '0', bottom: '0', width: '0', height: '0', border: '0' })
  frame.onload = () => {
    try {
      frame.contentWindow?.focus()
      frame.contentWindow?.print()
    } catch {
      window.open(url, '_blank', 'noopener')
    }
    window.setTimeout(() => frame.remove(), 60_000)
  }
  frame.src = url
  document.body.appendChild(frame)
}
