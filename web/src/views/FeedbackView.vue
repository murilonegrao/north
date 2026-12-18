<script setup lang="ts">
// "Report a problem or suggestion" (record 0012). The server sends the email; the address it
// goes to is a server setting and never reaches this page. The page the person came from
// arrives in ?from=; the server adds the browser, the site version and the signed-in account.
import { computed, onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute } from 'vue-router'
import { useLocalePrefix } from '../programs'

const MAX_IMAGE_BYTES = 5 * 1024 * 1024
const IMAGE_TYPES = ['image/png', 'image/jpeg', 'image/gif', 'image/webp']

type Kind = 'problem' | 'suggestion'
type ErrorKey = 'required' | 'email' | 'imageType' | 'imageSize' | 'tooMany' | 'expired' | 'generic'

const { t, locale } = useI18n()
const route = useRoute()
const prefix = useLocalePrefix()

/** Where the person came from: a path on this site only. */
const from = computed(() => {
  const raw = route.query.from
  const value = typeof raw === 'string' ? raw : ''
  return value.startsWith('/') && !value.startsWith('//') && !value.includes('/feedback') ? value : ''
})
const backTo = computed(() => from.value || `/${prefix.value}/`)

const kind = ref<Kind>('problem')
const message = ref('')
const email = ref('')
const website = ref('') // honeypot: hidden from people
const file = ref<File | null>(null)
const token = ref('')
const sending = ref(false)
const sent = ref(false)
const fieldError = ref<{ message?: ErrorKey; email?: ErrorKey; screenshot?: ErrorKey }>({})
const formError = ref<ErrorKey | null>(null)
const receivedHeading = ref<HTMLElement | null>(null)

async function loadToken(): Promise<void> {
  try {
    const r = await fetch('/api/feedback/token', { headers: { Accept: 'application/json' } })
    if (r.ok) token.value = ((await r.json()) as { token: string }).token
  } catch {
    // Offline: sending says so.
  }
}

onMounted(loadToken)

function pickFile(event: Event): void {
  const input = event.target as HTMLInputElement
  const chosen = input.files?.[0] ?? null
  fieldError.value = { ...fieldError.value, screenshot: undefined }
  if (chosen && !IMAGE_TYPES.includes(chosen.type)) {
    fieldError.value.screenshot = 'imageType'
  } else if (chosen && chosen.size > MAX_IMAGE_BYTES) {
    fieldError.value.screenshot = 'imageSize'
  }
  file.value = fieldError.value.screenshot ? null : chosen
  if (fieldError.value.screenshot) input.value = ''
}

function readBase64(f: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => resolve(String(reader.result).replace(/^data:[^,]*,/, ''))
    reader.onerror = () => reject(reader.error)
    reader.readAsDataURL(f)
  })
}

function validate(): boolean {
  const errors: typeof fieldError.value = { screenshot: fieldError.value.screenshot }
  if (!message.value.trim()) errors.message = 'required'
  const mail = email.value.trim()
  if (mail && !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(mail)) errors.email = 'email'
  fieldError.value = errors
  return !errors.message && !errors.email && !errors.screenshot
}

async function submit(): Promise<void> {
  formError.value = null
  if (sending.value || !validate()) return
  sending.value = true
  try {
    if (!token.value) await loadToken()
    const body = {
      kind: kind.value,
      message: message.value.trim(),
      email: email.value.trim() || null,
      page: from.value || null,
      locale: locale.value,
      website: website.value,
      screenshot: file.value ? { data: await readBase64(file.value) } : null,
    }
    const r = await fetch('/api/feedback', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json', 'X-CSRF-Token': token.value },
      body: JSON.stringify(body),
    })
    if (r.ok) {
      sent.value = true
      requestAnimationFrame(() => receivedHeading.value?.focus())
      return
    }
    const detail = ((await r.json().catch(() => ({}))) as { detail?: unknown }).detail
    if (r.status === 429) formError.value = 'tooMany'
    else if (r.status === 413) fieldError.value = { ...fieldError.value, screenshot: 'imageSize' }
    else if (r.status === 403) {
      formError.value = 'expired'
      await loadToken()
    } else if (detail === 'image_invalid') fieldError.value = { ...fieldError.value, screenshot: 'imageType' }
    else if (typeof detail === 'object' && detail && (detail as { field?: string }).field === 'email') {
      fieldError.value = { ...fieldError.value, email: 'email' }
    } else formError.value = 'generic'
  } catch {
    formError.value = 'generic'
  } finally {
    sending.value = false
  }
}
</script>

