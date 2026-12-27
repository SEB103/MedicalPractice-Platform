/** Typed /api/v1/ endpoints and mapping to the prototype's domain types (see docs/api/openapi.yaml). */
import { api } from './http'
import { t } from '../i18n'
import type { Appointment, AppointmentStatus, Role } from '../types/domain'
import type { WagtailImageDto } from '../types/content'

import type { components } from '../types/api-schema'

/** DTO types generated from docs/api/openapi.yaml (`npm run api:types`). */
type Schemas = components['schemas']
export type PatientDto = Schemas['PatientMe']
export type MeDto = Schemas['Me']
export type ServiceDto = Schemas['Service']
export type ScheduleDto = Schemas['Schedule']
type AvailabilityDto = Schemas['Availability']
type AppointmentDto = Schemas['Appointment']
export type WaitlistEntryDto = Schemas['WaitlistEntry']
export type RegistrationInput = Schemas['Register']
type ContactMessageInput = Schemas['ContactMessage']
export type ContactTopic = ContactMessageInput['topic']
/** date (YYYY-MM-DD) → list of { time (HH:mm Berlin), start (ISO with offset) } */
export type AvailabilityMap = Record<string, { time: string; start: string }[]>

const berlin = (iso: string, options: Intl.DateTimeFormatOptions, locale = 'en-CA') =>
  new Intl.DateTimeFormat(locale, { timeZone: 'Europe/Berlin', ...options }).format(new Date(iso))
export const berlinDate = (iso: string) => berlin(iso, { year: 'numeric', month: '2-digit', day: '2-digit' })
export const berlinTime = (iso: string) =>
  berlin(iso, { hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }, 'en-GB')

const STATUS: Record<string, AppointmentStatus> = {
  requested: 'pending',
  confirmed: 'confirmed',
  completed: 'completed',
  cancelled: 'cancelled',
  declined: 'declined',
  no_show: 'no_show',
  expired: 'expired',
}

export function roleFor(me: MeDto | null): Role {
  if (!me?.patient) return 'visitor'
  return me.patient.status === 'approved' ? 'approved' : 'pending'
}

export function toAppointment(dto: AppointmentDto): Appointment {
  return {
    id: String(dto.id),
    date: berlinDate(dto.start),
    time: berlinTime(dto.start),
    service: dto.service?.title ?? t('common.appointment'),
    ...(dto.service ? { serviceId: String(dto.service.id) } : {}),
    durationMinutes: Math.round((Date.parse(dto.end) - Date.parse(dto.start)) / 60000),
    status: STATUS[dto.status] ?? 'cancelled',
    ...(dto.decline_reason ? { note: dto.decline_reason } : {}),
    ...(dto.replaces ? { replaces: String(dto.replaces) } : {}),
    ...(dto.pending_move
      ? {
          pendingMove: {
            id: String(dto.pending_move.id),
            date: berlinDate(dto.pending_move.start),
            time: berlinTime(dto.pending_move.start),
          },
        }
      : {}),
  }
}

/** Consent to reminders by e-mail, and by phone or SMS. */
export interface ReminderChoice {
  reminders_consent: boolean
  phone_reminders_consent: boolean
}

export const authApi = {
  async me(): Promise<MeDto | null> {
    try {
      return await api<MeDto>('me/')
    } catch (error) {
      if ((error as { status?: number }).status === 401) return null
      throw error
    }
  },
  login: (email: string, password: string) =>
    api<MeDto>('auth/login/', { method: 'POST', body: { email, password } }),
  logout: () => api<void>('auth/logout/', { method: 'POST' }),
  register: (input: RegistrationInput) => api<unknown>('auth/register/', { method: 'POST', body: input }),
  requestPasswordReset: (email: string) =>
    api<unknown>('auth/password-reset/', { method: 'POST', body: { email } }),
  confirmPasswordReset: (uid: string, token: string, newPassword: string) =>
    api<void>('auth/password-reset/confirm/', {
      method: 'POST',
      body: { uid, token, new_password: newPassword },
    }),
  updateContact: (contact: Schemas['PatchedMeUpdate']) =>
    api<MeDto>('me/', { method: 'PATCH', body: contact }),
  changePassword: (currentPassword: string, newPassword: string) =>
    api<void>('me/password/', {
      method: 'POST',
      body: { current_password: currentPassword, new_password: newPassword },
    }),
  deleteAccount: (password: string) => api<void>('me/delete/', { method: 'POST', body: { password } }),
  verifyEmail: (uid: string, token: string) =>
    api<void>('auth/verify-email/', { method: 'POST', body: { uid, token } }),
  changeEmail: (newEmail: string, password: string) =>
    api<unknown>('auth/email/change/', { method: 'POST', body: { new_email: newEmail, password } }),
  confirmEmailChange: (token: string) =>
    api<void>('auth/email/confirm/', { method: 'POST', body: { token } }),
  invitation: (token: string) =>
    api<Schemas['Invitation']>('auth/invitation/', { method: 'POST', body: { token } }),
  acceptInvitation: (token: string, password: string, consent: ReminderChoice) =>
    api<MeDto>('auth/invitation/accept/', {
      method: 'POST',
      body: { token, password, privacy_accepted: true, ...consent },
    }),
  resendVerification: () => api<unknown>('me/verify-email/resend/', { method: 'POST' }),
}

