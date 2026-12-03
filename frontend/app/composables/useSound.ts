type Note = { freq: number; at: number; length: number; type?: OscillatorType; volume?: number }

let context: AudioContext | null = null

function audio() {
  if (typeof window === 'undefined') return null
  const Ctor = window.AudioContext || (window as unknown as { webkitAudioContext?: typeof AudioContext }).webkitAudioContext
  if (!Ctor) return null
  context ??= new Ctor()
  if (context.state === 'suspended') context.resume().catch(() => {})
  return context
}

function readMuted() {
  try {
    return localStorage.getItem('tq-muted') === '1'
  } catch {
    return false
  }
}

export function useSound() {
  const muted = useState<boolean>('tq-muted', readMuted)

  function toggle() {
    muted.value = !muted.value
    try {
      localStorage.setItem('tq-muted', muted.value ? '1' : '0')
    } catch {}
  }

  function play(notes: Note[]) {
    if (muted.value) return
    const ctx = audio()
    if (!ctx) return
    const start = ctx.currentTime + 0.01
    for (const note of notes) {
      const osc = ctx.createOscillator()
      const gain = ctx.createGain()
      osc.type = note.type ?? 'sine'
      osc.frequency.value = note.freq
      const begin = start + note.at
      const volume = note.volume ?? 0.15
      gain.gain.setValueAtTime(0.0001, begin)
      gain.gain.exponentialRampToValueAtTime(volume, begin + 0.02)
      gain.gain.exponentialRampToValueAtTime(0.0001, begin + note.length)
      osc.connect(gain).connect(ctx.destination)
      osc.start(begin)
      osc.stop(begin + note.length + 0.05)
    }
  }

  const sounds = {
    pop: () => play([{ freq: 660, at: 0, length: 0.08, type: 'triangle' }]),
    yes: () => play([{ freq: 660, at: 0, length: 0.12 }, { freq: 990, at: 0.1, length: 0.2 }]),
    no: () => play([{ freq: 220, at: 0, length: 0.18, type: 'square', volume: 0.06 }]),
    maybe: () => play([{ freq: 440, at: 0, length: 0.1 }, { freq: 494, at: 0.1, length: 0.1 }, { freq: 440, at: 0.2, length: 0.15 }]),
    hint: () => play([1047, 1319, 1568, 2093].map((freq, i) => ({ freq, at: i * 0.07, length: 0.18, type: 'triangle' as OscillatorType, volume: 0.1 }))),
    win: () => play([
      { freq: 523, at: 0, length: 0.15, type: 'triangle' },
      { freq: 659, at: 0.15, length: 0.15, type: 'triangle' },
      { freq: 784, at: 0.3, length: 0.15, type: 'triangle' },
      { freq: 1047, at: 0.45, length: 0.5, type: 'triangle' },
      { freq: 784, at: 0.45, length: 0.5, type: 'sine', volume: 0.08 },
    ]),
    lose: () => play([
      { freq: 392, at: 0, length: 0.3, type: 'sawtooth', volume: 0.05 },
      { freq: 370, at: 0.3, length: 0.3, type: 'sawtooth', volume: 0.05 },
      { freq: 349, at: 0.6, length: 0.3, type: 'sawtooth', volume: 0.05 },
      { freq: 330, at: 0.9, length: 0.7, type: 'sawtooth', volume: 0.05 },
    ]),
  }

  return { muted, toggle, ...sounds }
}
