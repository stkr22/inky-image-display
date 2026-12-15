// Design-system composition helpers: bento grid, tiles, stats, badges,
// page headers.

import { useState, type CSSProperties, type ImgHTMLAttributes, type KeyboardEvent, type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { errMessage } from '../lib/api'

export function BentoGrid({ children }: { children: ReactNode }) {
  return <div className="bento-grid">{children}</div>
}

export function Tile({
  span = 'col-span-6',
  rowSpan,
  to,
  onClick,
  children,
  style,
}: {
  span?: string
  rowSpan?: string
  to?: string
  onClick?: () => void
  children: ReactNode
  style?: CSSProperties
}) {
  const classes = ['bento-tile', span]
  if (rowSpan) classes.push(rowSpan)
  if (to || onClick) classes.push('is-clickable')
  if (to) {
    return (
      <Link to={to} className={classes.join(' ')} style={style}>
        {children}
      </Link>
    )
  }
  if (onClick) {
    // A clickable div is invisible to keyboard users; give it button
    // semantics so it's focusable and activates on Enter/Space.
    const onKeyDown = (e: KeyboardEvent<HTMLDivElement>) => {
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault()
        onClick()
      }
    }
    return (
      <div className={classes.join(' ')} onClick={onClick} onKeyDown={onKeyDown} role="button" tabIndex={0} style={style}>
        {children}
      </div>
    )
  }
  return (
    <div className={classes.join(' ')} style={style}>
      {children}
    </div>
  )
}

export function Stat({ label, value, hint }: { label: string; value: string | number; hint?: string }) {
  return (
    <>
      <span className="ink-stat-label">{label}</span>
      <span className="ink-stat-value">{value}</span>
      {hint && <span className="ink-stat-hint">{hint}</span>}
    </>
  )
}

export type BadgeTone = 'ok' | 'warn' | 'muted' | 'accent' | 'danger' | 'neutral'

// Children are optional: the badge always draws its own status dot via CSS,
// so a bare <Badge tone="ok" /> renders as a dot-only pill.
export function Badge({ children, tone = 'neutral' }: { children?: ReactNode; tone?: BadgeTone }) {
  return <span className={`ink-badge ${tone === 'neutral' ? '' : tone}`}>{children}</span>
}

// Browser tab label; React 19 hoists <title> into <head>. When several
// <title>s are mounted the first one wins, so secondary headers on a page
// pass documentTitle={false}.
export function DocumentTitle({ title }: { title: string }) {
  return <title>{`${title} · Inky`}</title>
}

export function PageHeader({
  eyebrow,
  title,
  documentTitle,
  actions,
  children,
}: {
  eyebrow: string
  title: string
  documentTitle?: string | false
  actions?: ReactNode
  children?: ReactNode
}) {
  return (
    <div className="row items-end justify-between w-full wrap gap-3">
      {documentTitle !== false && <DocumentTitle title={documentTitle ?? title} />}
      <div className="col gap-0">
        <span className="ink-eyebrow">{eyebrow}</span>
        <h2 className="ink-h2">{title}</h2>
        {children}
      </div>
      {actions && <div className="row gap-2 items-center">{actions}</div>}
    </div>
  )
}

export function EmptyNote({ children }: { children: ReactNode }) {
  return <span className="ink-empty">{children}</span>
}

// Library images live in S3 and can go missing (bucket wiped, object
// deleted out of band). Without a fallback the browser draws its broken-image
// glyph plus alt text and the tile collapses; this keeps the tile's shape and
// shows a neutral placeholder instead. The failure is tracked per src so a new
// src (e.g. toggling the e-ink preview) gets a fresh attempt.
export function MediaImg({ src, alt, className, style, ...rest }: ImgHTMLAttributes<HTMLImageElement>) {
  const [failedSrc, setFailedSrc] = useState<string | undefined>()
  if (src && failedSrc === src) {
    return (
      <span
        className={`ink-img-fallback ${className ?? ''}`}
        style={style}
        role="img"
        aria-label={alt ? `${alt} (image unavailable)` : 'Image unavailable'}
        title="Image unavailable"
      >
        <span className="material-icons" aria-hidden="true">
          broken_image
        </span>
      </span>
    )
  }
  return <img src={src} alt={alt} className={className} style={style} onError={() => setFailedSrc(src)} {...rest} />
}

// Empty list with an explanation and, where it helps, the action that fills it.
export function EmptyState({
  icon = 'inbox',
  title,
  hint,
  action,
}: {
  icon?: string
  title: string
  hint?: ReactNode
  action?: ReactNode
}) {
  return (
    <div className="ink-empty-state">
      <span className="material-icons" aria-hidden="true">
        {icon}
      </span>
      <span className="ink-empty-state-title">{title}</span>
      {hint && <span className="ink-small">{hint}</span>}
      {action}
    </div>
  )
}

export function Spinner() {
  return (
    <div className="row w-full" style={{ justifyContent: 'center', padding: 32 }}>
      <div className="ink-spinner" />
    </div>
  )
}

export function ErrorNote({ children }: { children: ReactNode }) {
  return <span style={{ color: 'var(--ink-danger)', fontSize: 14 }}>{children}</span>
}

// Inline load-failure note with a retry, so a failed fetch doesn't render as
// an empty list ("No jobs yet") or a blank form.
export function LoadError({ what, error, onRetry }: { what: string; error: unknown; onRetry?: () => void }) {
  return (
    <div className="row items-center gap-2 wrap">
      <ErrorNote>
        Could not load {what}: {errMessage(error)}
      </ErrorNote>
      {onRetry && (
        <button type="button" className="ink-btn ink-btn-flat" onClick={onRetry}>
          Retry
        </button>
      )}
    </div>
  )
}

export function BackLink({ to, title }: { to: string; title: string }) {
  return (
    <Link to={to} className="ink-btn ink-btn-flat ink-btn-icon" title={title} aria-label={title}>
      <span className="material-icons" aria-hidden="true">
        arrow_back
      </span>
    </Link>
  )
}

// Underlined tab strip for in-page sections (tab state lives in the URL, so
// these are buttons, not links). Replaces primary/flat button rows, which made
// the active tab look like the page's main call to action.
export function Tabs<K extends string>({
  tabs,
  active,
  onSelect,
  label,
}: {
  tabs: ReadonlyArray<{ key: K; label: string; icon?: string }>
  active: K
  onSelect: (key: K) => void
  label: string
}) {
  return (
    <div className="ink-tabs" role="tablist" aria-label={label}>
      {tabs.map((tab) => (
        <button
          key={tab.key}
          type="button"
          role="tab"
          aria-selected={tab.key === active}
          className={`ink-tab ${tab.key === active ? 'is-active' : ''}`}
          onClick={() => onSelect(tab.key)}
        >
          {tab.icon && (
            <span className="material-icons" aria-hidden="true">
              {tab.icon}
            </span>
          )}
          {tab.label}
        </button>
      ))}
    </div>
  )
}
