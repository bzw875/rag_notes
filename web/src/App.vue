<script setup lang="ts">
import DOMPurify from 'dompurify'
import { marked } from 'marked'
import { computed, onMounted, ref } from 'vue'
import type { AskResponse, ReindexResponse } from './api/client'
import { getHealth, postAsk, postReindex } from './api/client'

marked.setOptions({ gfm: true })

function answerToMarkdown(answer: AskResponse['answer'] | undefined): string {
  if (answer == null) return ''
  if (typeof answer === 'string') return answer.trim()
  const chunks = answer
    .filter((b): b is { type: 'text'; text: string } => b.type === 'text' && typeof b.text === 'string')
    .map((b) => b.text.trim())
    .filter(Boolean)
  return chunks.join('\n\n')
}

function answerThinking(answer: AskResponse['answer'] | undefined): string[] {
  if (answer == null || typeof answer === 'string') return []
  return answer
    .filter(
      (b): b is { type: 'thinking'; thinking: string } =>
        b.type === 'thinking' && typeof (b as { thinking?: string }).thinking === 'string',
    )
    .map((b) => b.thinking)
}

const answerHtml = computed(() => {
  const md = answerToMarkdown(askResult.value?.answer)
  if (!md) return ''
  const raw = marked(md, { async: false })
  return DOMPurify.sanitize(raw)
})

const thinkingBlocks = computed(() => answerThinking(askResult.value?.answer))

const healthOk = ref<boolean | null>(null)
const healthError = ref('')

const reindexLoading = ref(false)
const reindexReset = ref(false)
const reindexResult = ref<ReindexResponse | null>(null)
const reindexError = ref('')

const askQuery = ref('')
const askLoading = ref(false)
const askResult = ref<AskResponse | null>(null)
const askError = ref('')

async function ping() {
  healthError.value = ''
  healthOk.value = null
  try {
    const r = await getHealth()
    healthOk.value = Boolean(r.ok)
  } catch (e) {
    healthOk.value = false
    healthError.value = e instanceof Error ? e.message : String(e)
  }
}

async function runReindex() {
  reindexLoading.value = true
  reindexError.value = ''
  reindexResult.value = null
  try {
    reindexResult.value = await postReindex({ reset_state: reindexReset.value })
  } catch (e) {
    reindexError.value = e instanceof Error ? e.message : String(e)
  } finally {
    reindexLoading.value = false
  }
}

async function runAsk() {
  const q = askQuery.value.trim()
  if (!q) return
  askLoading.value = true
  askError.value = ''
  askResult.value = null
  try {
    askResult.value = await postAsk(q)
  } catch (e) {
    askError.value = e instanceof Error ? e.message : String(e)
  } finally {
    askLoading.value = false
  }
}

onMounted(() => {
  void ping()
})
</script>

<template>
  <div>
    <h1>rag-notes</h1>
    <p class="sub">Vue 3 前端 · 默认通过 <code>/api</code> 代理到本机 FastAPI（8000）</p>

    <section class="panel">
      <h2>服务状态</h2>
      <div class="row">
        <button type="button" class="ghost" @click="ping">检查 /health</button>
        <span v-if="healthOk === true" class="status ok">后端可用</span>
        <span v-else-if="healthOk === false" class="status err">不可用</span>
      </div>
      <p v-if="healthError" class="status err">{{ healthError }}</p>
    </section>

    <section class="panel">
      <h2>索引</h2>
      <div class="row">
        <label class="inline">
          <input v-model="reindexReset" type="checkbox" />
          reset_state（清空本地索引状态后再跑）
        </label>
      </div>
      <button type="button" :disabled="reindexLoading" @click="runReindex">
        {{ reindexLoading ? '索引中…' : 'POST /reindex' }}
      </button>
      <p v-if="reindexError" class="status err">{{ reindexError }}</p>
      <pre v-if="reindexResult" class="out">{{ JSON.stringify(reindexResult, null, 2) }}</pre>
    </section>

    <section class="panel">
      <h2>问答</h2>
      <textarea v-model="askQuery" placeholder="输入问题…" />
      <div class="row" style="margin-top: 0.5rem">
        <button type="button" :disabled="askLoading || !askQuery.trim()" @click="runAsk">
          {{ askLoading ? '生成中…' : 'POST /ask' }}
        </button>
      </div>
      <p v-if="askError" class="status err">{{ askError }}</p>
      <template v-if="askResult">
        <details v-if="thinkingBlocks.length" class="thinking-wrap">
          <summary>推理过程</summary>
          <pre v-for="(t, i) in thinkingBlocks" :key="i" class="thinking">{{ t }}</pre>
        </details>
        <div class="answer md" v-html="answerHtml" />
        <div v-if="askResult.citations?.length" class="cite">
          <h3>引用</h3>
          <ul>
            <li v-for="(c, i) in askResult.citations" :key="i">
              <strong>{{ c.path }}</strong>
              <span v-if="c.heading"> · {{ c.heading }}</span>
              <div v-if="c.snippet" style="opacity: 0.85; margin-top: 0.15rem">{{ c.snippet }}</div>
            </li>
          </ul>
        </div>
      </template>
    </section>
  </div>
</template>
