// Unified display page: device wall first (what operators come here to act
// on), then grids, then the upcoming schedule queue. The schedule
// auto-refreshes every 15s to match the rotation loop's tick.

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { ConfirmDialog, Dialog } from '../components/Dialog'
import { Button, HelpTip, Icon, IntervalInputs, Switch, TextField, totalSeconds } from '../components/fields'
import { GridLayoutEditor, type LayoutRows } from '../components/GridLayoutEditor'
import { useNotify } from '../components/Toast'
import { Badge, EmptyState, LoadError, MediaImg, PageHeader, Spinner } from '../components/ui'
import { api, DeviceNotConnectedError, errMessage } from '../lib/api'
import { formatDatetime, formatIntervalSeconds, formatRelative, isOverdue, splitHoursMinutes } from '../lib/format'
import { deviceName, imageTitle, mediaUrl, type Device, type DeviceProfile, type Grid, type ScheduleEntry } from '../lib/types'
import { deviceProfilesQuery, devicesQuery, gridsQuery } from '../lib/queries'

export function Displays() {
  return (
    <>
      <DevicesSection />
      <div style={{ height: 32 }} />
      <GridsSection />
      <div style={{ height: 32 }} />
      <ScheduleSection />
    </>
  )
}

// --- Schedule -------------------------------------------------------------

function ScheduleSection() {
  const { data: entries, refetch, isPending, isError, error } = useQuery({
    queryKey: ['schedule'],
    queryFn: () => api.getScheduleUpcoming(20),
    refetchInterval: 15_000,
  })

  return (
    <section className="col w-full gap-3">
      <PageHeader
        eyebrow="Upcoming"
        title="Schedule"
        documentTitle={false}
        actions={
          <Button flat round icon="refresh" title="Refresh" onClick={() => refetch()} />
        }
      />
      <span className="ink-small">
        Ordered by next refresh time. Devices currently driven by a grid are hidden — the grid entry represents them.
      </span>
      {isPending && <Spinner />}
      {isError && <LoadError what="the schedule" error={error} onRetry={() => refetch()} />}
      {entries?.length === 0 && <EmptyState icon="event_busy" title="Nothing scheduled yet" />}
      <div className="col w-full gap-2">
        {entries?.map((entry, index) => <ScheduleRow key={`${entry.kind}-${entry.id}`} position={index + 1} entry={entry} />)}
      </div>
    </section>
  )
}

function ScheduleRow({ position, entry }: { position: number; entry: ScheduleEntry }) {
  const target = entry.kind === 'grid' ? `/grids/${entry.id}` : '/displays'
  const overdue = isOverdue(entry.scheduled_next_at)
  return (
    <Link to={target} className="ink-row-link">
      <span className="ink-numeric ink-hide-narrow" style={{ minWidth: 32, opacity: 0.6 }}>
        #{position}
      </span>
      <Icon name={entry.kind === 'device' ? 'devices' : 'grid_view'} style={{ opacity: 0.7 }} />
      {/* Names wrap instead of truncating: on phones the timestamp column
          used to squeeze every device name down to "inky-…". */}
      <div className="col gap-0 flex-1">
        <span className="ink-body break-words">{entry.name}</span>
        <span className="ink-small">
          {entry.kind}
          {entry.effective_interval_seconds != null
            ? ` · every ${formatIntervalSeconds(entry.effective_interval_seconds)}`
            : ' · daily display'}
        </span>
      </div>
      <div className="col gap-1 items-end" style={{ flexShrink: 0 }}>
        {overdue ? (
          <span title={`Was due ${formatDatetime(entry.scheduled_next_at)}`}>
            <Badge tone="warn">Overdue</Badge>
          </span>
        ) : (
          <span className="ink-body" style={{ fontWeight: 500 }}>
            {formatRelative(entry.scheduled_next_at)}
          </span>
        )}
        <span className="ink-small ink-hide-narrow">
          {overdue ? `due ${formatRelative(entry.scheduled_next_at)}` : formatDatetime(entry.scheduled_next_at)}
        </span>
      </div>
    </Link>
  )
}

// --- Devices ----------------------------------------------------------------

