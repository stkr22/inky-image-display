# Configuration

All configuration is via environment variables. The controller additionally supports a YAML file for structured settings.

## API (`inky-image-display-api`)

All variables are prefixed with `API_`.

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `API_DATABASE_PATH` | Yes | — | Path to the SQLite database file, e.g. `/data/inky.db` |
| `API_S3_ENDPOINT` | Yes | — | S3 endpoint **used by the API itself**, e.g. `garage.storage.svc:3900` (typically an internal/cluster address). Unless `API_DEVICE_S3_ENDPOINT` is set, this value is also handed to controllers, in which case it must be reachable from outside the cluster. |
| `API_S3_WRITER_ACCESS_KEY` | Yes | — | Write-access S3 key (for image upload) |
| `API_S3_WRITER_SECRET_KEY` | Yes | — | Write-access S3 secret |
| `API_S3_READER_ACCESS_KEY` | Yes | — | Read-only S3 key (sent to controllers on registration) |
| `API_S3_READER_SECRET_KEY` | Yes | — | Read-only S3 secret |
| `API_S3_BUCKET` | No | `inky-images` | S3 bucket name |
| `API_S3_SECURE` | No | `false` | Use HTTPS for the API's own S3 connection |
| `API_S3_REGION` | No | — | S3 region (omit for MinIO/Garage) |
| `API_DEVICE_S3_ENDPOINT` | No | `API_S3_ENDPOINT` | S3 endpoint **handed to controllers** in the registration response (typically the public/ingress address). Only the network path differs — bucket, region and object keys are shared with the API's own connection. |
| `API_DEVICE_S3_SECURE` | No | `API_S3_SECURE` | Whether controllers should reach S3 over HTTPS. |
| `API_DEFAULT_DISPLAY_DURATION` | No | `3600` | Default image display duration (seconds) |
| `API_REFRESH_ERROR_BACKOFF_SECONDS` | No | `900` | How long a device's failed-refresh ack blocks automatic dispatch (rotation, grids, display jobs, GenAI). Once the recorded error is older than this, dispatch resumes on its own — bounds the halt when the controller restarted (its in-memory retry is gone) or its success ack was lost. See [refresh-issues.md](refresh-issues.md). |
| `API_MQTT_HOST` | Yes | — | MQTT broker hostname **used by the API itself** (typically an internal/cluster address) |
| `API_MQTT_PORT` | No | `1883` | MQTT broker port |
| `API_MQTT_USERNAME` | No | — | MQTT username |
| `API_MQTT_PASSWORD` | No | — | MQTT password |
| `API_MQTT_TLS` | No | `false` | Use TLS for the broker connection |
| `API_MQTT_TRANSPORT` | No | `tcp` | `tcp` or `websockets` (use ws to tunnel via HTTP(S) ingress) |
| `API_MQTT_WEBSOCKET_PATH` | No | `/mqtt` | HTTP path the broker serves WS on (when `transport=websockets`) |
| `API_MQTT_CLIENT_ID` | No | `inky-api` | MQTT client identifier |
| `API_MQTT_KEEP_ALIVE` | No | `30` | MQTT keep-alive interval (seconds) |
| `API_DEVICE_MQTT_HOST` | Yes | — | MQTT broker hostname **handed to controllers** in the registration response (typically the public/ingress address) |
| `API_DEVICE_MQTT_PORT` | No | `1883` | Port advertised to controllers |
| `API_DEVICE_MQTT_USERNAME` | No | — | MQTT username for controllers (use a separate, ACL-restricted account) |
| `API_DEVICE_MQTT_PASSWORD` | No | — | MQTT password for controllers |
| `API_DEVICE_MQTT_TLS` | No | `false` | Whether controllers should connect with TLS |
| `API_DEVICE_MQTT_TRANSPORT` | No | `tcp` | `tcp` or `websockets` for the controller connection |
| `API_DEVICE_MQTT_WEBSOCKET_PATH` | No | `/mqtt` | HTTP path controllers use for MQTT-over-WebSockets |
| `API_DEVICE_MQTT_KEEP_ALIVE` | No | `30` | MQTT keep-alive interval advertised to controllers |
| `API_GEMINI_API_KEY` | No | — | Google Generative AI key. Required only for `POST /api/genai/generate`; leave unset to disable on-demand generation (returns 503). |
| `API_IMAGE_PROCESS_CONCURRENCY` | No | `2` | How many `POST /api/images/process` decodes may run at once. Each in-flight call holds a display-sized raster, so this is a memory ceiling, not a throughput knob — the sync workers fan out across parallel jobs, and uncapped they stack decodes until the container is OOM-killed. Excess requests queue. Raise the container memory limit before raising this. |
| `API_IMMICH_BASE_URL` | No | — | Immich base URL for the read-only browse proxy (`GET /api/immich/albums`, `/people`, `/tags`) that powers name-based sync-job filter pickers in the UI. Leave unset to disable (returns 503; the UI falls back to raw-ID inputs). |
| `API_IMMICH_API_KEY` | No | — | Immich API key for the browse proxy. Use the same values the sync service is configured with. Immich API keys carry granular permissions: the proxy needs `album.read`, `person.read` and `tag.read` (or "All"). A key missing one of these makes only that picker fail — the UI then shows a lookup error on the affected field and falls back to raw-ID input. |
| `API_IMMICH_TIMEOUT_SECONDS` | No | `20.0` | Timeout for Immich browse-proxy requests (seconds). |
| `API_MAX_UPLOAD_BYTES` | No | `52428800` (50 MB) | Largest file accepted by `POST /api/images` (manual upload); bigger uploads get `413`. The upload is held in memory and decoded, so this bounds a single request's footprint. |
| `API_MEDIA_CACHE_MAX_AGE` | No | `86400` | `Cache-Control: max-age` for `/media` responses (originals and thumbnails). |
| `API_MEDIA_THUMBNAIL_CONCURRENCY` | No | `4` | How many `/media?w=` thumbnails may be generated at once. Each in-flight generation holds a decoded raster, so this is a memory ceiling, not a latency knob — excess requests queue rather than pile up. Raise the container memory limit before raising this. |
| `API_NOTIFY_URL` | No | — | Push-notification endpoint for refresh-health transitions (a panel entering/leaving the failed state). The URL is POSTed a plain-text body with a `Title` header — the [ntfy.sh](https://ntfy.sh) convention (e.g. `https://ntfy.sh/my-inky-topic`), which most generic webhook receivers also accept. Best-effort: delivery failures are logged, never block ack processing. Unset disables pushes. |
| `API_WEB_DIST_PATH` | No | — | Directory containing the built React frontend (`packages/web/dist`). When set, the API serves it with an SPA fallback; when unset the API is headless. |
| `API_OIDC_ISSUER` | No | — | OIDC issuer URL (e.g. your Zitadel instance). Setting this together with `API_OIDC_CLIENT_ID` **turns auth enforcement on**; unset, the app keeps the historical open trusted-LAN behaviour. See [auth.md](auth.md). |
| `API_OIDC_CLIENT_ID` | No | — | OIDC client id of the app registered at the issuer. |
| `API_OIDC_CLIENT_SECRET` | No | — | Only for a confidential OIDC client. Omit for a public client with PKCE (recommended). |
| `API_OIDC_SCOPES` | No | `openid profile email` | Scopes requested during sign-in. |
| `API_PUBLIC_BASE_URL` | When OIDC enabled | — | External base URL of the deployment (e.g. `https://inky.example.com`). Builds the OIDC redirect URI and guest-invite links. |
| `API_SESSION_SECRET` | No | random per process | Signs session cookies and guest-invite tokens. Set it in production — the ephemeral fallback invalidates sessions and pending invites on every restart. |
| `API_SESSION_COOKIE_SECURE` | No | inferred | `Secure` flag on the session cookie. Unset: `true` when `API_PUBLIC_BASE_URL` is https, else `false`. |
| `API_ADMIN_SESSION_TTL_MINUTES` | No | `43200` (30 d) | Lifetime of an OIDC (admin) session. |
| `API_GUEST_SESSION_TTL_MINUTES` | No | `1440` (24 h) | Lifetime of a guest session minted via an invite link. |
| `API_GUEST_INVITE_TTL_MINUTES` | No | `720` (12 h) | How long a guest invite link/QR stays redeemable. |
| `API_SYNC_TOKEN` | No | — | Machine token (`x-api-key`) granting the sync CronJobs full API access. Only enforced while OIDC auth is enabled. |
| `API_DEVICE_TOKEN` | No | — | Machine token (`x-api-key`) granting controllers access to `POST /api/devices/register` only. Only enforced while OIDC auth is enabled. |

### MQTT transport / TLS combinations

`tls` and `transport` are independent. The four combinations map to:

| `tls` | `transport` | Effective URL | Typical port | Use when |
|-------|-------------|---------------|--------------|----------|
| `false` | `tcp` | `mqtt://`  | `1883` | LAN broker, no TLS (dev / trusted network) |
| `true`  | `tcp` | `mqtts://` | `8883` | Dedicated MQTT VIP with its own cert |
| `false` | `websockets` | `ws://`  | `8080`/`9001` | Behind a plaintext reverse proxy (rare) |
| `true`  | `websockets` | `wss://` | `443` | Broker behind your existing HTTPS Ingress (recommended for K8s) |

The `API_MQTT_*` block above governs the API's own broker connection.
A parallel `API_DEVICE_MQTT_*` block (same fields, same semantics) is
what the API hands to controllers in the registration response, so the
two roles can use different endpoints and credentials — e.g. the API
talks to the broker over plaintext TCP on an internal address while
controllers connect via WSS through the public HTTPS ingress.

## Web frontend (`packages/web`)

The React frontend is built as static files (`npm run build`) and served by the
API itself when `API_WEB_DIST_PATH` points at the build output (the API
container image does this by default). The API also owns the browser-facing
`/media/{object_key}` proxy, which streams images from S3 and generates cached
thumbnails on demand (`?w=240|480|960`), so the browser never needs S3
credentials or direct bucket access.

## Controller (`inky-image-display-controller`)

The controller only configures three things locally: its own identity, the API URL for the one-shot registration call, and the display hardware. MQTT broker parameters and S3 read credentials are returned by `POST /api/devices/register` so the API stays the single source of truth for fleet-wide settings.

The controller supports both a YAML file and environment variables. Environment variables are prefixed with `CONTROLLER_` and take precedence; nested fields use `__` as a delimiter (e.g. `CONTROLLER_DEVICE__ID`).

### YAML configuration file

Pass the file path with `--config /path/to/config.yaml` or `-c`.

```yaml
device:
  id: inky-kitchen          # Unique device identifier
  room: Kitchen             # Optional room label

api:
  url: http://api.local:8000  # API base URL (used for one-shot HTTP registration)

display:
  orientation: landscape    # "landscape" or "portrait"
  saturation: 0.6           # Spectra 6 color saturation (0.0–1.0)
  mock: false               # true = no hardware required (for testing)
```

### Environment variables

| Variable | Default | Description |
|----------|---------|-------------|
| `CONTROLLER_DEVICE__ID` | `inky-display` | Device identifier |
| `CONTROLLER_DEVICE__ROOM` | — | Room label |
| `CONTROLLER_API__URL` | `http://localhost:8000` | API base URL (HTTP registration only) |
| `CONTROLLER_API__TOKEN` | — | The API's `API_DEVICE_TOKEN`, sent as `x-api-key` on registration. Required once the API enforces auth. |
| `CONTROLLER_DISPLAY__ORIENTATION` | `landscape` | `landscape` or `portrait` |
| `CONTROLLER_DISPLAY__SATURATION` | `0.6` | Color saturation for Spectra 6 (0.0–1.0). The Inky library applies this when dithering the image to the panel's six primaries; ~0.6 reads more vivid than the library's 0.5 default without banding. |
| `CONTROLLER_DISPLAY__MOCK` | `false` | Use mock display (no hardware) |
| `CONTROLLER_DISPLAY__MOCK_PROFILE_KEY` | `inky_impression_13_spectra6` | Seeded device-profile key whose panel dimensions the mock display should report. Valid keys: `inky_impression_4_spectra6`, `inky_impression_7_spectra6`, `inky_impression_13_spectra6`. |
| `DEVICE_ID` | — | Overrides `CONTROLLER_DEVICE__ID` (also accepted as `--device-id` CLI flag) |

## Sync (`inky-image-display-sync`)

Job cadence lives on the job rows in the API's database (each job's cron
schedule in the UI), not in deployment cron specs. Production runs the
**`worker`** subcommand: a long-running process that claims due jobs —
jobs whose cron schedule has elapsed, plus jobs flagged by the UI's "Run
now" button (active or not) — whenever the API rings its MQTT wake topic,
on startup, and on a slow safety poll. The claim advances each job's
schedule, so a duplicate wake never double-runs a job.

