<script setup>
import { computed, onMounted, onBeforeUnmount, ref } from 'vue'
import { ElButton } from 'element-plus'

const state = ref('pending')
const reason = ref('')
const checkedAt = ref('')
const checking = computed(() => state.value === 'pending')
const backend = computed(() => ({ pending: '检查中', ok: '正常响应', disconnected: '正常响应', failed: '检查失败' })[state.value])
const database = computed(() => ({ pending: '检查中', ok: '已连接', disconnected: '未连接', failed: '未知' })[state.value])
let active = null

async function checkHealth() {
  if (active) return
  const controller = new AbortController()
  active = controller
  state.value = 'pending'
  reason.value = ''
  const timer = setTimeout(() => controller.abort(), 10000)
  try {
    const response = await fetch('/api/health', {
      method: 'GET', cache: 'no-store', signal: controller.signal,
    })
    const data = await response.json()
    if (controller.signal.aborted) throw new Error()
    if (response.status === 200 && data?.status === 'ok' && data.database === 'connected') {
      state.value = 'ok'
    } else if (response.status === 503 && data?.status === 'error' && data.database === 'disconnected') {
      state.value = 'disconnected'
      reason.value = typeof data.reason === 'string' && data.reason.trim() ? data.reason : '暂时无法连接数据库。'
    } else {
      throw new Error()
    }
  } catch {
    if (active !== controller) return
    state.value = 'failed'
    reason.value = controller.signal.aborted ? '请求超过 10 秒，请重新检查。' : '未收到有效的健康检查响应，请检查后端服务后重试。'
  } finally {
    clearTimeout(timer)
    if (active === controller) {
      checkedAt.value = new Date().toLocaleString('zh-CN', { hour12: false })
      active = null
    }
  }
}

onMounted(checkHealth)
onBeforeUnmount(() => {
  active?.abort()
  active = null
})
</script>

<template>
  <header>
    <svg class="logo" viewBox="0 0 36 36" aria-hidden="true">
      <rect width="36" height="36" rx="10" fill="currentColor" />
      <path d="M8 25V15l5-3v13z" fill="#94caff" />
      <path d="M16 25V10l5-3v18z" fill="white" />
      <path d="M24 25v-8l5-3v11z" fill="#c6e5ff" />
    </svg>
    数据分析系统
    <span class="environment">开发环境</span>
  </header>
  <main>
    <div class="welcome">
      <h1>欢迎使用数据分析系统</h1>
      <p>在这里检查后端服务和数据库的连接状态。</p>
      <svg class="layers" viewBox="0 0 220 156" aria-hidden="true">
        <defs>
          <linearGradient id="tile" x2="0.8" y2="1">
            <stop stop-color="#83c7ff"/><stop offset="1" stop-color="#2962ed"/>
          </linearGradient>
          <path id="deck" d="M104 18Q110 15 116 18L172 46Q179 50 172 54L116 82Q110 85 104 82L48 54Q41 50 48 46Z"/>
        </defs>
        <g fill="none" stroke="#a1c2f7" stroke-linejoin="round">
          <path d="M8 88l102 51 102-51M8 63l102 51 102-51M8 63l102-51 102 51" stroke-dasharray="4 5"/>
          <circle cx="8" cy="88" r="3"/><circle cx="212" cy="63" r="3"/>
        </g>
        <use href="#deck" y="46" fill="#d2e5ff" stroke="#90b8f1"/>
        <use href="#deck" y="25" fill="#a3ccff" stroke="white" stroke-width="2"/>
        <use href="#deck" y="7" fill="#2b5dd0"/>
        <use href="#deck" fill="url(#tile)" stroke="#b6ddff"/>
        <path d="M88 49l16 8m-3-15 22 11m-9-18 27 13" fill="none" stroke="#fff" stroke-linecap="round" stroke-width="6"/>
      </svg>
    </div>
    <section aria-labelledby="panel-title" :class="state">
      <div class="panel-head">
        <h2 id="panel-title">连接状态</h2>
        <ElButton type="primary" :loading="checking" @click="checkHealth">
          <svg v-if="!checking" class="refresh" viewBox="0 0 24 24" aria-hidden="true">
            <path d="M20 10a8.2 8.2 0 1 0-1 6M20 4v6h-6" />
          </svg>
          {{ checking ? '检查中' : '重新检查' }}
        </ElButton>
      </div>
      <div aria-live="polite" aria-atomic="true">
        <div class="row">
          <span class="icon">
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <rect x="3" y="4" width="18" height="6" rx="2" />
              <rect x="3" y="14" width="18" height="6" rx="2" />
              <path d="M7 7h1m-1 10h1" />
            </svg>
          </span>
          后端服务 <span class="status api">{{ backend }}</span>
        </div>
        <div class="row">
          <span class="icon">
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <ellipse cx="12" cy="6" rx="8" ry="3.5" />
              <path d="M4 6v12c0 4.7 16 4.7 16 0V6M4 12c0 4.7 16 4.7 16 0" />
            </svg>
          </span>
          PostgreSQL <span class="status db">{{ database }}</span>
        </div>
        <p v-if="reason" class="reason">{{ reason }}</p>
      </div>
      <footer>最近检查时间 <span>{{ checkedAt || '—' }}</span></footer>
    </section>
  </main>
</template>
