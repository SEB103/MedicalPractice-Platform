import { computed, reactive } from 'vue'
import { apiMode } from '../config/api'
import { weeklyHours, describeHours, type WorkingWindow } from './practice-hours'
export interface PracticeContact {
  locationLabel: string
  address: string
  addressVerified: boolean
  placeId?: string
  phone: string | null
  phoneNotice?: string
  email: string
  /** Consultation windows by JavaScript weekday (0 = Sunday). */
  weekly: Record<number, WorkingWindow[]>
  telephoneHours: string
  /** Contact form of the website; never in the static demo, which has no server. */
  formEnabled?: boolean
  /** Reminders the practice uses; patients are asked for their consent to these only. */
  reminders?: { email: boolean; phone: boolean }
}
const demoContact: PracticeContact = {
  locationLabel: 'Rathaus Göppingen · Demostandort, keine Arztpraxis',
  address: 'Hauptstraße 1, 73033 Göppingen, Deutschland',
  addressVerified: true,
  // Reserved fictional number: Bundesnetzagentur Drama Numbers.
  phone: '+49 (0)30 23125 000',
  phoneNotice: 'Demo-Telefonnummer · nicht erreichbar, kein Praxisanschluss.',
  email: 'praxis@example.invalid',
  weekly: weeklyHours,
  telephoneHours: 'Montag bis Freitag · 09:00–11:00 (Demo)',
}
const emptyContact: PracticeContact = {
  locationLabel: '',
  address: '',
  addressVerified: false,
  phone: null,
  email: '',
  weekly: {},
  telephoneHours: '',
}
// Reactive so that contact data loaded from the CMS (real API mode) updates every page.
export const practiceContact = reactive<PracticeContact>(apiMode ? emptyContact : demoContact)
/** [weekday, hours] rows; they follow the language. */
export const consultationHours = computed(() => describeHours(practiceContact.weekly))
export function mapLinks(config: PracticeContact) {
  if (!config.addressVerified || !config.address.trim()) return null
  const search = new URLSearchParams({ api: '1', query: config.address })
  const route = new URLSearchParams({ api: '1', destination: config.address })
  if (config.placeId) {
    search.set('query_place_id', config.placeId)
    route.set('destination_place_id', config.placeId)
  }
  return {
    map: 'https://www.google.com/maps/search/?' + search,
    route: 'https://www.google.com/maps/dir/?' + route,
  }
}
export function phoneLink(phone: string | null) {
  return phone && /^\+?[\d ()-]+$/.test(phone)
    ? 'tel:' + phone.replace(/^(\+\d{1,3})\s*\(0\)/, '$1').replace(/[^+\d]/g, '')
    : undefined
}
export interface PracticeConfigApi {
  getContact(): Promise<PracticeContact>
}
