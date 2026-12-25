import { practicesByLanguage } from './practice'
import type { Language } from '../i18n'
import type { PracticeTheme } from '../types/domain'
import type { MediaAsset, PracticeContent } from '../types/content'
const publicAssetBase = import.meta.env.BASE_URL
// Fictional demo content (German original; English translation in `english`).
const definitions = {
  hausarzt: {
    lead: 'Medizin mit Zeit.',
    emphasis: 'Für Sie.',
    eyebrow: 'Ihre Gesundheit. Persönlich begleitet.',
    note: 'Persönlich. In Ruhe. Auf Augenhöhe.',
    image: `${publicAssetBase}praxis-room.svg`,
    values: [
      {
        icon: 'favorite_border',
        title: 'Ganzheitlich begleitet',
        text: 'Ihre Fragen, Ihr Alltag und Ihre persönliche Situation gehören zusammen.',
      },
      {
        icon: 'eco',
        title: 'Gesundheit im Alltag',
        text: 'Gemeinsam finden wir überschaubare nächste Schritte.',
      },
      {
        icon: 'forum',
        title: 'Verständlich erklärt',
        text: 'Zeit für ein Gespräch, in dem auch Ihre Fragen Platz haben.',
      },
    ],
  },
  psychiatry: {
    lead: 'Raum zum Ankommen.',
    emphasis: 'Zeit für Sie.',
    eyebrow: 'Psychiatrie & Psychotherapie',
    note: 'Vertraulich. Zugewandt. In Ihrem Tempo.',
    image: `${publicAssetBase}praxis-room-psychiatry.svg`,
    values: [
      {
        icon: 'forum',
        title: 'In Ruhe sprechen',
        text: 'Ein geschützter Rahmen für das, was Sie beschäftigt.',
      },
      {
        icon: 'self_improvement',
        title: 'Orientierung finden',
        text: 'Erfahrungen einordnen und mögliche nächste Schritte besprechen.',
      },
      {
        icon: 'spa',
        title: 'Persönlich begleitet',
        text: 'Die individuelle Situation steht im Mittelpunkt jedes Gesprächs.',
      },
    ],
  },
  gemeinschaft: {
    lead: 'Gut begleitet.',
    emphasis: 'Heute und morgen.',
    eyebrow: 'Ein klarer Blick auf Ihre Gesundheit.',
    note: 'Ein Kontakt. Klare Abläufe. Persönliche Medizin.',
    image: `${publicAssetBase}praxis-room-gemeinschaft.svg`,
    values: [
      {
        icon: 'calendar_month',
        title: 'Klar organisiert',
        text: 'Ihre Anfragen und kommenden Besuche auf einen Blick.',
      },
      {
        icon: 'person_outline',
        title: 'Eine Ansprechpartnerin',
        text: 'Dr. Anna Linden begleitet Sie persönlich – auch in dieser Designvariante.',
      },
      {
        icon: 'route',
        title: 'Gemeinsam weiter',
        text: 'Befunde verstehen und den nächsten Schritt planen.',
      },
    ],
  },
}
type Definition = Omit<(typeof definitions)['hausarzt'], 'image'>
const english: Record<PracticeTheme, Definition> = {
  hausarzt: {
    lead: 'Medicine that takes time.',
    emphasis: 'For you.',
    eyebrow: 'Your health. Personally supported.',
    note: 'Personal. Unhurried. On equal terms.',
    values: [
      {
        icon: 'favorite_border',
        title: 'Seen as a whole',
        text: 'Your questions, your everyday life and your personal situation belong together.',
      },
      {
        icon: 'eco',
        title: 'Health in everyday life',
        text: 'Together we find manageable next steps.',
      },
      {
        icon: 'forum',
        title: 'Clearly explained',
        text: 'Time for a conversation that leaves room for your questions.',
      },
    ],
  },
  psychiatry: {
    lead: 'A place to arrive.',
    emphasis: 'Time for you.',
    eyebrow: 'Psychiatry & psychotherapy',
    note: 'Confidential. Attentive. At your pace.',
    values: [
      {
        icon: 'forum',
        title: 'Talk in peace',
        text: 'A protected setting for whatever is on your mind.',
      },
      {
        icon: 'self_improvement',
        title: 'Find orientation',
        text: 'Make sense of experiences and discuss possible next steps.',
      },
      {
        icon: 'spa',
        title: 'Personally supported',
        text: 'Your individual situation is at the centre of every conversation.',
      },
    ],
  },
  gemeinschaft: {
    lead: 'Well supported.',
    emphasis: 'Today and tomorrow.',
    eyebrow: 'A clear view of your health.',
    note: 'One contact. Clear processes. Personal medicine.',
    values: [
      {
        icon: 'calendar_month',
        title: 'Clearly organised',
        text: 'Your requests and upcoming visits at a glance.',
      },
      {
        icon: 'person_outline',
        title: 'One contact person',
        text: 'Dr. Anna Linden supports you personally – in this design variant, too.',
      },
      {
        icon: 'route',
        title: 'Moving on together',
        text: 'Understand findings and plan the next step.',
      },
    ],
  },
}
/** Texts every theme shares. */
const shared = {
  de: {
    alt: 'Illustration eines hellen Praxisraums mit Sessel und Pflanzen',
    caption: 'Praxisatmosphäre · Illustration, keine Aufnahme einer realen Praxis',
    detailCaption: 'Licht und natürliche Materialien · Detail der Illustration',
    about: [
      {
        heading: 'Zuhören ist der Anfang.',
        paragraphs: [
          'Ein gutes Gespräch braucht Aufmerksamkeit. In der Praxis Linden sollen Sie Ihre Anliegen in Ruhe schildern und Fragen stellen können. Gemeinsam besprechen wir, was für Ihre Situation wichtig ist.',
        ],
      },
      {
        heading: 'Entscheidungen gemeinsam treffen.',
        paragraphs: [
          'Verständliche Erläuterungen und ein transparenter Ablauf helfen bei der Orientierung. Die nächsten Schritte werden im persönlichen Gespräch abgestimmt.',
        ],
      },
    ],
    serviceHeadings: [
      'Ihr Anliegen verstehen',
      'Vorausschauend planen',
      'Zusammenhänge klären',
      'Den Verlauf im Blick behalten',
    ],
    serviceText:
      'Im persönlichen Gespräch betrachten wir Ihre Fragen und die Informationen, die für Ihr Anliegen wichtig sind. Das weitere Vorgehen wird individuell abgestimmt.',
    serviceTextPsychiatry:
      'Das Gespräch bietet Raum für Ihre aktuelle Lebenssituation, Belastungen und persönlichen Ziele. Sie bestimmen mit, welche Themen im Vordergrund stehen.',
    structureHeading: 'So ist der Termin aufgebaut',
    structureText:
      'Zu Beginn klären wir Ihr Anliegen. Anschließend besprechen wir die verfügbaren Informationen, mögliche nächste Schritte und offene Fragen. Eine konkrete Behandlung wird hier nicht zugesagt.',
    preparation: [
      'Notieren Sie die Fragen, die Sie besprechen möchten.',
      'Die Praxis ergänzt vor dem echten Betrieb konkrete Hinweise zu Unterlagen und Vorbereitung.',
      'Bitte geben Sie in dieser Demo keine medizinischen Informationen ein.',
    ],
  },
  en: {
    alt: 'Illustration of a bright consulting room with an armchair and plants',
    caption: 'Practice atmosphere · illustration, not a photo of a real practice',
    detailCaption: 'Light and natural materials · detail of the illustration',
    about: [
      {
        heading: 'Listening comes first.',
        paragraphs: [
          'A good conversation needs attention. At Praxis Linden you can describe your concerns calmly and ask questions. Together we discuss what matters for your situation.',
        ],
      },
      {
        heading: 'Making decisions together.',
        paragraphs: [
          'Clear explanations and a transparent process help you find your way. The next steps are agreed in a personal conversation.',
        ],
      },
    ],
    serviceHeadings: [
      'Understanding your concern',
      'Planning ahead',
      'Clarifying connections',
      'Keeping an eye on progress',
    ],
    serviceText:
      'In a personal conversation we look at your questions and the information that matters for your concern. The further approach is agreed individually.',
    serviceTextPsychiatry:
      'The conversation leaves room for your current life situation, strains and personal goals. You help decide which topics come first.',
    structureHeading: 'How the appointment works',
    structureText:
      'First we clarify your concern. Then we discuss the available information, possible next steps and open questions. No specific treatment is promised here.',
    preparation: [
      'Write down the questions you would like to discuss.',
      'Before going live, the practice adds specific notes on documents and preparation.',
      'Please do not enter any medical information in this demo.',
    ],
  },
}
function createContent(theme: PracticeTheme, lang: Language): PracticeContent {
  const d = lang === 'en' ? { ...english[theme], image: definitions[theme].image } : definitions[theme]
  const texts = shared[lang]
  const image: MediaAsset = {
    id: theme + '-room',
    src: d.image,
    alt: texts.alt,
    width: 540,
    height: 560,
    caption: texts.caption,
    kind: 'illustration',
    focalPoint: { x: 50, y: 50 },
  }
  return {
    theme,
    hero: { lead: d.lead, emphasis: d.emphasis, eyebrow: d.eyebrow, note: d.note, image },
    portrait: null,
    gallery: [
      image,
      {
        ...image,
        id: theme + '-detail',
        focalPoint: { x: 80, y: 35 },
        caption: texts.detailCaption,
      },
    ],
    values: d.values,
    about: texts.about,
    serviceDetails: practicesByLanguage[lang][theme].services.map((s, i) => ({
      id: s.id,
      introduction: s.description,
      sections: [
        {
          heading: texts.serviceHeadings[i]!,
          paragraphs: [theme === 'psychiatry' ? texts.serviceTextPsychiatry : texts.serviceText],
        },
        { heading: texts.structureHeading, paragraphs: [texts.structureText] },
      ],
      preparation: texts.preparation,
    })),
  }
}
function contentFor(lang: Language): Record<PracticeTheme, PracticeContent> {
  return {
    hausarzt: createContent('hausarzt', lang),
    psychiatry: createContent('psychiatry', lang),
    gemeinschaft: createContent('gemeinschaft', lang),
  }
}
/** Demo content in the current language (see mocks/demo-language.ts). */
export const contentByTheme: Record<PracticeTheme, PracticeContent> = contentFor('de')
export function setContentLanguage(lang: Language): void {
  Object.assign(contentByTheme, contentFor(lang))
}
/** No demo content (real API mode): everything comes from the CMS, empty parts hide their block. */
export function clearContent(): void {
  for (const theme of Object.keys(contentByTheme) as PracticeTheme[])
    contentByTheme[theme] = {
      theme,
      hero: { lead: '', emphasis: '', eyebrow: '', note: '', image: null },
      portrait: null,
      gallery: [],
      values: [],
      about: [],
      serviceDetails: [],
    }
}
