<script setup lang="ts">
import { computed, nextTick, reactive, ref } from 'vue'
import { contactApi, type ContactTopic } from '../services/api'
import { fieldErrors } from '../services/http'
import { t } from '../i18n'

const MESSAGE_MAX = 2000
const TOPICS: ContactTopic[] = ['organisation', 'appointment', 'prescription', 'other']

const form = reactive({
  topic: 'organisation' as ContactTopic,
  name: '',
  phone: '',
  email: '',
  message: '',
  // Trap for spam programs: hidden from people, the server drops messages that fill it in.
  website: '',
})
const sending = ref(false)
const sent = ref(false)
const thanks = ref<HTMLElement | null>(null)
const error = ref('')
const errors = ref<Record<string, string>>({})

const topics = computed(() => TOPICS.map((value) => ({ value, label: t(`contact.form.topic.${value}`) })))
/** Prescriptions and referrals are settled by phone, so that no medical details are written here. */
const callback = computed(() => form.topic === 'prescription')
const required = (value: string) => !!value.trim() || t('common.field.required')
const phoneRules = computed(() => (callback.value ? [required] : []))
const messageRules = computed(() => (callback.value ? [] : [required]))

async function submit() {
  sending.value = true
  error.value = ''
  errors.value = {}
  try {
    await contactApi.send({ ...form, email: form.email.trim() })
    sent.value = true
    // The page gets much shorter without the form: keep the confirmation in view and read it out.
    await nextTick()
    thanks.value?.focus()
  } catch (e) {
    errors.value = fieldErrors(e)
    error.value = e instanceof Error ? e.message : t('errors.request_failed')
  } finally {
    sending.value = false
  }
}
</script>

<template>
  <q-card flat bordered class="q-pa-lg">
    <h2 class="section-title q-mt-none">{{ $t('contact.form.title') }}</h2>
    <p v-if="sent" ref="thanks" role="status" tabindex="-1" class="q-mb-none">{{ $t('contact.form.sent') }}</p>
    <template v-else>
      <q-banner rounded class="soft-panel q-mb-lg">{{ $t('contact.form.notice') }}</q-banner>
      <q-form class="q-gutter-y-md" @submit="submit">
        <q-select
          v-model="form.topic"
          outlined
          emit-value
          map-options
          :options="topics"
          :label="$t('contact.form.field.topic') + ' *'"
          :error="!!errors.topic"
          :error-message="errors.topic"
        />
        <p v-if="callback" role="status">{{ $t('contact.form.hint.callback') }}</p>
        <q-input
          v-model="form.name"
          outlined
          maxlength="120"
          autocomplete="name"
          :label="$t('contact.form.field.name') + ' *'"
          :rules="[required]"
          :error="!!errors.name"
          :error-message="errors.name"
        />
        <div class="row q-col-gutter-md">
          <q-input
            v-model="form.phone"
            class="col-12 col-sm-6"
            outlined
            type="tel"
            maxlength="40"
            autocomplete="tel"
            :label="$t('contact.form.field.phone') + (callback ? ' *' : '')"
            :hint="callback ? undefined : $t('contact.form.hint.reply')"
            :rules="phoneRules"
            reactive-rules
            :error="!!errors.phone"
            :error-message="errors.phone"
          />
          <q-input
            v-model="form.email"
            class="col-12 col-sm-6"
            outlined
            type="email"
            maxlength="254"
            autocomplete="email"
            :label="$t('contact.form.field.email')"
            :error="!!errors.email"
            :error-message="errors.email"
          />
        </div>
        <q-input
          v-model="form.message"
          outlined
          autogrow
          type="textarea"
          counter
          :maxlength="MESSAGE_MAX"
          :label="callback ? $t('contact.form.field.availability') : $t('contact.form.field.message') + ' *'"
          :rules="messageRules"
          reactive-rules
          :error="!!errors.message"
          :error-message="errors.message"
        />
        <div class="contact-trap" aria-hidden="true">
          <label>
            {{ $t('contact.form.field.website') }}
            <input v-model="form.website" type="text" name="website" tabindex="-1" autocomplete="off" />
          </label>
        </div>
        <p class="text-caption muted">
          {{ $t('contact.form.privacy') }}
          <router-link to="/datenschutz">{{ $t('contact.form.privacy_link') }}</router-link>.
        </p>
        <q-banner v-if="error" rounded role="alert">{{ error }}</q-banner>
        <q-btn
          color="primary"
          unelevated
          no-caps
          type="submit"
          :label="$t('contact.form.submit')"
          :loading="sending"
        />
      </q-form>
    </template>
  </q-card>
</template>

<style scoped>
.contact-trap {
  position: absolute;
  left: -10000px;
  height: 1px;
  overflow: hidden;
}
</style>