<template>
  <section class="feedback">
    <template v-if="sent">
      <h1 ref="receivedHeading" tabindex="-1" data-test="received">{{ t('feedback.received') }}</h1>
      <p>{{ t('feedback.receivedBody') }}</p>
      <RouterLink :to="backTo" class="back">{{ t('feedback.back') }}</RouterLink>
    </template>

    <template v-else>
      <h1>{{ t('feedback.heading') }}</h1>
      <p class="intro">{{ t('feedback.intro') }}</p>

      <form novalidate @submit.prevent="submit">
        <fieldset class="field kinds">
          <legend class="label">{{ t('feedback.kind') }}</legend>
          <label class="choice">
            <input v-model="kind" type="radio" name="kind" value="problem" />
            {{ t('feedback.kindProblem') }}
          </label>
          <label class="choice">
            <input v-model="kind" type="radio" name="kind" value="suggestion" />
            {{ t('feedback.kindSuggestion') }}
          </label>
        </fieldset>

        <div class="field">
          <label class="label" for="fb-message">{{ t('feedback.message') }}</label>
          <textarea
            id="fb-message"
            v-model="message"
            rows="6"
            maxlength="5000"
            required
            aria-describedby="fb-message-hint"
            :aria-invalid="fieldError.message ? 'true' : undefined"
          ></textarea>
          <p id="fb-message-hint" class="hint">{{ t('feedback.messageHint') }}</p>
          <p v-if="fieldError.message" class="error" role="alert">{{ t(`feedback.errors.${fieldError.message}`) }}</p>
        </div>

        <div class="field">
          <label class="label" for="fb-email">{{ t('feedback.email') }}</label>
          <input
            id="fb-email"
            v-model="email"
            type="email"
            autocomplete="email"
            maxlength="254"
            aria-describedby="fb-email-hint"
            :aria-invalid="fieldError.email ? 'true' : undefined"
          />
          <p id="fb-email-hint" class="hint">{{ t('feedback.emailHint') }}</p>
          <p v-if="fieldError.email" class="error" role="alert">{{ t(`feedback.errors.${fieldError.email}`) }}</p>
        </div>

        <div class="field">
          <label class="label" for="fb-screenshot">{{ t('feedback.screenshot') }}</label>
          <input
            id="fb-screenshot"
            type="file"
            :accept="IMAGE_TYPES.join(',')"
            aria-describedby="fb-screenshot-hint"
            :aria-invalid="fieldError.screenshot ? 'true' : undefined"
            @change="pickFile"
          />
          <p id="fb-screenshot-hint" class="hint">{{ t('feedback.screenshotHint') }}</p>
          <p v-if="fieldError.screenshot" class="error" role="alert">{{ t(`feedback.errors.${fieldError.screenshot}`) }}</p>
        </div>

        <!-- Honeypot: off screen and out of the tab order; people never fill it. -->
        <div class="trap" aria-hidden="true">
          <label for="fb-website">{{ t('feedback.website') }}</label>
          <input id="fb-website" v-model="website" type="text" name="website" tabindex="-1" autocomplete="off" />
        </div>

        <p class="hint">
          {{ t('feedback.privacy') }}
          <RouterLink :to="`/${prefix}/privacy`">{{ t('legal.privacy.pageTitle') }}</RouterLink>
        </p>

        <p v-if="formError" class="error" role="alert">{{ t(`feedback.errors.${formError}`) }}</p>

        <div class="actions">
          <button type="submit" class="primary" :disabled="sending">
            {{ sending ? t('feedback.sending') : t('feedback.send') }}
          </button>
          <RouterLink :to="backTo" class="back">{{ t('feedback.back') }}</RouterLink>
        </div>
      </form>
    </template>
  </section>
</template>

<style scoped>
.feedback {
  max-inline-size: var(--measure);
}
h1 {
  outline: none;
}
.intro {
  color: var(--text-muted);
}
form {
  display: grid;
  gap: 1.25rem;
  margin-block-start: 1.5rem;
}
.field {
  display: grid;
  gap: 0.375rem;
  margin: 0;
  padding: 0;
  border: 0;
  min-inline-size: 0;
}
.label {
  padding: 0;
  font-family: var(--font-mono);
  font-size: 0.75rem;
  font-weight: 500;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--text-muted);
}
.kinds {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}
.kinds .label {
  inline-size: 100%;
  margin-block-end: 0.375rem;
}
.choice {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  min-block-size: 44px;
  padding-inline: 1rem;
  border: 1px solid var(--field-border);
  border-radius: var(--radius);
  cursor: pointer;
}
.choice:has(input:checked) {
  border-color: var(--accent);
}
.choice input {
  accent-color: var(--accent);
}
textarea,
input[type='email'],
input[type='file'] {
  inline-size: 100%;
  font: inherit;
  color: var(--text);
  background: var(--bg);
  border: 1px solid var(--field-border);
  border-radius: var(--radius);
  padding-block: 0.625rem;
  padding-inline: 0.75rem;
  min-block-size: 44px;
}
textarea {
  resize: vertical;
}
textarea:hover,
input[type='email']:hover,
input[type='file']:hover {
  border-color: var(--accent);
}
[aria-invalid='true'] {
  border-color: var(--text);
  border-width: 2px;
}
.hint {
  margin: 0;
  font-size: 0.875rem;
  color: var(--text-muted);
}
.error {
  margin: 0;
  font-size: 0.875rem;
  font-weight: 600;
  color: var(--text);
}
.trap {
  position: absolute;
  inset-inline-start: -10000px;
  inline-size: 1px;
  block-size: 1px;
  overflow: hidden;
}
.actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.75rem 1.5rem;
}
button.primary {
  min-block-size: 44px;
  padding-inline: 1.5rem;
  font: inherit;
  font-weight: 600;
  color: var(--charcoal);
  background: var(--accent);
  border: 1px solid var(--accent);
  border-radius: var(--radius);
  cursor: pointer;
}
button.primary:disabled {
  opacity: 0.7;
  cursor: progress;
}
.back {
  display: inline-flex;
  align-items: center;
  min-block-size: 44px;
  color: var(--accent-text);
}
</style>