The one-shot subcommands (`immich`, `gemini`, `display`, `calibre`) remain for
manual/debug runs and support:

- **`--all`**: ignore the per-job schedule and run every active job.
- **`--dry-run`**: preview the jobs a run would process without claiming
  them (composable with `--all`).

Every completed job run POSTs a summary to `POST /api/sync-runs`
(images added/skipped/deleted, status, errors); the UI shows it as each
job's "Last run" line and it is what clears the run-now flag and stamps
the job's `last_run_at`.

### Worker (only the `worker` subcommand)

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `WORKER_MQTT_HOST` | No | — | MQTT broker host. Unset = poll-only mode (no wakes, no status topic). |
| `WORKER_MQTT_PORT` | No | `1883` | Broker port |
| `WORKER_MQTT_USERNAME` / `WORKER_MQTT_PASSWORD` | No | — | Broker credentials |
| `WORKER_MQTT_TLS` | No | `false` | Enable TLS to the broker |
| `WORKER_MQTT_TRANSPORT` | No | `tcp` | `tcp` or `websockets` |
| `WORKER_MQTT_WEBSOCKET_PATH` | No | `/mqtt` | Path for websocket transport |
| `WORKER_MQTT_KEEP_ALIVE` | No | `30` | MQTT keep-alive (seconds) |
| `WORKER_POLL_INTERVAL_SECONDS` | No | `600` | Safety-poll cadence; bounds how late a run can start if a wake is missed |
| `WORKER_ENABLE_IMMICH` | No | `true` | Run Immich sync jobs in each cycle |
| `WORKER_ENABLE_GEMINI` | No | `false` | Run Gemini batch jobs (needs `GEMINI_API_KEY`) |
| `WORKER_ENABLE_DISPLAY` | No | `false` | Run display jobs (needs `GEMINI_API_KEY`) |
| `WORKER_ENABLE_CALIBRE` | No | `false` | Run bookshelf jobs (needs `GEMINI_API_KEY` and `CALIBRE_BASE_URL`) |

