import { nextTick, ref } from 'vue'
import type { RouteLocationNormalizedLoaded } from 'vue-router'
import { isHelpTopic, type HelpTopic } from '../help/topics'

// One help panel for the whole app (the active layout renders it).
const isOpen = ref(false)
const topic = ref<HelpTopic>('site')
let returnFocus: HTMLElement | null = null

/** Topic of a route (`meta.helpKey`), else the general website topic. */
export function helpTopicFor(route: Pick<RouteLocationNormalizedLoaded, 'meta'>): HelpTopic {
  const key = route.meta.helpKey
  return isHelpTopic(key) ? key : 'site'
}

/** True while the visitor types: then "?" is a character, not a shortcut. */
export function isTypingTarget(target: EventTarget | null): boolean {
  if (!(target instanceof HTMLElement)) return false
  if (target.isContentEditable) return true
  return ['INPUT', 'TEXTAREA', 'SELECT'].includes(target.tagName)
}

function dialogOpen(): boolean {
  return document.querySelector('.q-dialog') !== null
}

export function useHelp() {
  function open(next?: HelpTopic) {
    if (next) topic.value = next
    if (!isOpen.value)
      returnFocus = document.activeElement instanceof HTMLElement ? document.activeElement : null
    isOpen.value = true
  }
  function close() {
    if (!isOpen.value) return
    isOpen.value = false
    const target = returnFocus
    returnFocus = null
    void nextTick(() => target?.focus())
  }
  /** F1 always opens the help of the page (and never the browser's help); "?" only outside fields;
   * Esc closes. Nothing opens over a dialog. Returns whether the key was handled. */
  function handleKey(event: KeyboardEvent, route: Pick<RouteLocationNormalizedLoaded, 'meta'>): boolean {
    if (event.key === 'Escape' && isOpen.value) {
      close()
      return true
    }
    const f1 = event.key === 'F1'
    const question = event.key === '?' && !event.ctrlKey && !event.metaKey && !event.altKey
    if (!f1 && !question) return false
    if (question && isTypingTarget(event.target)) return false
    if (f1) event.preventDefault()
    if (dialogOpen()) return f1
    if (question) event.preventDefault()
    open(helpTopicFor(route))
    return true
  }
  return { isOpen, topic, open, close, handleKey }
}
