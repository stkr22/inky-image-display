# MCP server (agent control)

`inky-image-display-mcp` exposes the frames to AI agents (Claude Code,
Claude Desktop, any MCP client) so you can say things like:

- "Show the next picture on frame 3"
- "Pin the pictures on frames 1 to 3"
- "What am I seeing on frames 2 and 4?"
- "Put a beach photo on the kitchen frames"
- "Call the frame in the hallway 'Hallway'"

It is a thin client of the REST API — it holds no state and talks to no
S3/MQTT itself — so it can run anywhere that can reach the API.

## Tools

| Tool | Does | Changes anything |
|------|------|------------------|
| `list_frames` | All frames: online, pinned, grid, current picture, next change | no |
| `describe_frames` | Frames plus full metadata of their current picture (title, description, author, source, tags, books, media URL) | no |
| `view_frames` | A thumbnail of each frame's current picture, so the agent can look at it | no |
| `search_pictures` | Search the library by title/description/tags, filter by orientation | no |
| `get_picture` | Full metadata of one picture | no |
| `next_picture` | Advance frames to the next picture in rotation | yes |
| `show_picture` | Show a specific picture (cropped to each panel when needed), optionally pinning it | yes |
| `pin_frames` / `unpin_frames` | Hold the current picture / resume rotation | yes |
| `clear_frames` | Blank the panels | yes |
| `set_rotation_interval` | Per-frame rotation interval in seconds, or back to the global default | yes |
| `rename_frame` | Give one frame a friendly name, or remove it | yes |

### Naming frames

A frame can have a friendly **name** (set with *Rename* on the Displays page
or the `rename_frame` tool, e.g. "Frame 3" or "Hallway"), always has its
technical `device_id` (from the controller config, e.g. `inky-a1b2`), and
optionally a `room`. Every frame tool takes a list of names and matches
forgivingly: the name or the id, ignoring case, spaces and punctuation —
`Frame 3`, `frame-3` and `3` all mean the frame named "Frame 3", but `1`
never matches `frame-13`. A room name selects every frame in that room, and
`all` selects every frame. Tool results call each frame by its name (or its
id when unnamed).

Matching never guesses: a name that fits more than one frame, or none, is an
error listing the candidates, and **all names are resolved before anything
is changed** — a typo in one name leaves every frame untouched.

When names do resolve, frames are processed one by one and failures are
reported per frame: "next picture on all frames" with one frame unplugged
still advances the others and reports that one as `frame is offline`.

## Configuration

| Variable | Default | Purpose |
|----------|---------|---------|
| `INKY_MCP_API_URL` | — (required) | Base URL of the API, e.g. `http://inky.lan:8000` |
| `INKY_MCP_API_TOKEN` | unset | The API's `API_SYNC_TOKEN`; required once the API enforces auth ([auth.md](auth.md)). The device token is not enough — it only allows registration. |
| `INKY_MCP_TIMEOUT_SECONDS` | `30` | Per-request timeout against the API |
| `INKY_MCP_TRANSPORT` | `stdio` | `stdio` for local agents, `streamable-http` to serve over the network |
| `INKY_MCP_HOST` / `INKY_MCP_PORT` | `127.0.0.1` / `8100` | Bind address for `streamable-http` |
| `INKY_MCP_HTTP_BEARER_TOKEN` | unset | Required for `streamable-http`; clients send `Authorization: Bearer <token>` |

The bearer token is mandatory over HTTP because the server holds a
full-access API token: an open HTTP endpoint would let anyone who reaches
the port bypass the API's login.

## Using it

### Claude Code (stdio, from a checkout)

```bash
claude mcp add inky \
  --env INKY_MCP_API_URL=http://inky.lan:8000 \
  --env INKY_MCP_API_TOKEN=<sync token> \
  -- uv run --directory /path/to/inky-image-display --package inky-image-display-mcp inky-image-display-mcp
```

### Claude Desktop / other clients (`mcpServers` JSON)

```json
{
  "mcpServers": {
    "inky": {
      "command": "uv",
      "args": ["run", "--directory", "/path/to/inky-image-display",
               "--package", "inky-image-display-mcp", "inky-image-display-mcp"],
      "env": {
        "INKY_MCP_API_URL": "http://inky.lan:8000",
        "INKY_MCP_API_TOKEN": "<sync token>"
      }
    }
  }
}
```

### Over HTTP

```bash
INKY_MCP_API_URL=http://inky.lan:8000 \
INKY_MCP_API_TOKEN=<sync token> \
INKY_MCP_TRANSPORT=streamable-http INKY_MCP_HOST=0.0.0.0 \
INKY_MCP_HTTP_BEARER_TOKEN="$(openssl rand -base64 32)" \
uv run --package inky-image-display-mcp inky-image-display-mcp
```

The endpoint is `http://<host>:8100/mcp`. When binding to anything other
than localhost, put it behind TLS.

### Container and Helm chart

The image `ghcr.io/stkr22/inky-image-display-mcp` is built with every release and
defaults to `streamable-http` on `0.0.0.0:8100`; it still needs
`INKY_MCP_API_URL` and `INKY_MCP_HTTP_BEARER_TOKEN`. In the Helm chart, set
`mcp.enabled: true` and `mcp.existingSecret` (a Secret with the key
`bearer-token`); the chart points the server at the in-cluster API Service and
takes the API token from `existingSecrets.auth`.

## Behaviour notes

- E-ink panels take ~30 s to repaint: a tool reports the new picture as soon
  as the command is sent, the wall catches up shortly after.
- `next_picture` and `show_picture` work on pinned frames; they stay pinned
  on the new picture.
- Frames that belong to a grid report the grid's name. Solo commands still
  reach them, but the grid's schedule may repaint them later.
- `media_url` in picture metadata points at the API's `/media` proxy; with
  auth enabled it opens only in a browser that is signed in to the UI.
