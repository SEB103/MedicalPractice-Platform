/**
 * Help topics for patients and visitors (stage F1). Texts are interface texts:
 * `help.topic.<topic>.title` and `help.topic.<topic>.body` (paragraphs separated by a blank line,
 * list items start with "- "). Every route names its topic in `meta.helpKey`.
 */
export const HELP_TOPICS = {
  site: ['services', 'booking', 'contact'],
  services: ['booking', 'information'],
  booking: ['register', 'details', 'information'],
  contact: ['information', 'site'],
  information: ['booking', 'contact'],
  legal: ['site'],
  login: ['register', 'password'],
  register: ['login', 'pending'],
  password: ['login'],
  pending: ['register', 'booking'],
  dashboard: ['appointments', 'booking', 'settings'],
  appointments: ['details', 'booking'],
  details: ['appointments', 'contact'],
  profile: ['settings', 'contact'],
  settings: ['profile'],
  help: ['site', 'booking'],
} as const satisfies Record<string, readonly string[]>

export type HelpTopic = keyof typeof HELP_TOPICS

export function isHelpTopic(value: unknown): value is HelpTopic {
  return typeof value === 'string' && value in HELP_TOPICS
}
