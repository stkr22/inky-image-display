// Image library: searchable, filterable, paginated gallery with a header upload button
// and a multi-select mode for bulk delete / bulk grid assignment.

import { keepPreviousData, useQuery, useQueryClient } from '@tanstack/react-query'
import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ConfirmDialog, Dialog } from '../components/Dialog'
import { Button, Icon, SelectField, TextField } from '../components/fields'
import { useNotify } from '../components/Toast'
import { CreateGroupDialog } from '../components/groups/CreateGroupDialog'
import { GroupsSection } from '../components/groups/GroupsSection'
import { EmptyState, LoadError, MediaImg, PageHeader, Spinner } from '../components/ui'
import { api, type ImageListFilters } from '../lib/api'
import { useAuth } from '../lib/auth'
import { gridsQuery, imageGroupsQuery } from '../lib/queries'
import { imageTitle, mediaUrl, type Grid, type Image } from '../lib/types'

const PAGE_SIZE = 30
const SEARCH_DEBOUNCE_MS = 300
const UNDO_DELETE_MS = 7000

// One entry per source_name the services write: manual uploads (API), the
// Immich/Gemini/Calibre/display-job sync workers, and on-demand generation
// (also 'gemini').
const SOURCE_OPTIONS = [
  { value: '', label: 'All' },
  { value: 'manual', label: 'manual' },
  { value: 'immich', label: 'immich' },
  { value: 'gemini', label: 'gemini' },
  { value: 'calibre', label: 'calibre (bookshelf)' },
  { value: 'display-job', label: 'display-job' },
]

// "3 failed: Sunset, Beach, +1 more" — naming the failures lets the operator
// find the stragglers instead of hunting through the library.
function failureSummary(titles: string[]): string {
  const shown = titles.slice(0, 3).join(', ')
  const extra = titles.length > 3 ? `, +${titles.length - 3} more` : ''
  return `${titles.length} failed: ${shown}${extra}`
}