function DevicesSection() {
  const { data: devices, refetch, isPending, isError, error } = useQuery(devicesQuery)
  const { data: profiles } = useQuery(deviceProfilesQuery)
  const { data: settings } = useQuery({ queryKey: ['app-settings'], queryFn: api.getAppSettings })
  const profileById = new Map((profiles ?? []).map((p) => [p.id, p]))
  const online = devices?.filter((d) => d.is_online).length ?? 0

  return (
    <section className="col w-full gap-3">
      <PageHeader
        eyebrow="Wall"
        title="Devices"
        documentTitle="Displays"
        actions={<Button flat round icon="refresh" title="Refresh" onClick={() => refetch()} />}
      />
      {isPending && <Spinner />}
      {isError && <LoadError what="devices" error={error} onRetry={() => refetch()} />}
      {devices && devices.length > 0 && (
        <span className="ink-small">
          {online} of {devices.length} online
        </span>
      )}
      {devices?.length === 0 && (
        <EmptyState
          icon="devices"
          title="No devices registered yet"
          hint="Start a controller on a Raspberry Pi — it registers itself here on first connect."
        />
      )}
      {devices?.map((device) => (
        <DeviceCard
          key={device.id}
          device={device}
          profile={profileById.get(device.device_profile_id)}
          defaultRefreshSeconds={settings?.default_refresh_seconds}
        />
      ))}
    </section>
  )
}

// Only the 13.3" panel has the split-ribbon fault, so the hint sits on those
// cards instead of in a page footnote every operator has to read.
const HALF_SCREEN_FAULT_HINT =
  'If this panel updates only one half of the screen, that is a panel/ribbon hardware fault the controller cannot ' +
  'detect — it will still report the refresh as successful (see docs/refresh-issues.md).'