export const practiceApi = {
  services: () => api<ServiceDto[]>('services/'),
  schedule: () => api<ScheduleDto>('practice/schedule/'),
  async availability(serviceId: string): Promise<AvailabilityMap> {
    const data = await api<AvailabilityDto>('availability/', { query: { service: serviceId } })
    return Object.fromEntries(
      data.days.map((day) => [day.date, day.slots.map((start) => ({ time: berlinTime(start), start }))]),
    )
  },
}

export const appointmentsApi = {
  list: async () => (await api<AppointmentDto[]>('appointments/')).map(toAppointment),
  book: async (serviceId: string, start: string) =>
    toAppointment(
      await api<AppointmentDto>('appointments/', {
        method: 'POST',
        body: { service: Number(serviceId), start },
      }),
    ),
  reschedule: async (id: string, start: string) =>
    toAppointment(
      await api<AppointmentDto>(`appointments/${id}/reschedule/`, { method: 'POST', body: { start } }),
    ),
  /** Calendar file (.ics) of the patient's own confirmed appointment; used as a download link. */
  calendarUrl: (id: string) => `/api/v1/appointments/${id}/calendar/`,
  cancel: async (id: string) =>
    toAppointment(await api<AppointmentDto>(`appointments/${id}/cancel/`, { method: 'POST' })),
}

export const waitlistApi = {
  list: () => api<WaitlistEntryDto[]>('waitlist/'),
  join: (serviceId: string, from: string, to: string) =>
    api<WaitlistEntryDto>('waitlist/', {
      method: 'POST',
      body: { service: Number(serviceId), date_from: from, date_to: to },
    }),
  waitFurther: (id: number) => api<WaitlistEntryDto>(`waitlist/${id}/wait/`, { method: 'POST' }),
  leave: (id: number) => api<void>(`waitlist/${id}/`, { method: 'DELETE' }),
}

export const contactApi = {
  send: (message: ContactMessageInput) => api<unknown>('contact/', { method: 'POST', body: message }),
}

export interface ContentSectionDto {
  heading: string
  paragraphs: string[]
}
export interface ContentDto {
  language?: 'de' | 'en'
  site: {
    specialty: string
    headline: string
    intro: string
    hero: { eyebrow: string; lead: string; emphasis: string; note: string; image: WagtailImageDto | null }
    portrait: WagtailImageDto | null
    values: { icon: string; title: string; text: string }[]
    about: ContentSectionDto[]
    gallery: (WagtailImageDto | null)[]
  }
  contact: {
    location_label: string
    address: string
    address_verified: boolean
    place_id: string
    phone: string
    phone_notice: string
    email: string
    telephone_hours: string
    /** The practice switched the contact form on. */
    form_enabled?: boolean
  }
  reminders?: { email: boolean; phone: boolean }
  appearance: { palette: string; custom_primary: string }
  faq: { q: string; a: string }[]
  first_visit?: { hint: string; form: { label: string; url: string; size_kb: number } | null }
  legal: Record<
    string,
    {
      /** "en" only when the practice filled in the English translation; German is binding. */
      language?: 'de' | 'en'
      title: string
      intro: string
      sections: { heading: string; text: string }[]
      reviewed_at?: string | null
    }
  >
  services: { id: string; introduction: string; sections: ContentSectionDto[]; preparation: string[] }[]
}

export const contentApi = {
  get: () => api<ContentDto>('content/'),
}