export function Images() {
  const navigate = useNavigate()
  const notify = useNotify()
  const queryClient = useQueryClient()
  // Guests may browse images only; grids, groups, upload and bulk edits are
  // admin endpoints, so their controls aren't rendered (or fetched) at all.
  const isAdmin = useAuth().role !== 'guest'
  const [source, setSource] = useState('')
  const [gridFilter, setGridFilter] = useState('')
  const [groupFilter, setGroupFilter] = useState('')
  const [orientation, setOrientation] = useState('')
  const [excludedFilter, setExcludedFilter] = useState('')
  const [searchInput, setSearchInput] = useState('')
  const [search, setSearch] = useState('')
  const [offset, setOffset] = useState(0)
  const [selecting, setSelecting] = useState(false)
  const [selected, setSelected] = useState<Set<string>>(new Set())

  useEffect(() => {
    const timer = setTimeout(() => {
      setSearch(searchInput.trim())
      setOffset(0)
    }, SEARCH_DEBOUNCE_MS)
    return () => clearTimeout(timer)
  }, [searchInput])

  const { data: grids } = useQuery({ ...gridsQuery, enabled: isAdmin })
  const { data: groups } = useQuery({ ...imageGroupsQuery, enabled: isAdmin })

  const filters: ImageListFilters = {
    source_name: source || undefined,
    is_portrait: orientation === '' ? undefined : orientation === 'portrait',
    target_grid_id: gridFilter && gridFilter !== '__solo__' ? gridFilter : undefined,
    solo_only: gridFilter === '__solo__' || undefined,
    group_id: groupFilter && !groupFilter.startsWith('__') ? groupFilter : undefined,
    in_group: groupFilter === '__grouped__' ? true : groupFilter === '__ungrouped__' ? false : undefined,
    excluded: excludedFilter === '' ? undefined : excludedFilter === 'excluded',
    search: search || undefined,
    limit: PAGE_SIZE,
    offset,
  }
  const { data, isPending, isError, error, refetch } = useQuery({
    queryKey: ['images', filters],
    queryFn: () => api.listImages(filters),
    placeholderData: keepPreviousData,
  })
  const images = data?.items
  const total = data?.total ?? 0

  // Titles of every image seen so far, so bulk-failure toasts can name items
  // even when the selection spans pages no longer loaded.
  const titlesRef = useRef(new Map<string, string>())
  images?.forEach((img) => titlesRef.current.set(img.id, imageTitle(img)))

  // Deferred bulk delete: selected images are only hidden client-side until
  // the undo window closes, so Undo is a pure no-op (nothing was sent yet).
  const [pendingDeleteIds, setPendingDeleteIds] = useState<ReadonlySet<string>>(new Set())
  const pendingDeleteRef = useRef<{ ids: string[]; timer: ReturnType<typeof setTimeout> } | null>(null)

  const flushPendingDelete = useCallback(async () => {
    const pending = pendingDeleteRef.current
    if (!pending) return
    pendingDeleteRef.current = null
    clearTimeout(pending.timer)
    const results = await Promise.allSettled(pending.ids.map((id) => api.deleteImage(id)))
    const failedIds = pending.ids.filter((_, i) => results[i]?.status === 'rejected')
    if (failedIds.length > 0) {
      const titles = failedIds.map((id) => titlesRef.current.get(id) ?? 'Untitled')
      notify(`${pending.ids.length - failedIds.length} deleted, ${failureSummary(titles)}`, 'warning')
    }
    // Wait for the refetch before un-hiding so successfully deleted images
    // don't flash back into the grid; failures then reappear naturally.
    await queryClient.invalidateQueries({ queryKey: ['images'] })
    setPendingDeleteIds((current) => {
      const next = new Set(current)
      for (const id of pending.ids) next.delete(id)
      return next
    })
  }, [notify, queryClient])

  // Flush on unmount: if the user navigates away mid-undo-window, commit the
  // deletion immediately rather than silently dropping it.
  useEffect(() => {
    return () => {
      void flushPendingDelete()
    }
  }, [flushPendingDelete])

  const scheduleBulkDelete = (ids: string[]) => {
    // One undo window at a time: commit any prior batch before starting a new one.
    void flushPendingDelete()
    const batch = { ids, timer: setTimeout(() => void flushPendingDelete(), UNDO_DELETE_MS) }
    pendingDeleteRef.current = batch
    setPendingDeleteIds((current) => new Set([...current, ...ids]))
    notify(`${ids.length} image(s) deleted`, 'info', {
      durationMs: UNDO_DELETE_MS,
      action: {
        label: 'Undo',
        onClick: () => {
          // A stale toast must not cancel a newer batch.
          if (pendingDeleteRef.current !== batch) return
          clearTimeout(batch.timer)
          pendingDeleteRef.current = null
          setPendingDeleteIds((current) => {
            const next = new Set(current)
            for (const id of batch.ids) next.delete(id)
            return next
          })
        },
      },
    })
  }

  const visibleImages = images?.filter((img) => !pendingDeleteIds.has(img.id))

  const resetAnd = (apply: () => void) => {
    setOffset(0)
    apply()
  }

  const toggleSelected = (id: string) => {
    const next = new Set(selected)
    if (next.has(id)) next.delete(id)
    else next.add(id)
    setSelected(next)
  }

  const exitSelection = () => {
    setSelecting(false)
    setSelected(new Set())
  }

  const gridOptions = [
    { value: '', label: 'All' },
    { value: '__solo__', label: 'Solo (no grid)' },
    ...(grids ?? []).map((g) => ({ value: g.id, label: `Grid: ${g.name}` })),
  ]

  const groupOptions = [
    { value: '', label: 'All' },
    { value: '__grouped__', label: 'In a group' },
    { value: '__ungrouped__', label: 'Not grouped' },
    ...(groups ?? []).map((g) => ({ value: g.id, label: `Group: ${g.name}` })),
  ]
  const groupNameById = new Map((groups ?? []).map((g) => [g.id, g.name]))
  const hasFilters = Boolean(source || gridFilter || groupFilter || orientation || excludedFilter || search)

  // Rendered above and below the gallery so paging doesn't need a scroll
  // back to the top of a 30-image page.
  const pager = (
    <div className="row gap-1 items-center">
      <button
        className="ink-btn ink-btn-flat ink-btn-icon"
        disabled={offset === 0}
        onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}
        aria-label="Previous page"
        title="Previous page"
      >
        <Icon name="chevron_left" />
      </button>
      <span className="ink-small">
        {images && images.length > 0 ? `${offset + 1}–${offset + images.length} of ${total}` : 'No results'}
      </span>
      <button
        className="ink-btn ink-btn-flat ink-btn-icon"
        disabled={offset + PAGE_SIZE >= total}
        onClick={() => setOffset(offset + PAGE_SIZE)}
        aria-label="Next page"
        title="Next page"
      >
        <Icon name="chevron_right" />
      </button>
    </div>
  )

  return (
    <>
      <PageHeader
        eyebrow="Library"
        title="Images"
        actions={
          !isAdmin ? undefined : selecting ? (
            <Button flat onClick={exitSelection}>
              Done
            </Button>
          ) : (
            <>
              <Button ghost icon="checklist" onClick={() => setSelecting(true)}>
                Select
              </Button>
              <Button primary icon="upload" onClick={() => navigate('/images/new')}>
                Upload
              </Button>
            </>
          )
        }
      />

      <div className="row w-full items-end gap-3 wrap">
        <TextField label="Search" placeholder="Title, description, tags…" value={searchInput} onChange={setSearchInput} />
        <SelectField
          label="Source"
          value={source}
          onChange={(v) => resetAnd(() => setSource(v))}
          options={SOURCE_OPTIONS}
        />
        {isAdmin && (
          <>
            <SelectField label="Grid" value={gridFilter} onChange={(v) => resetAnd(() => setGridFilter(v))} options={gridOptions} />
            <SelectField label="Group" value={groupFilter} onChange={(v) => resetAnd(() => setGroupFilter(v))} options={groupOptions} />
          </>
        )}
        <SelectField
          label="Orientation"
          value={orientation}
          onChange={(v) => resetAnd(() => setOrientation(v))}
          options={[
            { value: '', label: 'All' },
            { value: 'landscape', label: 'Landscape only' },
            { value: 'portrait', label: 'Portrait only' },
          ]}
        />
        <SelectField
          label="Rotation"
          value={excludedFilter}
          onChange={(v) => resetAnd(() => setExcludedFilter(v))}
          options={[
            { value: '', label: 'All' },
            { value: 'in', label: 'In rotation' },
            { value: 'excluded', label: 'Excluded' },
          ]}
        />
        <div className="flex-1" />
        {pager}
      </div>

      {isAdmin && (
        <GroupsSection
          groups={groups ?? []}
          grids={grids ?? []}
          onChanged={() => {
            queryClient.invalidateQueries({ queryKey: ['image-groups'] })
            queryClient.invalidateQueries({ queryKey: ['images'] })
          }}
        />
      )}

      {isError && <LoadError what="images" error={error} onRetry={() => refetch()} />}
      {isPending ? (
        <Spinner />
      ) : isError && !data ? null : visibleImages?.length === 0 ? (
        hasFilters ? (
          <EmptyState icon="search_off" title="No images match these filters" hint="Try a different search or reset a filter." />
        ) : (
          <EmptyState
            icon="photo_library"
            title="Your library is empty"
            hint="Upload a photo, generate one, or set up an Immich sync job."
            action={
              isAdmin && (
                <Button primary icon="upload" onClick={() => navigate('/images/new')}>
                  Upload an image
                </Button>
              )
            }
          />
        )
      ) : (
        <div className="ink-gallery">
          {visibleImages?.map((image) => (
            <GalleryTile
              key={image.id}
              image={image}
              groupName={image.group_id ? (groupNameById.get(image.group_id) ?? 'Group') : null}
              selecting={selecting}
              selected={selected.has(image.id)}
              onToggle={() => toggleSelected(image.id)}
            />
          ))}
        </div>
      )}

      {total > PAGE_SIZE && <div className="row w-full justify-end">{pager}</div>}

      {selecting && selected.size > 0 && (
        <BulkActionBar
          selectedIds={[...selected]}
          grids={grids ?? []}
          onDone={exitSelection}
          onScheduleDelete={scheduleBulkDelete}
          titleFor={(id) => titlesRef.current.get(id) ?? 'Untitled'}
        />
      )}

    </>
  )
}