function DeviceCard({
  device,
  profile,
  defaultRefreshSeconds,
}: {
  device: Device
  profile: DeviceProfile | undefined
  defaultRefreshSeconds: number | undefined
}) {
  const notify = useNotify()
  const queryClient = useQueryClient()
  const [confirmClear, setConfirmClear] = useState(false)
  const [confirmExclude, setConfirmExclude] = useState(false)
  const [scheduleOpen, setScheduleOpen] = useState(false)
  const [renameOpen, setRenameOpen] = useState(false)
  const currentImage = device.current_image

  const refresh = () => queryClient.invalidateQueries({ queryKey: ['devices'] })

  const doNext = async () => {
    try {
      const result = await api.nextImage(device.device_id)
      notify(`Showing: ${result.title || result.image_id}`)
      refresh()
    } catch (err) {
      if (err instanceof DeviceNotConnectedError) notify(`${deviceName(device)} is offline — command dropped`, 'warning')
      else notify(`Next failed: ${errMessage(err)}`, 'negative')
    }
  }

  const doClear = async () => {
    setConfirmClear(false)
    try {
      await api.clearDevice(device.device_id)
      notify(`${deviceName(device)} cleared`, 'positive')
      refresh()
    } catch (err) {
      if (err instanceof DeviceNotConnectedError) notify(`${deviceName(device)} is offline — command dropped`, 'warning')
      else notify(`Clear failed: ${errMessage(err)}`, 'negative')
    }
  }

  const doTogglePin = async () => {
    try {
      await api.updateDevice(device.device_id, { is_pinned: !device.is_pinned })
      notify(device.is_pinned ? 'Rotation resumed' : 'Image pinned — rotation paused', 'positive')
      refresh()
      queryClient.invalidateQueries({ queryKey: ['schedule'] })
    } catch (err) {
      notify(`Pin failed: ${errMessage(err)}`, 'negative')
    }
  }

  // "Don't show again" = exclude from rotation (image stays in the library),
  // then advance so the vetoed picture doesn't linger on the wall.
  const doExcludeCurrent = async () => {
    setConfirmExclude(false)
    if (!currentImage) return
    try {
      await api.updateImage(currentImage.id, { excluded_from_rotation: true })
    } catch (err) {
      notify(`Exclude failed: ${errMessage(err)}`, 'negative')
      return
    }
    notify(`${imageTitle(currentImage)} removed from rotation`, 'positive')
    queryClient.invalidateQueries({ queryKey: ['images'] })
    if (device.is_online && !device.is_pinned) await doNext()
  }

  const profileSummary = profile ? `${profile.name} (${profile.width}x${profile.height})` : '(unknown profile)'
  const isLargePanel = profile?.name.includes('13.3') ?? false
  const nextOverdue = isOverdue(device.scheduled_next_at)
  const refreshLabel =
    device.refresh_interval_seconds != null
      ? formatIntervalSeconds(device.refresh_interval_seconds)
      : defaultRefreshSeconds != null
        ? `${formatIntervalSeconds(defaultRefreshSeconds)} (default)`
        : 'the default interval'

  return (
    <div className="ink-card" style={{ padding: 20, borderRadius: 20, gap: 16 }}>
      <div className="ink-device-summary">
        <div className="col gap-2 ink-device-summary-media">
          {currentImage ? (
            <>
              <MediaImg
                className="ink-device-image"
                style={{ borderRadius: 10 }}
                src={mediaUrl(currentImage.storage_path, 480)}
                loading="lazy"
                alt={imageTitle(currentImage)}
              />
              <span className="ink-small truncate">{imageTitle(currentImage)}</span>
            </>
          ) : (
            <div className="ink-device-image-empty" style={{ borderRadius: 10 }}>
              <span className="ink-small">No image displayed</span>
            </div>
          )}
        </div>
        <div className="col gap-2 ink-device-summary-info">
          <div className="row items-center gap-3 wrap">
            <h3 className="ink-h3 break-words">{deviceName(device)}</h3>
            <Badge tone={device.is_online ? 'ok' : 'warn'}>
              {device.is_online ? 'Online' : `Offline since ${formatDatetime(device.last_seen)}`}
            </Badge>
            {/* A failed refresh is invisible from the online flag alone — a
                stuck display keeps acking and stays "Online". The server
                classifies whether the controller's retry loop should still
                recover it or the failure has outlived the backoff. */}
            {device.refresh_state === 'failed_retrying' && <Badge tone="warn">Refresh failed — retrying</Badge>}
            {device.refresh_state === 'failed_stale' && <Badge tone="danger">Refresh failing — check power</Badge>}
            {device.is_pinned && <Badge tone="accent">Pinned</Badge>}
          </div>
          {device.refresh_state === 'failed_retrying' && (
            <span className="ink-small break-words" style={{ color: 'var(--ink-warn)' }}>
              Last refresh failed{device.last_error_at ? ` ${formatRelative(device.last_error_at)}` : ''}
              {device.last_error ? `: ${device.last_error}` : ''}. The controller retries automatically — this
              usually resolves itself within a few minutes.
            </span>
          )}
          {device.refresh_state === 'failed_stale' && (
            <span className="ink-small break-words" style={{ color: 'var(--ink-danger)' }}>
              Refreshes have kept failing{device.last_error_at ? ` since ${formatDatetime(device.last_error_at)}` : ''}
              {device.last_error ? ` (${device.last_error})` : ''}. Automatic retries have not recovered the panel —
              a latched panel needs its power physically unplugged and reconnected.
            </span>
          )}
          {/* The id is what the controller config and the API use, so keep it
              visible once a friendly name hides it from the heading. */}
          {device.name && <span className="ink-small break-words">ID {device.device_id}</span>}
          <span className="ink-small break-words">{device.room || '(no room)'}</span>
          <span className="ink-small break-words">
            {profileSummary} · {device.display_orientation}
            {isLargePanel && <HelpTip text={HALF_SCREEN_FAULT_HINT} />}
          </span>
          <span className="ink-small break-words">Displayed since {formatDatetime(device.displayed_since)}</span>
          {nextOverdue ? (
            <span className="ink-small break-words" style={{ color: 'var(--ink-warn)' }}>
              Refresh overdue — was due {formatRelative(device.scheduled_next_at)}
              {device.is_online ? '' : '; it runs once the device reconnects'}
            </span>
          ) : (
            <span className="ink-small break-words">
              Next refresh {formatRelative(device.scheduled_next_at)} ({formatDatetime(device.scheduled_next_at)})
            </span>
          )}
          <span className="ink-small break-words">Refreshes every {refreshLabel}</span>
        </div>
      </div>
      <div className="row w-full gap-2 wrap" style={{ borderTop: '1px solid var(--ink-border)', paddingTop: 14 }}>
        <Button
          primary
          icon="skip_next"
          disabled={!device.is_online || device.is_pinned}
          title={!device.is_online ? 'Device is offline' : device.is_pinned ? 'Unpin to rotate' : 'Show the next image now'}
          onClick={doNext}
        >
          Next
        </Button>
        {/* Pinning is a hold on rotation, not a device command, so it works
            regardless of online state. */}
        <Button flat icon={device.is_pinned ? 'lock_open' : 'push_pin'} onClick={doTogglePin}>
          {device.is_pinned ? 'Unpin' : 'Pin'}
        </Button>
        {currentImage && (
          <Button flat icon="visibility_off" onClick={() => setConfirmExclude(true)}>
            Don't show again
          </Button>
        )}
        {/* Schedule editing is independent of online state — operators often
            dial cadence on a device that's currently offline. */}
        <Button flat icon="schedule" onClick={() => setScheduleOpen(true)}>
          Schedule
        </Button>
        <Button flat icon="edit" onClick={() => setRenameOpen(true)}>
          Rename
        </Button>
        <Button
          flat
          danger
          icon="clear"
          disabled={!device.is_online}
          title={device.is_online ? 'Blank the panel' : 'Device is offline'}
          onClick={() => setConfirmClear(true)}
        >
          Clear
        </Button>
        {/* Disabled buttons don't explain themselves (and browsers often
            suppress their tooltips), so say why in plain text. */}
        {(!device.is_online || device.is_pinned) && (
          <span className="ink-disabled-reason" style={{ marginLeft: 'auto' }}>
            <Icon name="info" />
            {!device.is_online ? 'Offline — Next and Clear need a connected device.' : 'Pinned — unpin to resume rotation.'}
          </span>
        )}
      </div>

      <ConfirmDialog
        open={confirmClear}
        message={`Clear the display on ${deviceName(device)}?`}
        destructive
        confirmLabel="Clear"
        onConfirm={doClear}
        onCancel={() => setConfirmClear(false)}
      />
      <ConfirmDialog
        open={confirmExclude}
        message={
          currentImage
            ? `Remove "${imageTitle(currentImage)}" from rotation? It stays in the library and can be re-included from its detail page.`
            : ''
        }
        confirmLabel="Don't show again"
        onConfirm={doExcludeCurrent}
        onCancel={() => setConfirmExclude(false)}
      />
      {scheduleOpen && <ScheduleDialog device={device} onClose={() => setScheduleOpen(false)} onSaved={refresh} />}
      {renameOpen && <RenameDialog device={device} onClose={() => setRenameOpen(false)} onSaved={refresh} />}
    </div>
  )
}