### Display API connection

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `DISPLAY_API_BASE_URL` | Yes | — | Base URL of the Display API, e.g. `http://api.svc:8000` |
| `DISPLAY_API_TIMEOUT_SECONDS` | No | `30` | HTTP request timeout |
| `DISPLAY_API_TOKEN` | No | — | The API's `API_SYNC_TOKEN`, sent as `x-api-key` on every request. Required once the API enforces auth. |

### Immich connection

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `IMMICH_BASE_URL` | Yes | — | Immich server URL, e.g. `https://photos.example.com` |
| `IMMICH_API_KEY` | Yes | — | Immich API key. The Helm chart feeds this same key to the API's browse proxy, so it also needs the read permissions listed under `API_IMMICH_API_KEY` above. |
| `IMMICH_TIMEOUT_SECONDS` | No | `30` | HTTP request timeout |
| `IMMICH_VERIFY_SSL` | No | `true` | Verify SSL certificates |

### Sync behaviour

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `IMMICH_STORAGE_PREFIX` | No | `immich` | S3 path prefix for synced images (objects are stored as `<prefix>/<asset_id>-<width>x<height>.jpg`) |
| `IMMICH_SKIP_EXISTING` | No | `true` | Skip assets already synced at the job's target size (the same asset is synced separately for each panel size) |
| `IMMICH_RETENTION_DAYS` | No | `7` | Days before Immich images expire (`0` = never) |

