// Image detail: preview + edit form + "send to device/grid" dialog.

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { ConfirmDialog, Dialog } from '../components/Dialog'
import { Button, Expansion, NumberField, Switch, TextArea, TextField } from '../components/fields'
import { useNotify } from '../components/Toast'
import { BackLink, Badge, LoadError, MediaImg, PageHeader, Spinner } from '../components/ui'
import { api, ApiError, DeviceNotConnectedError, errMessage } from '../lib/api'
import { useAuth } from '../lib/auth'
import { formatDatetime, isHttpUrl } from '../lib/format'
import { deviceProfilesQuery, devicesQuery, gridsQuery } from '../lib/queries'
import { maxDevicePxcm, recommendedDims } from '../lib/quality'
import { deviceName, einkPreviewUrl, imageTitle, mediaUrl, type Device, type DeviceProfile, type Grid, type Image } from '../lib/types'
import { useUnsavedGuard } from '../lib/useUnsavedGuard'

export function ImageDetail() {
  const { imageId } = useParams<{ imageId: string }>()
  const { data: image, isPending, error } = useQuery({
    queryKey: ['image', imageId],
    queryFn: () => api.getImage(imageId!),
    enabled: Boolean(imageId),
    // The edit form is seeded once per image; a focus refetch couldn't
    // update it anyway.
    refetchOnWindowFocus: false,
  })

  if (isPending) return <Spinner />
  if (error || !image) return <LoadError what="image" error={error} />
  // Keyed on the id so the form seeds from each image exactly once: a
  // background refetch must not overwrite edits in progress.
  return <ImageDetailBody key={image.id} image={image} />
}