// An empty name sends clear_name so the card falls back to the device id;
// the API rejects names already used by another device (409) and the toast
// shows its message.
function RenameDialog({ device, onClose, onSaved }: { device: Device; onClose: () => void; onSaved: () => void }) {
  const notify = useNotify()
  const queryClient = useQueryClient()
  const [name, setName] = useState(device.name ?? '')
  const [saving, setSaving] = useState(false)

  const submit = async () => {
    const trimmed = name.trim()
    setSaving(true)
    try {
      await api.updateDevice(device.device_id, trimmed ? { name: trimmed } : { clear_name: true })
    } catch (err) {
      notify(`Rename failed: ${errMessage(err)}`, 'negative')
      setSaving(false)
      return
    }
    notify(trimmed ? `Renamed to ${trimmed}` : 'Name removed', 'positive')
    // Names also appear in the schedule and on grid pages.
    queryClient.invalidateQueries({ queryKey: ['schedule'] })
    queryClient.invalidateQueries({ queryKey: ['grids'] })
    onSaved()
    onClose()
  }

  return (
    <Dialog open onClose={onClose}>
      <h3 className="ink-h3">Rename {device.device_id}</h3>
      <form
        className="col gap-3"
        onSubmit={(e) => {
          e.preventDefault()
          submit()
        }}
      >
        <TextField
          label="Name"
          value={name}
          onChange={setName}
          maxLength={64}
          placeholder={device.device_id}
          autoFocus
          help="A friendly name such as “Hallway” or “Frame 3”. Shown instead of the device ID and usable by agents. Leave empty to show the ID again."
        />
        <div className="row w-full justify-end gap-2">
          <Button flat type="button" onClick={onClose}>
            Cancel
          </Button>
          <Button primary type="submit" disabled={saving}>
            Save
          </Button>
        </div>
      </form>
    </Dialog>
  )
}

