/** Remembers in this browser that the patient hid "Erste Schritte" (listed on "Cookies & Speicher"). */
export const GETTING_STARTED_KEY = 'medicalpractice-getting-started-hidden'

export function gettingStartedHidden(): boolean {
  try {
    return localStorage.getItem(GETTING_STARTED_KEY) === '1'
  } catch {
    return false
  }
}

export function hideGettingStarted(): void {
  try {
    localStorage.setItem(GETTING_STARTED_KEY, '1')
  } catch {
    /* storage disabled: hidden until the page is reloaded */
  }
}
