<script setup lang="ts">
const props = withDefaults(defineProps<{ fire: number; emoji?: string; duration?: number }>(), { emoji: '⭐', duration: 4200 })

type Piece = {
  x: number; y: number; vx: number; vy: number; size: number; spin: number; angle: number
  color: string; emoji: string | null; wobble: number
}

const canvas = ref<HTMLCanvasElement | null>(null)
const COLORS = ['#ffd23f', '#ff5d73', '#22b07d', '#3d8bff', '#b04cf0', '#ff8a3d', '#ffffff']
let frame = 0
let pieces: Piece[] = []
let startedAt = 0

function burst() {
  const el = canvas.value
  if (!el) return
  const ctx = el.getContext('2d')
  if (!ctx) return
  const ratio = window.devicePixelRatio || 1
  el.width = window.innerWidth * ratio
  el.height = window.innerHeight * ratio
  ctx.setTransform(ratio, 0, 0, ratio, 0, 0)
  const calm = window.matchMedia('(prefers-reduced-motion: reduce)').matches
  const count = calm ? 40 : 180
  const w = window.innerWidth
  const h = window.innerHeight
  pieces = Array.from({ length: count }, (_, i) => {
    const fromLeft = i % 2 === 0
    const isEmoji = i % 9 === 0
    return {
      x: fromLeft ? -10 : w + 10,
      y: h * (0.55 + Math.random() * 0.3),
      vx: (fromLeft ? 1 : -1) * (4 + Math.random() * 9),
      vy: -(10 + Math.random() * 12),
      size: isEmoji ? 22 + Math.random() * 14 : 6 + Math.random() * 8,
      spin: (Math.random() - 0.5) * 0.4,
      angle: Math.random() * Math.PI,
      color: COLORS[i % COLORS.length]!,
      emoji: isEmoji ? (i % 18 === 0 ? props.emoji : '⭐') : null,
      wobble: Math.random() * 10,
    }
  })
  startedAt = performance.now()
  cancelAnimationFrame(frame)
  const tick = (now: number) => {
    const elapsed = now - startedAt
    ctx.clearRect(0, 0, w, h)
    const fade = Math.max(0, Math.min(1, (props.duration - elapsed) / 800))
    ctx.globalAlpha = fade
    for (const p of pieces) {
      p.vy += 0.35
      p.vx *= 0.99
      p.x += p.vx + Math.sin((elapsed / 200) + p.wobble)
      p.y += p.vy
      p.angle += p.spin
      ctx.save()
      ctx.translate(p.x, p.y)
      ctx.rotate(p.angle)
      if (p.emoji) {
        ctx.font = `${p.size}px serif`
        ctx.textAlign = 'center'
        ctx.textBaseline = 'middle'
        ctx.fillText(p.emoji, 0, 0)
      } else {
        ctx.fillStyle = p.color
        ctx.fillRect(-p.size / 2, -p.size / 4, p.size, p.size / 2)
      }
      ctx.restore()
    }
    if (elapsed < props.duration) frame = requestAnimationFrame(tick)
    else ctx.clearRect(0, 0, w, h)
  }
  frame = requestAnimationFrame(tick)
}

watch(() => props.fire, (value) => { if (value > 0) burst() })
onBeforeUnmount(() => cancelAnimationFrame(frame))
</script>

<template>
  <canvas ref="canvas" class="confetti" aria-hidden="true" />
</template>

<style scoped>
.confetti { position: fixed; inset: 0; width: 100vw; height: 100vh; pointer-events: none; z-index: 60; }
</style>