### S3 write access

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `S3_WRITER_ENDPOINT` | Yes | — | S3 endpoint, e.g. `garage.storage.svc:3900` |
| `S3_WRITER_ACCESS_KEY` | Yes | — | Write-access key |
| `S3_WRITER_SECRET_KEY` | Yes | — | Write-access secret |
| `S3_WRITER_BUCKET` | No | `inky-images` | Target bucket |
| `S3_WRITER_SECURE` | No | `false` | Use HTTPS |
| `S3_WRITER_REGION` | No | — | S3 region (omit for MinIO/Garage) |

### Gemini batch generation

Required only when running the `gemini` subcommand.

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `GEMINI_API_KEY` | Yes | — | Google Generative AI key. The image model id is read from each preset's `model_name` column (default `gemini-2.5-flash-image`) — change it via the UI or `PUT /api/genai/presets/{id}`. Text generation uses each display job's `text_model_name` (default `gemini-3.6-flash`); note that `gemini-2.5-flash` is refused for API keys issued after its retirement, so migration 0029 repoints jobs still on it. |
| `GEMINI_SYNC_STORAGE_PREFIX` | No | `gemini` | S3 path prefix for generated images |

All Gemini calls (sync worker and API) pin the Gemini Developer API to `v1beta`, the version image output, response schemas and Search grounding were verified against, and abort any request after 120 s. The pin is set in code (`inky_image_display_shared.ai._client`), so the SDK's `GOOGLE_GENAI_API_VERSION` environment variable has no effect.

