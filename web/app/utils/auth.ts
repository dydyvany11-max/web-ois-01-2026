import type { User } from '~/types/api'

export function safeNext(value: unknown): string {
  if (typeof value !== 'string' || !/^\/(?![/\\])/.test(value) || /[\u0000-\u0020\\]/.test(value)) return '/'
  return value
}

export function canManageEvent(user: User | null, clubId: number): boolean {
  return user?.role === 'admin'
    || (user?.role === 'organizer' && user.clubs.some(club => club.id === clubId))
}