function ImageDetailBody({ image }: { image: Image }) {
  const imageId = image.id
  const navigate = useNavigate()
  const notify = useNotify()
  const queryClient = useQueryClient()
  // Guests may look and send to a device, not edit or delete.
  const isAdmin = useAuth().role !== 'guest'

  const { data: books } = useQuery({
    queryKey: ['image-books', imageId],
    queryFn: () => api.getImageBooks(imageId),
  })

  const [title, setTitle] = useState(image.title ?? '')
  const [description, setDescription] = useState(image.description ?? '')
  const [author, setAuthor] = useState(image.author ?? '')
  const [tags, setTags] = useState(image.tags ?? '')
  // Per-image hold: null on the wire means "rotate on the device interval".
  const [holdEnabled, setHoldEnabled] = useState(image.display_duration_seconds != null)
  const [duration, setDuration] = useState<number | ''>(image.display_duration_seconds ?? 3600)
  const [excluded, setExcluded] = useState(image.excluded_from_rotation)
  const [confirmDelete, setConfirmDelete] = useState(false)
  const [sendOpen, setSendOpen] = useState(false)
  // Toggle between the plain photo and the server-side Spectra 6 simulation.
  const [einkPreview, setEinkPreview] = useState(false)

  const saveMutation = useMutation({
    mutationFn: () => {
      if (holdEnabled && (Number(duration) || 0) < 1) {
        return Promise.reject(new ApiError(0, 'Hold time must be at least 1 second.'))
      }
      return api.updateImage(imageId, {
        title: title || null,
        description: description || null,
        author: author || null,
        tags: tags || null,
        display_duration_seconds: holdEnabled ? Number(duration) : null,
        excluded_from_rotation: excluded,
      })
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['images'] })
      queryClient.invalidateQueries({ queryKey: ['image', imageId] })
      notify('Saved', 'positive')
    },
    onError: (err) => notify(`Update failed: ${errMessage(err)}`, 'negative'),
  })

  const deleteMutation = useMutation({
    mutationFn: () => api.deleteImage(imageId),
    onSuccess: () => {
      // Deleting intentionally discards edits — don't prompt on the redirect.
      allowLeave()
      queryClient.invalidateQueries({ queryKey: ['images'] })
      notify('Deleted', 'positive')
      navigate('/images')
    },
    onError: (err) => notify(`Delete failed: ${errMessage(err)}`, 'negative'),
  })

  // Dirty vs the loaded record (refreshed after each save).
  const dirty =
    title !== (image.title ?? '') ||
    description !== (image.description ?? '') ||
    author !== (image.author ?? '') ||
    tags !== (image.tags ?? '') ||
    excluded !== image.excluded_from_rotation ||
    holdEnabled !== (image.display_duration_seconds != null) ||
    (holdEnabled && Number(duration) !== image.display_duration_seconds)
  const allowLeave = useUnsavedGuard(dirty)

  const booksList = books && books.length > 0 && (
    <div className="ink-form-section w-full">
      <span className="ink-eyebrow">Books on this image</span>
      <ol className="ink-small" style={{ margin: 0, paddingLeft: 20 }}>
        {books.map((b) => (
          <li key={b.position}>{b.title}</li>
        ))}
      </ol>
    </div>
  )

  return (
    <>
      <div className="row w-full items-center gap-2">
        <BackLink to="/images" title="Back to library" />
        <PageHeader eyebrow="Image" title={imageTitle(image)} />
        {image.excluded_from_rotation && <Badge tone="muted">Excluded from rotation</Badge>}
      </div>

      <div className="row w-full gap-5 wrap items-start">
        <div className="bento-tile flex-1" style={{ padding: 16, minWidth: 280 }}>
          {/* Reserve the image's own aspect ratio so the tile has its final
              size before the (large, original-resolution) file arrives. */}
          <MediaImg
            src={einkPreview ? einkPreviewUrl(image.id) : mediaUrl(image.storage_path)}
            alt={imageTitle(image)}
            loading="lazy"
            style={{
              width: '100%',
              maxHeight: '72vh',
              objectFit: 'contain',
              borderRadius: 12,
              background: 'var(--ink-field-bg)',
              aspectRatio:
                image.original_width && image.original_height
                  ? `${image.original_width} / ${image.original_height}`
                  : '4 / 3',
            }}
          />
          <div className="row w-full items-center justify-between wrap gap-2">
            <Switch label="E-ink preview" checked={einkPreview} onChange={setEinkPreview} />
            {einkPreview && (
              <span className="ink-small" style={{ opacity: 0.7 }}>
                Simulated Spectra 6 rendering — the same six-ink dither the panel applies.
              </span>
            )}
          </div>
        </div>

        <div className="bento-tile" style={{ padding: 20, width: '100%', maxWidth: 420 }}>
          {isAdmin ? (
            <div className="ink-form-section w-full">
              <span className="ink-eyebrow">Edit</span>
              <TextField label="Title" value={title} onChange={setTitle} />
              <TextArea label="Description" value={description} onChange={setDescription} rows={3} />
              <TextField label="Author" value={author} onChange={setAuthor} />
              <TextField label="Tags (comma-separated)" value={tags} onChange={setTags} />
              {booksList}
              <Switch label="Hold on screen for a custom time" checked={holdEnabled} onChange={setHoldEnabled} />
              {holdEnabled && (
                <>
                  <NumberField label="Hold time (s)" value={duration} onChange={setDuration} min={1} step={1} />
                  <span className="ink-small" style={{ opacity: 0.7 }}>
                    Once shown, this image stays up this long before the device rotates — overriding the device
                    interval for this image only.
                  </span>
                </>
              )}
              <Switch label="Exclude from rotation" checked={excluded} onChange={setExcluded} />
              {excluded && (
                <span className="ink-small" style={{ opacity: 0.7 }}>
                  Never picked automatically (solo or grid). Manual sends still work.
                </span>
              )}
              <Expansion title="Metadata">
                <Metadata image={image} />
              </Expansion>
            </div>
          ) : (
            <div className="ink-form-section w-full">
              <span className="ink-eyebrow">Details</span>
              {image.description && <span className="ink-body">{image.description}</span>}
              {image.author && <span className="ink-small">By {image.author}</span>}
              {booksList}
              <Expansion title="Metadata">
                <Metadata image={image} />
              </Expansion>
            </div>
          )}
        </div>
      </div>

      <div className="ink-action-bar">
        {isAdmin && (
          <Button
            flat
            danger
            icon="delete"
            onClick={() => setConfirmDelete(true)}
            disabled={deleteMutation.isPending}
          >
            Delete
          </Button>
        )}
        <Button ghost={isAdmin} primary={!isAdmin} icon="send" onClick={() => setSendOpen(true)}>
          Send to…
        </Button>
        {isAdmin && (
          <Button primary icon="save" onClick={() => saveMutation.mutate()} disabled={saveMutation.isPending}>
            Save
          </Button>
        )}
      </div>

      <ConfirmDialog
        open={confirmDelete}
        message={`Delete image '${imageTitle(image)}'?`}
        destructive
        confirmLabel="Delete"
        onConfirm={() => {
          setConfirmDelete(false)
          deleteMutation.mutate()
        }}
        onCancel={() => setConfirmDelete(false)}
      />

      {sendOpen && <SendDialog image={image} includeGrids={isAdmin} onClose={() => setSendOpen(false)} />}
    </>
  )
}