function GalleryTile({
  image,
  groupName,
  selecting,
  selected,
  onToggle,
}: {
  image: Image
  groupName: string | null
  selecting: boolean
  selected: boolean
  onToggle: () => void
}) {
  const body = (
    <>
      <MediaImg src={mediaUrl(image.storage_path, 480)} loading="lazy" alt={imageTitle(image)} />
      <span className="ink-thumb-caption">{imageTitle(image)}</span>
      {groupName ? (
        // Grouped images are out of regular rotation — the group's grid
        // queue shows them instead; say so instead of a bare "Excluded".
        <span className="ink-badge muted ink-thumb-flag" title="Shown via its group's grid queue">
          {groupName}
        </span>
      ) : (
        image.excluded_from_rotation && <span className="ink-badge muted ink-thumb-flag">Excluded</span>
      )}
      {selecting && (
        <span
          className="material-icons"
          style={{
            position: 'absolute',
            top: 8,
            right: 8,
            borderRadius: 999,
            background: selected ? 'var(--ink-accent-solid)' : 'rgba(255,255,255,0.85)',
            color: selected ? 'white' : 'var(--ink-muted)',
            padding: 2,
            fontSize: 18,
          }}
        >
          {selected ? 'check' : 'radio_button_unchecked'}
        </span>
      )}
    </>
  )
  if (selecting) {
    return (
      <div
        className="ink-thumb"
        style={{ position: 'relative', outline: selected ? '2px solid var(--ink-accent)' : 'none' }}
        onClick={onToggle}
        onKeyDown={(e) => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault()
            onToggle()
          }
        }}
        role="checkbox"
        aria-checked={selected}
        aria-label={imageTitle(image)}
        tabIndex={0}
      >
        {body}
      </div>
    )
  }
  return (
    <Link to={`/images/${image.id}`} className="ink-thumb" style={{ position: 'relative' }}>
      {body}
    </Link>
  )
}