// "Use default" sends clear_refresh_interval=true so the server resets the
// override to NULL rather than ambiguously storing 0.
function ScheduleDialog({ device, onClose, onSaved }: { device: Device; onClose: () => void; onSaved: () => void }) {
  const notify = useNotify()
  const { data: settings } = useQuery({ queryKey: ['app-settings'], queryFn: api.getAppSettings })
  const defaultLabel = settings ? formatIntervalSeconds(settings.default_refresh_seconds) : 'default'

  const [initialHours, initialMinutes] = splitHoursMinutes(device.refresh_interval_seconds)
  const [useDefault, setUseDefault] = useState(device.refresh_interval_seconds == null)
  const [hours, setHours] = useState<number | ''>(initialHours)
  const [minutes, setMinutes] = useState<number | ''>(initialMinutes)

  const submit = async () => {
    let payload: Record<string, unknown>
    if (useDefault) {
      payload = { clear_refresh_interval: true }
    } else {
      const total = totalSeconds(hours, minutes)
      if (total <= 0) {
        notify('Pick at least 1 minute, or switch to default.', 'warning')
        return
      }
      payload = { refresh_interval_seconds: total }
    }
    try {
      await api.updateDevice(device.device_id, payload)
    } catch (err) {
      notify(`Update failed: ${errMessage(err)}`, 'negative')
      return
    }
    notify('Schedule updated', 'positive')
    onSaved()
    onClose()
  }

  return (
    <Dialog open onClose={onClose}>
      <h3 className="ink-h3">Schedule for {deviceName(device)}</h3>
      <Switch label={`Use default interval (${defaultLabel})`} checked={useDefault} onChange={setUseDefault} />
      <IntervalInputs hours={hours} minutes={minutes} onHours={setHours} onMinutes={setMinutes} disabled={useDefault} />
      <span className="ink-small">Rotation cadence applied after the next refresh tick.</span>
      <div className="row w-full justify-end gap-2">
        <Button flat onClick={onClose}>
          Cancel
        </Button>
        <Button primary onClick={submit}>
          Save
        </Button>
      </div>
    </Dialog>
  )
}

// --- Grids ----------------------------------------------------------------------

function GridsSection() {
  const queryClient = useQueryClient()
  const { data: grids, refetch, isPending, isError, error } = useQuery(gridsQuery)
  const [createOpen, setCreateOpen] = useState(false)

  return (
    <section className="col w-full gap-3">
      <PageHeader
        eyebrow="Wall"
        title="Grids"
        documentTitle={false}
        actions={
          <>
            <Button primary icon="add" onClick={() => setCreateOpen(true)}>
              New grid
            </Button>
            <Button flat round icon="refresh" title="Refresh" onClick={() => refetch()} />
          </>
        }
      />
      {isPending && <Spinner />}
      {isError && <LoadError what="grids" error={error} onRetry={() => refetch()} />}
      {grids?.length === 0 && (
        <EmptyState
          icon="grid_view"
          title="No grids yet"
          hint="Combine several panels into one canvas to show a single image across them."
        />
      )}
      {grids?.map((grid) => <GridRow key={grid.id} grid={grid} />)}
      {createOpen && (
        <CreateGridDialog
          onClose={() => setCreateOpen(false)}
          onCreated={() => queryClient.invalidateQueries({ queryKey: ['grids'] })}
        />
      )}
    </section>
  )
}

function GridRow({ grid }: { grid: Grid }) {
  return (
    <Link to={`/grids/${grid.id}`} className="ink-row-link justify-between" style={{ padding: 20, borderRadius: 20 }}>
      <div className="col gap-0">
        <h3 className="ink-h3">{grid.name}</h3>
        <span className="ink-small">
          {grid.width_cm.toFixed(1)} x {grid.height_cm.toFixed(1)} cm
        </span>
      </div>
      <span className="ink-small">{grid.devices?.length ?? 0} device(s)</span>
    </Link>
  )
}

function CreateGridDialog({ onClose, onCreated }: { onClose: () => void; onCreated: () => void }) {
  const notify = useNotify()
  const { data: devices } = useQuery(devicesQuery)
  const { data: profiles } = useQuery(deviceProfilesQuery)
  const [name, setName] = useState('')
  const [rows, setRows] = useState<LayoutRows>([[]])

  const mutation = useMutation({
    mutationFn: () => api.createGrid({ name, rows: rows.filter((row) => row.length > 0) }),
    onSuccess: () => {
      notify('Grid created', 'positive')
      onCreated()
      onClose()
    },
    onError: (err) => notify(`Create failed: ${errMessage(err)}`, 'negative'),
  })

  const deviceCount = rows.flat().length

  return (
    <Dialog open onClose={onClose}>
      <h3 className="ink-h3">New grid</h3>
      <TextField label="Name" value={name} onChange={setName} />
      <span className="ink-small">
        Arrange the panels as they hang on the wall — size and positions are computed from the device profiles.
      </span>
      <GridLayoutEditor rows={rows} onChange={setRows} devices={devices ?? []} profiles={profiles ?? []} />
      <div className="row w-full justify-end gap-2">
        <Button flat onClick={onClose}>
          Cancel
        </Button>
        <Button primary onClick={() => mutation.mutate()} disabled={mutation.isPending || !name || deviceCount === 0}>
          Create
        </Button>
      </div>
    </Dialog>
  )
}