### Calibre bookshelf source

Required only when running the `calibre` subcommand.

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `CALIBRE_BASE_URL` | Yes | — | Base URL of the Calibre server serving the OPDS catalogue |
| `CALIBRE_TIMEOUT_SECONDS` | No | `30` | HTTP request timeout |
| `CALIBRE_VERIFY_SSL` | No | `true` | Verify SSL certificates |
| `CALIBRE_CACHE_TTL_SECONDS` | No | `21600` | How long the paged catalogue stays cached (6h). Bounds how soon a newly added book can appear. |
| `CALIBRE_USERNAME` | No | — | HTTP basic-auth user for servers with Anonymous Browsing off (e.g. Calibre-Web Automated). Must be set together with `CALIBRE_PASSWORD`. |
| `CALIBRE_PASSWORD` | No | — | Password for the above; never logged |

Credentials are sent on every OPDS request (catalogue pages and covers) to
`CALIBRE_BASE_URL` only, and redirects are never followed, so they cannot leak
to another host. A 401/403 fails the job with "Calibre OPDS rejected the
credentials" rather than reading as an empty library. Use a local account with
download permission only; OIDC users have no password to give. Without these
variables requests stay anonymous. Basic auth is cleartext, so prefer an
in-cluster `http://` URL or `https://`; the worker logs a warning at startup
when credentials are combined with an `http://` URL (it does not refuse, since
plain HTTP on a trusted LAN is a common setup).

Only standard Atom/OPDS entry fields are read (title, authors, publisher, language,
categories, summary, cover link), so any Calibre OPDS server works. Series and
rating are deliberately not filters: Calibre-Web Automated does not put them in
its entries, and a filter that can never match selects nothing.

The whole library is paged in over `/opds/books/letter/00` and cached, then
filtered and sampled locally. The server's own random feed takes no
parameters, so doing it server-side would mean giving up filtering entirely.
Generated images also need `GEMINI_API_KEY` and the S3 writer credentials.

## Sync job configuration

Sync jobs are stored in the `immich_sync_jobs` table and managed via the API (`/api/sync-jobs`).