// Sticky toolbar shown while a selection exists: bulk delete and bulk
// grid-target assignment (each image is updated/deleted individually; the
// API has no batch endpoint, but N requests is fine at this scale).
function BulkActionBar({
  selectedIds,
  grids,
  onDone,
  onScheduleDelete,
  titleFor,
}: {
  selectedIds: string[]
  grids: Grid[]
  onDone: () => void
  onScheduleDelete: (ids: string[]) => void
  titleFor: (id: string) => string
}) {
  const notify = useNotify()
  const queryClient = useQueryClient()
  const [confirmDelete, setConfirmDelete] = useState(false)
  const [gridDialog, setGridDialog] = useState(false)
  const [groupDialog, setGroupDialog] = useState(false)
  const [targetGrid, setTargetGrid] = useState('')
  const [busy, setBusy] = useState(false)

  // Deletion is deferred to the parent (undo window); nothing is sent here.
  const bulkDelete = () => {
    setConfirmDelete(false)
    onScheduleDelete(selectedIds)
    onDone()
  }

  const bulkSetGrid = async () => {
    setGridDialog(false)
    setBusy(true)
    const body = { target_grid_id: targetGrid || null }
    const results = await Promise.allSettled(selectedIds.map((id) => api.updateImage(id, body)))
    const failedIds = selectedIds.filter((_, i) => results[i]?.status === 'rejected')
    queryClient.invalidateQueries({ queryKey: ['images'] })
    if (failedIds.length === 0) notify(`${selectedIds.length} image(s) updated`, 'positive')
    else notify(`${selectedIds.length - failedIds.length} updated, ${failureSummary(failedIds.map(titleFor))}`, 'warning')
    onDone()
  }

  return (
    <div className="ink-action-bar" style={{ position: 'sticky', bottom: 16, zIndex: 20 }}>
      <span className="ink-small" style={{ marginRight: 'auto' }}>
        {selectedIds.length} selected
      </span>
      <Button ghost icon="grid_view" disabled={busy} onClick={() => setGridDialog(true)}>
        Set grid…
      </Button>
      <Button ghost icon="collections" disabled={busy} onClick={() => setGroupDialog(true)}>
        Group…
      </Button>
      <Button flat danger icon="delete" disabled={busy} onClick={() => setConfirmDelete(true)}>
        Delete
      </Button>

      <ConfirmDialog
        open={confirmDelete}
        message={`Delete ${selectedIds.length} image(s)? This also removes the stored files.`}
        destructive
        confirmLabel="Delete all"
        onConfirm={bulkDelete}
        onCancel={() => setConfirmDelete(false)}
      />
      {groupDialog && (
        <CreateGroupDialog
          selectedIds={selectedIds}
          onClose={() => setGroupDialog(false)}
          onCreated={() => {
            setGroupDialog(false)
            queryClient.invalidateQueries({ queryKey: ['images'] })
            queryClient.invalidateQueries({ queryKey: ['image-groups'] })
            onDone()
          }}
        />
      )}
      <Dialog open={gridDialog} onClose={() => setGridDialog(false)}>
        <h3 className="ink-h3">Set target grid</h3>
        <span className="ink-small">Applies to {selectedIds.length} image(s). "(solo rotation)" clears the assignment.</span>
        <SelectField
          label="Target grid"
          value={targetGrid}
          onChange={setTargetGrid}
          options={[
            { value: '', label: '(solo rotation)' },
            ...grids.map((g) => ({ value: g.id, label: g.name })),
          ]}
        />
        <div className="row w-full justify-end gap-2">
          <Button flat onClick={() => setGridDialog(false)}>
            Cancel
          </Button>
          <Button primary onClick={bulkSetGrid}>
            Apply
          </Button>
        </div>
      </Dialog>
    </div>
  )
}
