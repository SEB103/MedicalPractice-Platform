import { serviceById } from './service-catalog'
import type { PatientService } from '../types/domain'
import { useDemoStore } from '../stores/demo'
import { cancelBooking, createBooking } from './appointments'
import { apiMode } from '../config/api'
import { appointmentsApi } from './api'
import { ApiError } from './http'
import { t } from '../i18n'

function useHttpPatientService(): PatientService {
  const demo = useDemoStore()
  async function refresh() {
    demo.state.appointments = await appointmentsApi.list()
    return demo.state.appointments.map((item) => ({ ...item }))
  }
  return {
    list: refresh,
    async book(input, replaceId) {
      if (!input.serviceId) throw new Error(t('booking.errors.choose_service'))
      const slot = demo.availability[input.serviceId]?.[input.date]?.find((s) => s.time === input.time)
      if (!slot) throw new Error(t('errors.slot_unavailable'))
      const created = replaceId
        ? await appointmentsApi.reschedule(replaceId, slot.start)
        : await appointmentsApi.book(input.serviceId, slot.start)
      await refresh()
      return created
    },
    async cancel(id) {
      await appointmentsApi.cancel(id)
      await refresh()
    },
  }
}

export function usePatientService(): PatientService {
  if (apiMode) return useHttpPatientService()
  const demo = useDemoStore()
  async function ready() {
    await new Promise((resolve) => setTimeout(resolve, 250))
    if (demo.state.role !== 'approved')
      throw new Error(t('demo.errors.sign_in_approved'))
    if (demo.failNext) {
      demo.failNext = false
      throw new Error('Simulierter Verbindungsfehler. Bitte versuchen Sie es erneut.')
    }
  }
  return {
    async list() {
      await ready()
      return demo.state.appointments.map((item) => ({ ...item }))
    },
    async book(input, replaceId) {
      const profile = demo.state.theme
      await ready()
      if (
        profile !== demo.state.theme ||
        (input.practiceProfile && input.practiceProfile !== profile)
      )
        throw new Error(t('demo.errors.profile_changed'))
      const original = replaceId
        ? demo.state.appointments.find((a) => a.id === replaceId)
        : undefined
      const selected = input.serviceId
        ? serviceById(profile, input.serviceId)
        : demo.practice.services.find((s) => s.title === input.service)
      const legacy = !input.serviceId && original?.service === input.service
      if (!selected && !legacy)
        throw new Error(t('demo.errors.service_not_in_profile'))
      const normalized = selected
        ? { ...input, serviceId: selected.id, service: selected.title, practiceProfile: profile }
        : input
      if (demo.conflictNext) {
        demo.conflictNext = false
        // Same code as the server's 409 (appointments.services.SlotUnavailable).
        throw new ApiError(409, 'slot_unavailable', t('demo.errors.slot_conflict'))
      }
      const id = crypto.randomUUID()
      demo.state.appointments = createBooking(demo.state.appointments, normalized, id, replaceId)
      demo.persist()
      return demo.state.appointments.find((item) => item.id === id)!
    },
    async cancel(id) {
      await ready()
      demo.state.appointments = cancelBooking(demo.state.appointments, id)
      demo.persist()
    },
  }
}