**Core fields:**

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `name` | str | — | Unique job name |
| `is_active` | bool | `true` | Enable/disable this job |
| `target_device_profile_id` | UUID | — | Device profile (panel) this job syncs for — determines target dimensions. See `GET /api/device-profiles`. |
| `orientation` | str \| null | `null` | Optional orientation override (`landscape` / `portrait`). `null` means "any" — images are sized for the profile's landscape-native dims. |
| `strategy` | enum | `RANDOM` | `RANDOM` or `SMART` (CLIP semantic search) |
| `query` | str | — | Search query (required for `SMART` strategy) |
| `count` | int | `10` | Images to sync per run |
| `random_pick` | bool | `false` | Random sample from smart search results |
| `overfetch_multiplier` | int | `3` | Fetch multiplier for client-side filtering |
| `min_color_score` | float | `0.5` | Minimum Spectra 6 color compatibility (0.0–1.0) |
| `min_vibrancy_score` | float | `0.2` | Minimum vibrancy score (0.0–1.0) |

**Immich API filters:**

| Field | Type | Description |
|-------|------|-------------|
| `album_ids` | list[str] | Album UUIDs — combined per `album_match_mode` |
| `person_ids` | list[str] | Person UUIDs — combined per `person_match_mode` |
| `tag_ids` | list[str] | Tag UUIDs — `RANDOM` jobs match **any** listed tag, `SMART` jobs require **all** |
| `album_match_mode` | `all` \| `any` | `all` (default): asset must be in **every** listed album. `any`: asset may be in **any** of them. |
| `person_match_mode` | `all` \| `any` | `all` (default): asset must show **every** listed person (together). `any`: asset may show **any** of them. |
| `is_favorite` | bool | Favorites only |
| `city`, `state`, `country` | str | Location filters |
| `taken_after`, `taken_before` | datetime | Date range |
| `rating` | int | Minimum Immich rating (0–5) |

> **Multi-value semantics:** Immich's search endpoints intersect every
> multi-value id filter (an asset would need *every* tag/album/person at once).
> The worker emulates the union (`any`) modes by issuing one query per filter
> combination — e.g. `any` of 2 albums × `any` of 2 people = 4 single-id
> queries — and deduping the merged results. `RANDOM` jobs always union tags
> this way and shuffle the merged pool; `SMART` jobs keep native intersection
> for tags and merge per-combination results rank-fairly (round-robin by
> relevance). Fields left in `all` mode keep Immich's native intersection in a
> single query. The `RANDOM` strategy uses Immich's `/search/random` endpoint,
> which orders the whole filtered set randomly — so picks vary across the
> entire album, not just recent photos. `overfetch_multiplier × count` sizes
> each query (capped at Immich's maximum of 1000) so client-side orientation/size
> filters still leave enough candidates.

### Color and vibrancy scores

`min_color_score` measures how well an image's colors match the Inky Impression Spectra 6 palette (black, white, red, yellow, green, blue). Higher scores mean less dithering. Set to `0.0` to disable.

`min_vibrancy_score` measures image saturation and contrast. Low-vibrancy images (near-grayscale or very flat) often look poor on e-ink. Set to `0.0` to disable.

### Example: creating a sync job via the API

```bash
curl -X POST http://api.local:8000/api/sync-jobs \
  -H 'Content-Type: application/json' \
  -d '{
    "name": "family-favorites",
    "target_device_profile_id": "4a688010-6c69-5297-b574-67e5c75ea29f",
    "orientation": "landscape",
    "strategy": "RANDOM",
    "count": 20,
    "is_favorite": true
  }'
```

## AI generation (`/api/genai/*`)

The Gemini integration is configured through three DB-backed resources, all
managed through the API and the UI's GenAI page. Defaults are seeded on
first run by the `0004_add_ai_prompts_and_gemini_jobs` migration and repainted
by `0013_repaint_default_prompt_blocks` (only on blocks still at their original
seed text — operator edits are preserved).

**Default prompt philosophy.** The pipeline never quantizes to six colours
itself: it sends Gemini's full-colour JPEG to the device, and the Inky library
dithers it down to the panel's six native primaries (black, white, red, yellow,
green, blue) at display time. So the default blocks deliberately *do not* ask
for flat six-colour poster art — that throws away the depth dithering provides.
Instead they invite painterly shading, texture and moderate detail (the 13.3"
Spectra 6 at 1600×1200 holds it well), and the `palette` block is framed as a
**blacklist**: paint freely, but avoid hues the panel can't reach and that
dither to muddy speckle — magenta, purple/violet, cyan, teal/turquoise, hot
pink, brown/beige/khaki — leaning on clean reds, golden yellows, deep blues and
rich greens. The subject is named only by the composition block's `{subject}`
placeholder; there is no hardcoded opener, so a preset can describe a scene
(e.g. a forest) without a portrait framing being forced on it.