function Metadata({ image }: { image: Image }) {
  const rows: Array<[string, string]> = [
    ['ID', image.id],
    ['Source', image.source_name || '?'],
  ]
  if (image.source_id) rows.push(['Source ID', image.source_id])
  if (image.sync_job_name) rows.push(['Sync job', image.sync_job_name])
  rows.push(
    ['Dimensions', `${image.original_width ?? '?'}x${image.original_height ?? '?'}`],
    ['Created', formatDatetime(image.created_at)],
    ['Last displayed', formatDatetime(image.last_displayed_at)],
  )
  return (
    <div className="col w-full gap-2" style={{ padding: '8px 0' }}>
      {rows.map(([label, value]) => (
        <div key={label} className="row w-full items-baseline gap-3">
          <span className="ink-small" style={{ width: 110, flexShrink: 0 }}>
            {label}
          </span>
          <span className="ink-meta-value">{value}</span>
        </div>
      ))}
      {image.source_url && (
        <div className="row w-full items-baseline gap-3">
          <span className="ink-small" style={{ width: 110, flexShrink: 0 }}>
            Source URL
          </span>
          {isHttpUrl(image.source_url) ? (
            <a
              href={image.source_url}
              target="_blank"
              rel="noreferrer"
              className="ink-meta-value"
              style={{ color: 'var(--ink-accent)' }}
            >
              {image.source_url}
            </a>
          ) : (
            <span className="ink-meta-value">{image.source_url}</span>
          )}
        </div>
      )}
    </div>
  )
}

