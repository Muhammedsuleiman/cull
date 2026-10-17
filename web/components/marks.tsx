/* The china-marker marks from design/DESIGN.md section 5. Paths must stay exactly as written there
   (they are also MARK, ICON, STRIKE, RING_BIG and LOGO_RING in demo/score.py). */
import type { Mark as MarkKind } from '@/lib/report';

export const RING_PATH = 'M14 40 C 8 18, 36 5, 60 6 C 86 8, 98 24, 94 42 C 89 60, 56 68, 30 63 C 10 58, 3 44, 10 28 C 14 20, 22 14, 30 11';
export const CROSS_PATH = 'M10 8 C 35 26, 62 46, 92 64 M 90 6 C 62 26, 36 46, 8 63';
export const QUESTION_PATH = 'M78 20 C 78 10, 94 8, 94 19 C 94 27, 86 28, 86 35 M 86 43 L 86 44';
export const LOGO_RING_PATH = 'M8 22 C 6 8, 40 3, 64 4 C 88 6, 98 14, 94 26 C 88 36, 50 39, 24 35 C 8 32, 4 24, 12 14';

const FRAME_PATH: Record<MarkKind, string> = { real: RING_PATH, fake: CROSS_PATH, check: QUESTION_PATH };

/** The mark drawn over a frame on the contact sheet. */
export function FrameMark({ kind }: { kind: MarkKind }) {
  return (
    <svg className="mark" viewBox="0 0 100 70" preserveAspectRatio="none" aria-hidden="true" focusable="false">
      <path d={FRAME_PATH[kind]} vectorEffect="non-scaling-stroke" />
    </svg>
  );
}

/** The small mark beside counts and group headings. */
export function Icon({ kind }: { kind: MarkKind }) {
  return (
    <svg className="ico" viewBox="0 0 26 22" aria-hidden="true" focusable="false">
      {kind === 'real' && <ellipse cx="13" cy="11" rx="11" ry="8.5" transform="rotate(-8 13 11)" />}
      {kind === 'check' && <path d="M8 7 C 8 2, 18 1, 18 7 C 18 11, 13 11, 13 15 M13 19.5 L13 20" />}
      {kind === 'fake' && <path d="M4 3 L 22 19 M 22 3 L 4 19" />}
    </svg>
  );
}

/** The hand-drawn strike through the platforms' cost per inquiry. */
export function Strike() {
  return (
    <svg className="strike" viewBox="0 0 100 20" preserveAspectRatio="none" aria-hidden="true" focusable="false">
      <path d="M2 14 C 30 9, 60 7, 98 4" vectorEffect="non-scaling-stroke" />
    </svg>
  );
}

/** The big ring around the cost per real lead. */
export function BigRing() {
  return (
    <svg className="ring" viewBox="0 0 100 70" preserveAspectRatio="none" aria-hidden="true" focusable="false">
      <path d={RING_PATH} vectorEffect="non-scaling-stroke" />
    </svg>
  );
}

/** The ring around the wordmark and around "real?" in the H1. */
export function LogoRing() {
  return (
    <svg viewBox="0 0 100 40" preserveAspectRatio="none" aria-hidden="true" focusable="false">
      <path d={LOGO_RING_PATH} vectorEffect="non-scaling-stroke" />
    </svg>
  );
}

/** "Cull" with its red ring. */
export function Logo({ href, srText }: { href: string; srText?: string }) {
  return (
    <a className="logo" href={href}>
      Cull
      <LogoRing />
      {srText ? <span className="sr">{srText}</span> : null}
    </a>
  );
}
