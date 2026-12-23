import type { RouteRecordRaw } from 'vue-router'
const routes: RouteRecordRaw[] = [
  {
    path: '/',
    component: () => import('../layouts/PublicLayout.vue'),
    children: [
      {
        path: 'demo/erscheinungsbild',
        component: () => import('../pages/demo/OwnerPage.vue'),
        meta: { titleKey: 'route.demo_erscheinungsbild' },
      },
      {
        path: 'termine',
        component: () => import('../pages/patient/CalendarPage.vue'),
        meta: { titleKey: 'route.termine' },
      },
      {
        path: '',
        component: () => import('../pages/public/HomePage.vue'),
        meta: { titleKey: 'route.home' },
      },
      {
        path: 'leistungen',
        component: () => import('../pages/public/ServicesPage.vue'),
        meta: { titleKey: 'route.leistungen' },
      },
      {
        path: 'leistungen/:id',
        component: () => import('../pages/public/ServiceDetailPage.vue'),
        meta: { titleKey: 'route.leistungen_detail' },
      },
      {
        path: 'ueber-mich',
        component: () => import('../pages/public/AboutPage.vue'),
        meta: { titleKey: 'route.ueber_mich' },
      },
      {
        path: 'praxis',
        component: () => import('../pages/public/PracticePage.vue'),
        meta: { titleKey: 'route.praxis' },
      },
      {
        path: 'kontakt',
        component: () => import('../pages/public/ContactPage.vue'),
        meta: { titleKey: 'route.kontakt' },
      },
      {
        path: 'patienteninformationen',
        component: () => import('../pages/public/InformationPage.vue'),
        meta: { titleKey: 'route.patienteninformationen' },
      },
      {
        path: 'impressum',
        component: () => import('../pages/public/LegalPage.vue'),
        meta: { titleKey: 'route.impressum' },
      },
      {
        path: 'datenschutz',
        component: () => import('../pages/public/LegalPage.vue'),
        meta: { titleKey: 'route.datenschutz' },
      },
      {
        path: 'patientendatenschutz',
        component: () => import('../pages/public/LegalPage.vue'),
        meta: { titleKey: 'route.patientendatenschutz' },
      },
      {
        path: 'barrierefreiheit',
        component: () => import('../pages/public/LegalPage.vue'),
        meta: { titleKey: 'route.barrierefreiheit' },
      },
      {
        path: 'rechtliches',
        component: () => import('../pages/public/LegalHubPage.vue'),
        meta: { titleKey: 'route.rechtliches' },
      },
      {
        path: 'cookies',
        component: () => import('../pages/public/StoragePage.vue'),
        meta: { titleKey: 'route.cookies' },
      },
      {
        path: 'lizenzen',
        component: () => import('../pages/public/LicensesPage.vue'),
        meta: { titleKey: 'route.lizenzen' },
      },
      {
        path: 'anmelden',
        component: () => import('../pages/auth/LoginPage.vue'),
        meta: { titleKey: 'route.anmelden' },
      },
      {
        path: 'registrieren',
        component: () => import('../pages/auth/RegisterPage.vue'),
        meta: { titleKey: 'route.registrieren' },
      },
      {
        path: 'passwort-vergessen',
        component: () => import('../pages/auth/PasswordPage.vue'),
        meta: { titleKey: 'route.passwort_vergessen' },
      },
      {
        path: 'passwort-neu',
        component: () => import('../pages/auth/PasswordResetPage.vue'),
        meta: { titleKey: 'route.passwort_neu' },
      },
      {
        path: 'einladung',
        component: () => import('../pages/auth/InvitationPage.vue'),
        meta: { titleKey: 'route.einladung' },
      },
      {
        path: 'email-bestaetigen',
        component: () => import('../pages/auth/EmailConfirmPage.vue'),
        meta: { titleKey: 'route.email_bestaetigen' },
      },
      {
        path: 'freigabe',
        component: () => import('../pages/auth/PendingPage.vue'),
        meta: { titleKey: 'route.freigabe' },
      },
      {
        path: ':pathMatch(.*)*',
        component: () => import('../pages/public/NotFoundPage.vue'),
        meta: { titleKey: 'route.not_found' },
      },
    ],
  },
  {
    path: '/patient',
    component: () => import('../layouts/PatientLayout.vue'),
    children: [
      { path: '', redirect: '/patient/overview' },
      {
        path: 'overview',
        component: () => import('../pages/patient/DashboardPage.vue'),
        meta: { titleKey: 'route.patient_overview' },
      },
      {
        path: 'appointments',
        component: () => import('../pages/patient/AppointmentsPage.vue'),
        meta: { titleKey: 'route.patient_appointments' },
      },
      {
        path: 'calendar',
        component: () => import('../pages/patient/CalendarPage.vue'),
        meta: { titleKey: 'route.patient_calendar' },
      },
      {
        path: 'details/:id',
        component: () => import('../pages/patient/AppointmentDetailPage.vue'),
        meta: { titleKey: 'route.patient_details_detail' },
      },
      {
        path: 'profile',
        component: () => import('../pages/patient/ProfilePage.vue'),
        meta: { titleKey: 'route.patient_profile' },
      },
      {
        path: 'settings',
        component: () => import('../pages/patient/SettingsPage.vue'),
        meta: { titleKey: 'route.patient_settings' },
      },
    ],
  },
]
export default routes
