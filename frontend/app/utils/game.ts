export type Line = { who: 'you' | 'host'; text: string }

export type Game = {
  id: string
  category: 'animal' | 'food' | 'object' | 'place'
  history: Line[]
  used: number
  max: number
  status: 'playing' | 'won' | 'lost'
  hinted: boolean
  hint_after: number
  hint_ready: boolean
  score: number
  answer: string | null
  answer_id: string | null
}

export type Stats = { played: number; wins: number; points: number; best: number | null }

export type Me = {
  id: string
  email: string
  username: string
  game_tag: string
  avatar: string
  created_at: string
  stats?: Stats
  has_recovery_code?: boolean
  recovery_code?: string
}

export type BoardRow = {
  username: string
  game_tag: string
  avatar: string
  points: number
  wins: number
  played: number
  best: number | null
  rank: number
  me: boolean
}

export type Board = { period: 'all' | 'week'; rows: BoardRow[]; me: BoardRow | null }

export type RecentGame = {
  id: string
  secret_id: string
  answer: string
  category: string
  status: 'won' | 'lost'
  used: number
  hinted: boolean
  score: number
  finished_at: string
}

export const HOST = { name: 'Zippy the Genie', emoji: '🧞' }

export const AVATARS: Record<string, string> = {
  fox: '🦊', owl: '🦉', cat: '🐱', dog: '🐶', panda: '🐼', frog: '🐸',
  unicorn: '🦄', octopus: '🐙', rocket: '🚀', robot: '🤖', dino: '🦕', bee: '🐝',
}

export const SECRET_EMOJI: Record<string, string> = {
  elephant: '🐘', penguin: '🐧', pizza: '🍕', banana: '🍌', bicycle: '🚲',
  guitar: '🎸', umbrella: '☂️', pyramid: '🏜️', moon: '🌙', telescope: '🔭',
}

export const CATEGORIES: Record<string, { emoji: string; label: string; color: string }> = {
  animal: { emoji: '🐾', label: 'an animal', color: '#22b07d' },
  food: { emoji: '🍽️', label: 'a food', color: '#ff8a3d' },
  object: { emoji: '🧸', label: 'an object', color: '#3d8bff' },
  place: { emoji: '🗺️', label: 'a place', color: '#b04cf0' },
}

export const QUICK_QUESTIONS = [
  'Is it alive?',
  'Can you eat it?',
  'Is it bigger than a person?',
  'Can you hold it in your hand?',
  'Is it made by people?',
  'Does it have legs?',
  'Is it found outside?',
  'Is it used for fun?',
]

export const ANSWER_STYLE: Record<string, { label: string; emoji: string; tone: string }> = {
  yes: { label: 'YES!', emoji: '✅', tone: 'yes' },
  no: { label: 'NO', emoji: '❌', tone: 'no' },
  sometimes: { label: 'SOMETIMES', emoji: '🤷', tone: 'maybe' },
  unclear: { label: 'HMM…', emoji: '🤔', tone: 'unclear' },
}

export function avatarOf(key: string | undefined) {
  return (key && AVATARS[key]) || '🙂'
}

export function winTitle(used: number) {
  if (used <= 5) return { title: 'Mind Reader!', emoji: '🧠', stars: 3 }
  if (used <= 10) return { title: 'Super Sleuth!', emoji: '🕵️', stars: 3 }
  if (used <= 15) return { title: 'Great Detective!', emoji: '🔎', stars: 2 }
  return { title: 'Just in time!', emoji: '⏱️', stars: 1 }
}

export function errorMessage(error: unknown) {
  const data = (error as { data?: { detail?: unknown } })?.data
  const detail = data?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) return 'Please check what you typed and try again.'
  const status = (error as { status?: number; statusCode?: number })?.status ?? (error as { statusCode?: number })?.statusCode
  if (status === 502 || status === 503 || status === 504) return 'The game server is not answering. Is the backend running?'
  return 'Something went wrong. Please try again.'
}

export type SetupStatus = {
  needs_setup: boolean
  practice: boolean
  installed: boolean
  key_hint: string | null
  key_source: 'env' | 'settings' | null
  model: string
  email_on: boolean
  email: string | null
  smtp_host: string | null
  smtp_port: number
}

export const MAIL_PROVIDERS: Record<string, { host: string; port: number; name: string }> = {
  'gmail.com': { host: 'smtp.gmail.com', port: 587, name: 'Gmail' },
  'googlemail.com': { host: 'smtp.gmail.com', port: 587, name: 'Gmail' },
  'outlook.com': { host: 'smtp-mail.outlook.com', port: 587, name: 'Outlook' },
  'hotmail.com': { host: 'smtp-mail.outlook.com', port: 587, name: 'Outlook' },
  'live.com': { host: 'smtp-mail.outlook.com', port: 587, name: 'Outlook' },
  'msn.com': { host: 'smtp-mail.outlook.com', port: 587, name: 'Outlook' },
  'yahoo.com': { host: 'smtp.mail.yahoo.com', port: 587, name: 'Yahoo' },
  'ymail.com': { host: 'smtp.mail.yahoo.com', port: 587, name: 'Yahoo' },
  'icloud.com': { host: 'smtp.mail.me.com', port: 587, name: 'iCloud' },
  'me.com': { host: 'smtp.mail.me.com', port: 587, name: 'iCloud' },
}