### Prompt blocks (`prompt_blocks`)

A prompt block is one reusable text fragment scoped to a single concern.

| Field | Type | Description |
|-------|------|-------------|
| `kind` | enum | One of `style`, `palette`, `legibility`, `composition`, `background` |
| `name` | str | Unique within a kind |
| `text` | str | Prompt fragment. A composition block should include the `{subject}` placeholder — it is the only place the subject is named. |
| `is_default` | bool | At most one default per kind, used as the fallback when a preset isn't fully specified |

REST: `GET/POST /api/genai/blocks`, `GET/PUT/DELETE /api/genai/blocks/{id}`.

### Prompt presets (`prompt_presets`)

A preset is a named bundle of one block per kind plus the Gemini model
they should be sent to. Both batch jobs and on-demand generation reference
a preset.

| Field | Type | Description |
|-------|------|-------------|
| `name` | str | Unique preset name |
| `style_block_id`, `palette_block_id`, `legibility_block_id`, `composition_block_id`, `background_block_id` | UUID | One block per kind |
| `model_name` | str | Gemini image model id (default `gemini-2.5-flash-image`) — changing this re-targets every job/request that uses the preset |
| `is_default` | bool | The preset used when the generate request omits `preset_id` |

REST: `GET/POST /api/genai/presets`, `GET/PUT/DELETE /api/genai/presets/{id}`.

### Gemini sync jobs (`gemini_sync_jobs`)

A batch generation job — analogous to `ImmichSyncJob` but for AI output.

| Field | Type | Description |
|-------|------|-------------|
| `name` | str | Unique job name |
| `is_active` | bool | Enable/disable |
| `target_device_profile_id` | UUID | Target device profile — provides panel dimensions |
| `prompt_preset_id` | UUID | Preset used to render the prompt and pick the model |
| `orientation` | str | `portrait` → 3:4 aspect ratio, `landscape` → 4:3. Determines image dims and which devices receive the result. |
| `subjects` | list[str] | One Gemini call per subject, repeated `images_per_subject` times per run |
| `images_per_subject` | int (1-10) | Variations per subject |
| `retention_days` | int? | Optional expiry; the API cleans up matching images after this many days |

REST: `GET/POST /api/genai/jobs`, `GET/PUT/DELETE /api/genai/jobs/{id}`.

### Calibre bookshelf jobs (`calibre_sync_jobs`)

Generates bookshelf images from a Calibre library over OPDS. One job runs exactly one
`mode`, so a shelf job, a bookcase job and a hero job are separate rows with independent
schedules and filters.

