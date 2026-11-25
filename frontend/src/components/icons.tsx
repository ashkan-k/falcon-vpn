import type { ReactNode } from 'react'

const P: Record<string, ReactNode> = {
  grid: <><rect x="3.5" y="3.5" width="7" height="7" rx="1.6" /><rect x="13.5" y="3.5" width="7" height="7" rx="1.6" /><rect x="3.5" y="13.5" width="7" height="7" rx="1.6" /><rect x="13.5" y="13.5" width="7" height="7" rx="1.6" /></>,
  swap: <><path d="M7 4 3.5 7.5 7 11" /><path d="M3.5 7.5H17a3.5 3.5 0 0 1 3.5 3.5v.5" /><path d="m17 20 3.5-3.5L17 13" /><path d="M20.5 16.5H7A3.5 3.5 0 0 1 3.5 13v-.5" /></>,
  store: <><path d="M4 7.5 5.5 3h13L20 7.5" /><path d="M4 7.5h16v3a2.7 2.7 0 0 1-5.3 0 2.7 2.7 0 0 1-5.4 0 2.7 2.7 0 0 1-5.3 0z" /><path d="M5 12.5V21h14v-8.5" /><path d="M9.5 21v-5.5h5V21" /></>,
  bank: <><path d="m3 9 9-5.5L21 9" /><path d="M4.5 9v9M9.5 9v9M14.5 9v9M19.5 9v9" /><path d="M3 18h18M2.5 21h19" /></>,
  shieldAlert: <><path d="M12 3 5 5.8v5.4c0 4.4 2.9 7.6 7 9.3 4.1-1.7 7-4.9 7-9.3V5.8Z" /><path d="M12 8.5v4" /><circle cx="12" cy="15.6" r="0.4" fill="currentColor" /></>,
  users: <><circle cx="9" cy="8" r="3.4" /><path d="M2.8 20c.6-3.4 3.1-5.4 6.2-5.4s5.6 2 6.2 5.4" /><path d="M15.4 4.9a3.4 3.4 0 0 1 0 6.2M18 14.9c1.7.8 3 2.4 3.2 5.1" /></>,
  usersRound: <><circle cx="12" cy="7" r="3" /><path d="M5.5 20c.5-3.6 3.2-6 6.5-6s6 2.4 6.5 6" /><circle cx="5" cy="9" r="2.2" /><circle cx="19" cy="9" r="2.2" /></>,
  key: <><circle cx="8" cy="15.5" r="4.2" /><path d="m11 12.5 8.5-8.5M17 7l2.5 2.5M14 10l2 2" /></>,
  wallet: <><path d="M19 8V6.5A1.5 1.5 0 0 0 17.5 5H5.2A1.7 1.7 0 0 0 3.5 6.7V17.5A1.5 1.5 0 0 0 5 19h12.5A1.5 1.5 0 0 0 19 17.5V8Z" /><path d="M3.5 8h15.5" /><circle cx="15.7" cy="13.5" r="1" fill="currentColor" stroke="none" /></>,
  chart: <><path d="M3.5 3.5v17h17" /><path d="m6.5 15 4-5 3.5 3 4.5-6.5" /></>,
  ticket: <><path d="M3 8a2 2 0 0 0 2-2h14a2 2 0 0 0 2 2v3a2 2 0 0 0 0 2v3a2 2 0 0 0-2 2H5a2 2 0 0 0-2-2v-3a2 2 0 0 0 0-2Z" /><path d="M14 6v2.2M14 11v2M14 16v2" strokeDasharray="0.1 3.2" strokeLinecap="round" /></>,
  book: <><path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H20v15H6.5A2.5 2.5 0 0 0 4 20.5Z" /><path d="M4 20.5V5.5M20 18v3H6.5" /></>,
  layout: <><rect x="3.5" y="4" width="17" height="16" rx="2" /><path d="M3.5 9.5h17M9.5 9.5V20" /></>,
  megaphone: <><path d="M3.5 10.5v3.5l3 .5 9 4V6l-9 4Z" /><path d="M6.5 14.7V18a1.5 1.5 0 0 0 1.5 1.5h1A1.5 1.5 0 0 0 10.5 18v-2M18.5 10a2.7 2.7 0 0 1 0 4" /></>,
  help: <><circle cx="12" cy="12" r="8.5" /><path d="M9.5 9.3A2.6 2.6 0 0 1 12 7.5c1.4 0 2.5 1 2.5 2.3 0 1.7-2.5 2-2.5 3.7" /><circle cx="12" cy="16.6" r="0.45" fill="currentColor" /></>,
  bell: <><path d="M18 10a6 6 0 1 0-12 0c0 5-2 6-2 6h16s-2-1-2-6" /><path d="M10 19.5a2.2 2.2 0 0 0 4 0" /></>,
  listLog: <><path d="M8 6h12M8 12h12M8 18h12" /><circle cx="4" cy="6" r="0.8" fill="currentColor" stroke="none" /><circle cx="4" cy="12" r="0.8" fill="currentColor" stroke="none" /><circle cx="4" cy="18" r="0.8" fill="currentColor" stroke="none" /></>,
  eye: <><path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12Z" /><circle cx="12" cy="12" r="3" /></>,
  lock: <><rect x="5" y="10.5" width="14" height="10" rx="2" /><path d="M8 10.5V7.5a4 4 0 0 1 8 0v3" /><circle cx="12" cy="15.5" r="1.2" fill="currentColor" stroke="none" /></>,
  monitor: <><rect x="3" y="4" width="18" height="12.5" rx="2" /><path d="M9 20.5h6M12 16.5v4" /></>,
  globe: <><circle cx="12" cy="12" r="8.5" /><path d="M3.5 12h17M12 3.5c2.6 2.3 4 5.2 4 8.5s-1.4 6.2-4 8.5c-2.6-2.3-4-5.2-4-8.5s1.4-6.2 4-8.5Z" /></>,
  folder: <><path d="M3.5 6.5A2 2 0 0 1 5.5 4.5h4l2 2.5h7a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2Z" /></>,
  db: <><ellipse cx="12" cy="5.5" rx="8" ry="3" /><path d="M4 5.5v6.5c0 1.7 3.6 3 8 3s8-1.3 8-3V5.5" /><path d="M4 12v6.5c0 1.7 3.6 3 8 3s8-1.3 8-3V12" /></>,
  gear: <><circle cx="12" cy="12" r="3.2" /><path d="M12 2.8 13.5 5h2.6l.8 2.4 2.4 1v2.6l2 1.7-1 2.4-1.9 1.6.3 2.6-2.4 1-1.9 1.8-2.4-.8-2.4.8-1.9-1.8-2.4-1 .3-2.6L2.8 15l1-2.4v-2.6l2.4-1L7 6.6 9.4 5h2.6Z" transform="scale(0.92) translate(1 1)" /></>,
  mail: <><rect x="3" y="5" width="18" height="14" rx="2" /><path d="m3.5 7 8.5 6 8.5-6" /></>,
  sms: <><path d="M21 12a8.5 8.5 0 0 1-12.4 7.5L3 21l1.6-5.4A8.5 8.5 0 1 1 21 12Z" /><path d="M8 10.5h8M8 14h5" /></>,
  phone: <><path d="M6.2 3.5h3l1.5 4-2 1.4a12.5 12.5 0 0 0 5.4 5.4l1.4-2 4 1.5v3a2 2 0 0 1-2.2 2A16.8 16.8 0 0 1 4.2 5.7a2 2 0 0 1 2-2.2Z" /></>,
  headset: <><path d="M4 13v-1a8 8 0 0 1 16 0v1" /><rect x="2.5" y="12" width="4" height="7" rx="1.6" /><rect x="17.5" y="12" width="4" height="7" rx="1.6" /><path d="M19.5 19c0 1.7-1.6 2.5-4.5 2.5H12" /></>,
  keypad: <><circle cx="6" cy="5.5" r="1.3" /><circle cx="12" cy="5.5" r="1.3" /><circle cx="18" cy="5.5" r="1.3" /><circle cx="6" cy="12" r="1.3" /><circle cx="12" cy="12" r="1.3" /><circle cx="18" cy="12" r="1.3" /><circle cx="6" cy="18.5" r="1.3" /><circle cx="12" cy="18.5" r="1.3" /><circle cx="18" cy="18.5" r="1.3" /></>,
  star: <><path d="m12 3.5 2.6 5.4 5.9.8-4.3 4.1 1 5.9-5.2-2.8-5.2 2.8 1-5.9L3.5 9.7l5.9-.8Z" /></>,
  smile: <><circle cx="12" cy="12" r="8.5" /><path d="M8.5 14.5a4.5 4.5 0 0 0 7 0" /><circle cx="9" cy="9.5" r="0.5" fill="currentColor" /><circle cx="15" cy="9.5" r="0.5" fill="currentColor" /></>,
  frown: <><circle cx="12" cy="12" r="8.5" /><path d="M8.5 16a4.5 4.5 0 0 1 7 0" /><circle cx="9" cy="9.5" r="0.5" fill="currentColor" /><circle cx="15" cy="9.5" r="0.5" fill="currentColor" /></>,
  clock: <><circle cx="12" cy="12" r="8.5" /><path d="M12 7v5.2l3.4 2" /></>,
  stopwatch: <><circle cx="12" cy="13.5" r="7.5" /><path d="M12 13.5V9.5M9 2.5h6M12 2.5v3.5M18.5 7l1.5-1.5" /></>,
  workflow: <><rect x="3" y="4" width="6" height="5" rx="1.2" /><rect x="15" y="4" width="6" height="5" rx="1.2" /><rect x="9" y="15" width="6" height="5" rx="1.2" /><path d="M6 9v3h12V9M12 12v3" /></>,
  target: <><circle cx="12" cy="12" r="8.5" /><circle cx="12" cy="12" r="4.5" /><circle cx="12" cy="12" r="0.7" fill="currentColor" /></>,
  send: <><path d="M20.5 3.5 3.5 10l6.5 2.5L12.5 19Z" /><path d="M20.5 3.5 10 12.5" /></>,
  qr: <><rect x="3.5" y="3.5" width="7" height="7" rx="1" /><rect x="13.5" y="3.5" width="7" height="7" rx="1" /><rect x="3.5" y="13.5" width="7" height="7" rx="1" /><path d="M13.5 13.5h3v3h-3zM17.5 17.5h3v3h-3z" /></>,
  print: <><path d="M7 8V3.5h10V8" /><rect x="3.5" y="8" width="17" height="8.5" rx="1.5" /><path d="M7 13.5h10V21H7Z" /></>,
  sparkle: <><path d="M12 3c.7 4.4 2.6 6.3 7 7-4.4.7-6.3 2.6-7 7-.7-4.4-2.6-6.3-7-7 4.4-.7 6.3-2.6 7-7Z" /><path d="M19 15.5c.3 1.8 1 2.6 2.8 2.9-1.8.3-2.5 1.1-2.8 2.9-.3-1.8-1-2.6-2.8-2.9 1.8-.3 2.5-1.1 2.8-2.9Z" /></>,
  archive: <><rect x="3.5" y="4" width="17" height="5" rx="1" /><path d="M5.5 9v10a1.5 1.5 0 0 0 1.5 1.5h10A1.5 1.5 0 0 0 18.5 19V9M10 13h4" /></>,
  history: <><path d="M4 6.5A8.5 8.5 0 1 1 3.5 12" /><path d="M4 3.5V8h4.5" /><path d="M12 8v4.5l3 1.8" /></>,
  file: <><path d="M6 3h8l4 4v14H6Z" /><path d="M14 3v4h4M9.5 12h5M9.5 16h5" /></>,
  wifi: <><path d="M3 9.5a13 13 0 0 1 18 0" /><path d="M6.5 13a8 8 0 0 1 11 0" /><path d="M9.7 16.3a3.5 3.5 0 0 1 4.6 0" /><circle cx="12" cy="19.3" r="0.7" fill="currentColor" /></>,
  building: <><rect x="4.5" y="3.5" width="15" height="17" rx="1.5" /><path d="M8.5 7.5h2M13.5 7.5h2M8.5 11.5h2M13.5 11.5h2M8.5 15.5h2M13.5 15.5h2M10 20.5v-3h4v3" /></>,
  verify: <><path d="m12 2.5 2.2 1.7 2.8-.2 1 2.6 2.3 1.6-.8 2.7.8 2.7-2.3 1.6-1 2.6-2.8-.2L12 20.5l-2.2-1.7-2.8.2-1-2.6-2.3-1.6.8-2.7-.8-2.7 2.3-1.6 1-2.6 2.8.2Z" /><path d="m8.8 12 2.2 2.2 4.2-4.4" /></>,
  play: <><path d="M8 5.5v13l10-6.5Z" /></>,
  pause: <><rect x="7" y="5" width="3.5" height="14" rx="1" /><rect x="13.5" y="5" width="3.5" height="14" rx="1" /></>,
  download: <><path d="M12 4v11M7.5 11 12 15.5 16.5 11" /><path d="M4.5 19.5h15" /></>,
  upload: <><path d="M12 15V4M7.5 8.5 12 4l4.5 4.5" /><path d="M4.5 19.5h15" /></>,
  filter: <><path d="M4 5.5h16l-6.2 7.2V19l-3.6-2v-4.3Z" /></>,
  refresh: <><path d="M20 8a8.5 8.5 0 1 0 .5 4.5" /><path d="M20.5 3.5V8H16" /></>,
  plus: <><path d="M12 5v14M5 12h14" /></>,
  pen: <><path d="M14.5 5 19 9.5 8.5 20H4v-4.5Z" /><path d="m12.5 7 4.5 4.5" /></>,
  trash: <><path d="M4.5 6.5h15M9.5 6.5V4.8A1.3 1.3 0 0 1 10.8 3.5h2.4a1.3 1.3 0 0 1 1.3 1.3v1.7M6.5 6.5 7.3 20h9.4l.8-13.5" /><path d="M10 10.5v6M14 10.5v6" /></>,
  x: <><path d="M6 6l12 12M18 6 6 18" /></>,
  check: <><path d="m4.5 12.5 5 5L19.5 7" /></>,
  chevD: <><path d="m6 9.5 6 6 6-6" /></>,
  chevS: <><path d="M9.5 6l6 6-6 6" /></>,
  dots: <><circle cx="5" cy="12" r="1" fill="currentColor" /><circle cx="12" cy="12" r="1" fill="currentColor" /><circle cx="19" cy="12" r="1" fill="currentColor" /></>,
  calendar: <><rect x="3.5" y="5" width="17" height="16" rx="2" /><path d="M8 3v4M16 3v4M3.5 10h17" /></>,
  copy: <><rect x="8.5" y="8.5" width="12" height="12" rx="2" /><path d="M5.5 15.5h-1a1.5 1.5 0 0 1-1.5-1.5V5A1.5 1.5 0 0 1 4.5 3.5h9A1.5 1.5 0 0 1 15 5v1" /></>,
  alertTri: <><path d="M12 4 2.8 19.5h18.4Z" /><path d="M12 10v4" /><circle cx="12" cy="16.8" r="0.45" fill="currentColor" /></>,
  info: <><circle cx="12" cy="12" r="8.5" /><path d="M12 11v5" /><circle cx="12" cy="8" r="0.5" fill="currentColor" /></>,
  menu: <><path d="M4 6.5h16M4 12h16M4 17.5h16" /></>,
  shield: <><path d="M12 3 5 5.8v5.4c0 4.4 2.9 7.6 7 9.3 4.1-1.7 7-4.9 7-9.3V5.8Z" /><path d="m8.8 12 2.2 2.2 4.2-4.4" /></>,
  card: <><rect x="3" y="5.5" width="18" height="13" rx="2" /><path d="M3 10h18M7 14.5h4" /></>,
  logout: <><path d="M14 4h4.5A1.5 1.5 0 0 1 20 5.5v13a1.5 1.5 0 0 1-1.5 1.5H14" /><path d="M9 8l-4.5 4L9 16M4.5 12H15" /></>,
  search: <><circle cx="10.5" cy="10.5" r="6.5" /><path d="m15.5 15.5 5 5" /></>,
  sun: <><circle cx="12" cy="12" r="4" /><path d="M12 2.5v2.2M12 19.3v2.2M2.5 12h2.2M19.3 12h2.2M5 5l1.6 1.6M17.4 17.4 19 19M19 5l-1.6 1.6M6.6 17.4 5 19" /></>,
  moon: <><path d="M20.5 14.5A8.5 8.5 0 0 1 9.5 3.5a8.5 8.5 0 1 0 11 11Z" /></>,
  dirToggle: <><path d="M4 7.5h16M4 7.5 7 4.5M4 7.5 7 10.5M20 16.5H4M20 16.5 17 13.5M20 16.5 17 19.5" /></>,
  note: <><path d="M6 3h12v18l-2.4-1.6L13.2 21l-2.4-1.6L8.4 21 6 19.4V3Z" /><path d="M9 8h6M9 12h6M9 16h3.5" /></>,
  battery: <><rect x="2.5" y="7" width="17" height="10" rx="2" /><path d="M22 10v4" /><rect x="5" y="9.5" width="10" height="5" rx="1" fill="currentColor" stroke="none" /></>,
}

export type IconName = keyof typeof P

export function Icon({ n, s = 20, c = '', sw = 1.7 }: { n: IconName; s?: number; c?: string; sw?: number }) {
  return (
    <svg
      width={s}
      height={s}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={sw}
      strokeLinecap="round"
      strokeLinejoin="round"
      className={c}
      aria-hidden="true"
    >
      {P[n]}
    </svg>
  )
}