// Pick a device or grid and dispatch this image to it. Exact-size matches
// send as-is; other devices are offered with a "cropped to fit" note and the
// API cover-crops a derived copy server-side (fit=auto) — previously those
// devices were silently hidden, which read as "no compatible devices" with
// no explanation. Grids cover-crop anything that meets the densest member
// device's recommendation.
// Grids are an admin endpoint, so guests (includeGrids=false) only get devices.
function SendDialog({ image, includeGrids, onClose }: { image: Image; includeGrids: boolean; onClose: () => void }) {
  const notify = useNotify()
  const { data: devices } = useQuery(devicesQuery)
  const { data: profiles } = useQuery(deviceProfilesQuery)
  const { data: grids } = useQuery({ ...gridsQuery, enabled: includeGrids })

  const imgW = image.original_width
  const imgH = image.original_height
  const profileById = new Map((profiles ?? []).map((p) => [p.id, p]))

  const isExactMatch = (device: Device): boolean => {
    const profile = profileById.get(device.device_profile_id)
    if (!profile || !imgW || !imgH) return false
    const [targetW, targetH] =
      device.display_orientation === 'portrait' ? [profile.height, profile.width] : [profile.width, profile.height]
    return targetW === imgW && targetH === imgH
  }

  const allDevices = imgW && imgH ? (devices ?? []) : []

  const compatibleGrids = (imgW && imgH ? (grids ?? []) : []).filter((grid) => {
    const maxPxcm = maxDevicePxcm(grid, devices ?? [], profiles ?? [])
    if (maxPxcm == null) return false
    const rec = recommendedDims(grid, maxPxcm)
    return imgW! >= rec.w && imgH! >= rec.h
  })

  const sendToDevice = async (device: Device, exact: boolean) => {
    try {
      await api.displayImage(device.device_id, image.id, exact ? 'exact' : 'auto')
    } catch (err) {
      if (err instanceof DeviceNotConnectedError) {
        notify(`${deviceName(device)} is offline — command dropped`, 'warning')
      } else {
        notify(`Send failed: ${errMessage(err)}`, 'negative')
      }
      return
    }
    notify(exact ? `Sent to ${deviceName(device)}` : `Cropped to fit and sent to ${deviceName(device)}`, 'positive')
    onClose()
  }

  const sendToGrid = async (grid: Grid) => {
    try {
      await api.displayGridImage(grid.id, image.id)
    } catch (err) {
      notify(`Send failed: ${errMessage(err)}`, 'negative')
      return
    }
    notify(`Sent to grid ${grid.name}`, 'positive')
    onClose()
  }

  return (
    <Dialog open onClose={onClose} style={{ width: 'min(760px, 95vw)' }}>
      <div className="col gap-0">
        <span className="ink-eyebrow">Send</span>
        <h3 className="ink-h3">{imageTitle(image)}</h3>
        <span className="ink-small">
          {imgW ?? '?'}x{imgH ?? '?'} · {image.is_portrait ? 'portrait' : 'landscape'}
        </span>
      </div>

      {allDevices.length === 0 && compatibleGrids.length === 0 && (
        <span className="ink-small">No devices or grids available for this image.</span>
      )}

      {allDevices.length > 0 && (
        <>
          <span className="ink-eyebrow" style={{ marginTop: 8 }}>
            Devices
          </span>
          <div className="w-full gap-2" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(220px, 1fr))' }}>
            {allDevices.map((device) => {
              const exact = isExactMatch(device)
              const profile = profileById.get(device.device_profile_id)
              return (
                <DeviceSendCard
                  key={device.id}
                  device={device}
                  profile={profile}
                  exact={exact}
                  onSend={() => sendToDevice(device, exact)}
                />
              )
            })}
          </div>
        </>
      )}

      {compatibleGrids.length > 0 && (
        <>
          <span className="ink-eyebrow" style={{ marginTop: 8 }}>
            Grids
          </span>
          <div className="w-full gap-2" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(220px, 1fr))' }}>
            {compatibleGrids.map((grid) => (
              <div key={grid.id} className="ink-device-card" style={{ padding: 12 }} onClick={() => sendToGrid(grid)}>
                <span style={{ fontSize: 14, fontWeight: 500 }}>{grid.name}</span>
                <span className="ink-small">
                  {Math.round(grid.width_cm)}x{Math.round(grid.height_cm)} cm · {grid.devices?.length ?? 0} device(s)
                </span>
              </div>
            ))}
          </div>
        </>
      )}

      <div className="row w-full justify-end gap-2" style={{ marginTop: 8 }}>
        <Button flat onClick={onClose}>
          Close
        </Button>
      </div>
    </Dialog>
  )
}

function DeviceSendCard({
  device,
  profile,
  exact,
  onSend,
}: {
  device: Device
  profile: DeviceProfile | undefined
  exact: boolean
  onSend: () => void
}) {
  return (
    <div
      className="ink-device-card"
      style={{ padding: 12, opacity: device.is_online ? 1 : 0.55, cursor: device.is_online ? 'pointer' : 'default' }}
      onClick={device.is_online ? onSend : undefined}
    >
      <div className="row items-center justify-between gap-2">
        <span className="truncate" style={{ fontSize: 14, fontWeight: 500, minWidth: 0 }}>{deviceName(device)}</span>
        <Badge tone={device.is_online ? 'ok' : 'muted'}>{device.is_online ? 'Online' : 'Offline'}</Badge>
      </div>
      <span className="ink-small">{device.room || '—'}</span>
      {!exact && profile && (
        <span className="ink-small" style={{ opacity: 0.8 }}>
          Will be cover-cropped to {profile.width}x{profile.height}
        </span>
      )}
      {/* This device's last refresh failed and auto-rotation is paused
          for it — warn before the operator deliberately sends here. */}
      {device.refresh_state === 'failed_retrying' && (
        <div className="row" style={{ marginTop: 4 }}>
          <Badge tone="warn">Refresh failed — retrying</Badge>
        </div>
      )}
      {device.refresh_state === 'failed_stale' && (
        <div className="row" style={{ marginTop: 4 }}>
          <Badge tone="danger">Refresh failing — check power</Badge>
        </div>
      )}
    </div>
  )
}
