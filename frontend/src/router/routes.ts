import type { RouteRecordRaw } from 'vue-router'
const routes: RouteRecordRaw[] = [
  {
    path: '/',
    component: () => import('../layouts/PublicLayout.vue'),
    children: [
      {
        path: 'demo/erscheinungsbild',
        component: () => import('../pages/demo/OwnerPage.vue'),
        meta: { titleKey: 'route.demo_erscheinungsbild', helpKey: 'site' },
      },
      {
        path: 'termine',
        component: () => import('../pages/patient/CalendarPage.vue'),
        meta: { titleKey: 'route.termine', descriptionKey: 'seo.termine', helpKey: 'booking' },
      },
      {
        path: '',
        component: () => import('../pages/public/HomePage.vue'),
        meta: { titleKey: 'route.home', descriptionKey: 'seo.home', helpKey: 'site' },
      },
      {
        path: 'leistungen',
        component: () => import('../pages/public/ServicesPage.vue'),
        meta: { titleKey: 'route.leistungen', descriptionKey: 'seo.leistungen', helpKey: 'services' },
      },
      {
        path: 'leistungen/:id',
        component: () => import('../pages/public/ServiceDetailPage.vue'),
        meta: { titleKey: 'route.leistungen_detail', descriptionKey: 'seo.leistungen_detail', helpKey: 'services' },
      },
      {
        path: 'ueber-mich',
        component: () => import('../pages/public/AboutPage.vue'),
        meta: { titleKey: 'route.ueber_mich', descriptionKey: 'seo.ueber_mich', helpKey: 'site' },
      },
      {
        path: 'praxis',
        component: () => import('../pages/public/PracticePage.vue'),
        meta: { titleKey: 'route.praxis', descriptionKey: 'seo.praxis', helpKey: 'site' },
      },
      {
        path: 'kontakt',
        component: () => import('../pages/public/ContactPage.vue'),
        meta: { titleKey: 'route.kontakt', descriptionKey: 'seo.kontakt', helpKey: 'contact' },
      },
      {
        path: 'patienteninformationen',
        component: () => import('../pages/public/InformationPage.vue'),
        meta: { titleKey: 'route.patienteninformationen', descriptionKey: 'seo.patienteninformationen', helpKey: 'information' },
      },
      {
        path: 'impressum',
        component: () => import('../pages/public/LegalPage.vue'),
        meta: { titleKey: 'route.impressum', descriptionKey: 'seo.impressum', helpKey: 'legal' },
      },
      {
        path: 'datenschutz',
        component: () => import('../pages/public/LegalPage.vue'),
        meta: { titleKey: 'route.datenschutz', descriptionKey: 'seo.datenschutz', helpKey: 'legal' },
      },
      {
        path: 'patientendatenschutz',
        component: () => import('../pages/public/LegalPage.vue'),
        meta: { titleKey: 'route.patientendatenschutz', descriptionKey: 'seo.patientendatenschutz', helpKey: 'legal' },
      },
      {
        path: 'barrierefreiheit',
        component: () => import('../pages/public/LegalPage.vue'),
        meta: { titleKey: 'route.barrierefreiheit', descriptionKey: 'seo.barrierefreiheit', helpKey: 'legal' },
      },
      {
        path: 'rechtliches',
        component: () => import('../pages/public/LegalHubPage.vue'),
        meta: { titleKey: 'route.rechtliches', descriptionKey: 'seo.rechtliches', helpKey: 'legal' },
      },
      {
        path: 'cookies',
        component: () => import('../pages/public/StoragePage.vue'),
        meta: { titleKey: 'route.cookies', helpKey: 'legal' },
      },
      {
        path: 'lizenzen',
        component: () => import('../pages/public/LicensesPage.vue'),
        meta: { titleKey: 'route.lizenzen', helpKey: 'legal' },
      },
      {
        path: 'hilfe',
        component: () => import('../pages/public/HelpPage.vue'),
        meta: { titleKey: 'route.hilfe', descriptionKey: 'seo.hilfe', helpKey: 'help' },
      },
      {
        path: 'anmelden',
        component: () => import('../pages/auth/LoginPage.vue'),
        meta: { titleKey: 'route.anmelden', helpKey: 'login' },
      },
      {
        path: 'registrieren',
        component: () => import('../pages/auth/RegisterPage.vue'),
        meta: { titleKey: 'route.registrieren', helpKey: 'register' },
      },
      {
        path: 'passwort-vergessen',
        component: () => import('../pages/auth/PasswordPage.vue'),
        meta: { titleKey: 'route.passwort_vergessen', helpKey: 'password' },
      },
      {
        path: 'passwort-neu',
        component: () => import('../pages/auth/PasswordResetPage.vue'),
        meta: { titleKey: 'route.passwort_neu', helpKey: 'password' },
      },
      {
        path: 'einladung',
        component: () => import('../pages/auth/InvitationPage.vue'),
        meta: { titleKey: 'route.einladung', helpKey: 'register' },
      },
      {
        path: 'email-bestaetigen',
        component: () => import('../pages/auth/EmailConfirmPage.vue'),
        meta: { titleKey: 'route.email_bestaetigen', helpKey: 'register' },
      },
      {
        path: 'email-aendern',
        component: () => import('../pages/auth/EmailConfirmPage.vue'),
        props: { change: true },
        meta: { titleKey: 'route.email_aendern', helpKey: 'settings' },
      },
      {
        path: 'freigabe',
        component: () => import('../pages/auth/PendingPage.vue'),
        meta: { titleKey: 'route.freigabe', helpKey: 'pending' },
      },
      {
        path: ':pathMatch(.*)*',
        component: () => import('../pages/public/NotFoundPage.vue'),
        meta: { titleKey: 'route.not_found', helpKey: 'site' },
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
        meta: { titleKey: 'route.patient_overview', helpKey: 'dashboard' },
      },
      {
        path: 'appointments',
        component: () => import('../pages/patient/AppointmentsPage.vue'),
        meta: { titleKey: 'route.patient_appointments', helpKey: 'appointments' },
      },
      {
        path: 'calendar',
        component: () => import('../pages/patient/CalendarPage.vue'),
        meta: { titleKey: 'route.patient_calendar', helpKey: 'booking' },
      },
      {
        path: 'details/:id',
        component: () => import('../pages/patient/AppointmentDetailPage.vue'),
        meta: { titleKey: 'route.patient_details_detail', helpKey: 'details' },
      },
      {
        path: 'profile',
        component: () => import('../pages/patient/ProfilePage.vue'),
        meta: { titleKey: 'route.patient_profile', helpKey: 'profile' },
      },
      {
        path: 'settings',
        component: () => import('../pages/patient/SettingsPage.vue'),
        meta: { titleKey: 'route.patient_settings', helpKey: 'settings' },
      },
    ],
  },
]
export default routes