| Field | Type | Description |
|-------|------|-------------|
| `name` | str | Unique job name |
| `is_active` | bool | Enable/disable |
| `mode` | str | `shelf` (a row of spines, landscape), `bookcase` (several stacked shelves, portrait) or `hero` (one book's cover, portrait). Orientation follows from this. |
| `target_device_profile_id` | UUID | Target device profile — provides panel dimensions |
| `prompt_preset_id` | UUID | Preset used to render the prompt and pick the model. Migrations 0028 and 0032 seed `bookshelf_shelf`, `bookshelf_hero` and `bookshelf_bookcase`. |
| `tags`, `languages`, `authors` | list[str] | Book filters. Each matches any of its values; the filters then combine. Empty = no constraint on that axis. Matching is case-insensitive. |
| `books_per_shelf` | int (2-12) | Books on one shelf; ignored in hero mode |
| `shelf_rows` | int (2-5) | Shelves stacked in one image; bookcase mode only (a bookcase shows `shelf_rows × books_per_shelf` books) |
| `avoid_repeats` | bool | Skip books already on an image that still exists (default on). See *Book tracking* below |
| `images_per_run` | int (1-10) | Images generated per run |
| `retention_days` | int? | Optional expiry; the API cleans up matching images after this many days |
| `verify_spines` | bool | Read the finished shelf back and regenerate when a title or author came out wrong (shelf and bookcase modes) |
| `max_attempts` | int (1-8) | Generation attempts before the closest one is accepted anyway |

REST: `GET/POST /api/calibre/jobs`, `GET/PUT/DELETE /api/calibre/jobs/{id}`,
`POST /api/calibre/jobs/{id}/run-now`, `POST /api/calibre/jobs/claim-due`.

Titles longer than 40 characters are cut at their first colon before being
painted on a spine, so "Fundament: Warum komplexe Systeme scheitern" becomes
"Fundament". Titles with no colon are left intact.

**Book tracking.** Every registered book image records its books in
`image_books` (image, reading-order position, Calibre book id, title at the
time). `GET /api/images/{id}/books` lists them and the image page shows them;
`GET /api/calibre/jobs/used-books` returns the ids currently in use. With
`avoid_repeats` a run excludes those ids, across all bookshelf jobs, so a book
is not on two shelves or as a shelf and a hero at once. A book counts as in use
while its image exists and has not expired, so it comes back when the image is
deleted or lapses; set `retention_days` to rotate books through. If every
matching book is in use the run fails with a message saying so rather than
generating nothing silently. A bookcase that cannot be filled completely is
not generated. Images made before tracking existed are not recorded.

**Why verification exists.** Image models render spine lettering convincingly
but not reliably — roughly one shelf in three came back clean in testing, with
failures ranging from a dropped letter to an invented seventh book with the
author names shuffled. Because the exact strings are known before generating,
the finished image is handed back to a vision model to be transcribed and
compared. Budget about three image generations per accepted shelf. Two
failure modes are handled separately in the service: any call can fail
sporadically (retry clears it), while a cover that is a photograph of a real
identifiable person is refused every time (the reference image is dropped and
the prompt stands alone).

### On-demand generation

`POST /api/genai/generate` accepts:

```json
{
  "subject": "Ada Lovelace",
  "target_device_profile_id": null,
  "preset_id": null,
  "orientation": "portrait",
  "push_immediately": true
}
```

`target_device_profile_id` is optional — when omitted the API uses the
profile marked `is_default` in `device_profiles`.

Returns `202 Accepted` with a `task_id`. The API runs Gemini in a background
task, registers the result with `source_name="gemini"`, and (when
`push_immediately` is true) dispatches a display command to a *random* online
device whose `device_profile_id` and `display_orientation` both match the
request. If no matching device is online the image is still persisted — it'll
surface in the next rotation when a matching device reconnects. Returns `503`
if `API_GEMINI_API_KEY` is not configured.

### Device profiles (`/api/device-profiles`)

The supported Inky lineup is seeded by migration 0007 with stable UUIDs
(via `uuid5`) so the same IDs are used in every environment. The lineup
is not user-extensible.

| Field | Type | Description |
|-------|------|-------------|
| `key` | str | Stable slug (e.g. `inky_impression_13_spectra6`) — used by the controller at registration |
| `name` | str | Human label, editable via `PATCH /api/device-profiles/{id}` |
| `width`, `height` | int | Panel-native dimensions (landscape, longer side first); immutable |
| `model` | str | Hardware identifier; immutable |
| `is_default` | bool | Exactly one row marked default — used by genai when no profile is supplied. Flip via `POST /api/device-profiles/{id}/set-default`. |

## MCP server (`inky-image-display-mcp`)

Configured with `INKY_MCP_*` variables; see [mcp.md](mcp.md#configuration) for the full table.
