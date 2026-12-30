# Changelog

## [7.0.0](https://github.com/stkr22/inky-image-display/compare/shared-v6.6.0...shared-v7.0.0) (2026-12-30)


### ⚠ BREAKING CHANGES

* require Python 3.15 ([#171](https://github.com/stkr22/inky-image-display/issues/171))

### Features

* require Python 3.15 ([#171](https://github.com/stkr22/inky-image-display/issues/171)) ([03a3b8b](https://github.com/stkr22/inky-image-display/commit/03a3b8b59f53c187a68baf7bac1e2dc90c456624))

## [6.6.0](https://github.com/stkr22/inky-image-display/compare/shared-v6.5.1...shared-v6.6.0) (2026-12-15)


### Features

* let operators give frames a friendly name ([b800ce1](https://github.com/stkr22/inky-image-display/commit/b800ce11cf9b1a9d7015ce32e785d83b4fe95b8f))
* MCP server for agent frame control, plus friendly device names ([5952e05](https://github.com/stkr22/inky-image-display/commit/5952e0598fbfa49f2506ce162472dd5fafbcecb4))

## [6.5.1](https://github.com/stkr22/inky-image-display/compare/shared-v6.5.0...shared-v6.5.1) (2026-11-12)


### Bug Fixes

* review fixes across api, sync, controller, shared and web ([081b5d3](https://github.com/stkr22/inky-image-display/commit/081b5d3493ba7db605372ac68447598d4c80da30))
* **shared,controller:** bound Gemini calls and exit cleanly on SIGTERM ([53d8fdd](https://github.com/stkr22/inky-image-display/commit/53d8fddcc9bc4fa62351c2769422d53e7fa9946e))

## [6.5.0](https://github.com/stkr22/inky-image-display/compare/shared-v6.4.0...shared-v6.5.0) (2026-11-12)


### Features

* **sync,api,web:** OPDS auth, book tracking, bookcase mode ([#156](https://github.com/stkr22/inky-image-display/issues/156)) ([ada0773](https://github.com/stkr22/inky-image-display/commit/ada0773cd4d50a789ecebac4b69669b40c5b8d71))

## [6.4.0](https://github.com/stkr22/inky-image-display/compare/shared-v6.3.0...shared-v6.4.0) (2026-09-13)


### Features

* let controllers reach S3 at a different endpoint than the API ([843660b](https://github.com/stkr22/inky-image-display/commit/843660b2bc8d903a07493071841a2d04cf2582bc))

## [6.3.0](https://github.com/stkr22/inky-image-display/compare/shared-v6.2.2...shared-v6.3.0) (2026-08-26)


### Features

* **api,sync,web:** generate bookshelf images from a Calibre library ([00f7449](https://github.com/stkr22/inky-image-display/commit/00f7449acd35d5f5af2af3ff4eb942e80d9fc140))
* generate bookshelf images from a Calibre library ([d85a6c7](https://github.com/stkr22/inky-image-display/commit/d85a6c76f7813581931f54f37b33c76c59c8c184))


### Bug Fixes

* **shared,api:** move off the retiring gemini-2.5-flash models ([6e4f5a2](https://github.com/stkr22/inky-image-display/commit/6e4f5a2aa3ada9b5ac1a6fb8402f2c8ee700fb7c))

## [6.2.2](https://github.com/stkr22/inky-image-display/compare/shared-v6.2.1...shared-v6.2.2) (2026-08-24)


### Bug Fixes

* **ci:** correct release-please changelog paths and de-flake upload e2e ([7051351](https://github.com/stkr22/inky-image-display/commit/705135125f33202ccd34333bbcb69e3ee8883d91))
* **ci:** correct release-please changelog paths and de-flake upload e2e ([8a0c2e7](https://github.com/stkr22/inky-image-display/commit/8a0c2e7e69ddff9ace8031e0f8e342c3a25525a6))

## [6.2.1](https://github.com/stkr22/inky-image-display/compare/shared-v6.2.0...shared-v6.2.1) (2026-08-24)


### Bug Fixes

* **deps:** refresh all dependencies and migrate off EOL httpx ([a93a8e1](https://github.com/stkr22/inky-image-display/commit/a93a8e15b2c57ee5996eb5630ad8e94e7699ce95))
* **deps:** refresh all dependencies and migrate off EOL httpx ([ccf3f93](https://github.com/stkr22/inky-image-display/commit/ccf3f932cb1df0a7bdd5d65fcaba4013b3d560c9))

## [6.2.0](https://github.com/stkr22/inky-image-display/compare/shared-v6.1.0...shared-v6.2.0) (2026-08-24)


### Features

* **api,sync:** add opt-in heap profiling ([8fb07f9](https://github.com/stkr22/inky-image-display/commit/8fb07f97ddf7268210d956d8d1880f8d11121d79))
* **api,sync:** add opt-in heap profiling ([1628eec](https://github.com/stkr22/inky-image-display/commit/1628eec3beaeabc58c1f7532a656fdc267dcbfb8))

## [6.1.0](https://github.com/stkr22/inky-image-display/compare/shared-v6.0.0...shared-v6.1.0) (2026-07-23)


### Features

* repaint panels immediately on grid release, stagger rejoin evenly ([7a5d082](https://github.com/stkr22/inky-image-display/commit/7a5d082b4c4634ae2754f12ab55a2bbf61f97f72))
* repaint panels immediately on grid release, stagger rejoin evenly ([8349a77](https://github.com/stkr22/inky-image-display/commit/8349a77eacf055904710be7e65b6eabd47de4233))

## [6.0.0](https://github.com/stkr22/inky-image-display/compare/shared-v5.0.0...shared-v6.0.0) (2026-07-21)


### ⚠ BREAKING CHANGES

* replace CronJob polling with an MQTT-woken worker and cron schedules

### Features

* replace CronJob polling with an MQTT-woken worker and cron schedules ([b83bc1c](https://github.com/stkr22/inky-image-display/commit/b83bc1c14154e7aab7f91dc8c5b7ad024aaf690d))

## [5.0.0](https://github.com/stkr22/inky-image-display/compare/shared-v4.10.1...shared-v5.0.0) (2026-07-21)


### ⚠ BREAKING CHANGES

* make grids schedule-driven only, groups frozen spreads

### Features

* make grids schedule-driven only, groups frozen spreads ([8279624](https://github.com/stkr22/inky-image-display/commit/8279624f09649e77657fa3ce2e03c742d9d17f85))

## [4.10.1](https://github.com/stkr22/inky-image-display/compare/shared-v4.10.0...shared-v4.10.1) (2026-07-20)


### Bug Fixes

* make curated groups panel spreads, not canvas sequences ([2dcd5e0](https://github.com/stkr22/inky-image-display/commit/2dcd5e0c55e11443d4ba9002aa7b3860039e9348))
* make curated groups panel spreads, not canvas sequences ([8c62789](https://github.com/stkr22/inky-image-display/commit/8c6278907f9d0138a669ada8e3a2cc525f4863a7))

## [4.10.0](https://github.com/stkr22/inky-image-display/compare/shared-v4.9.0...shared-v4.10.0) (2026-07-20)


### Features

* unify display-job content onto image groups and grid queues ([33539da](https://github.com/stkr22/inky-image-display/commit/33539dafb4f3bb414969040faa5df61d7a6de0e4))
* unify display-job content onto image groups and grid queues ([07537fd](https://github.com/stkr22/inky-image-display/commit/07537fd9a7475998df179e83ebabbf6e9c63fe23))

## [4.9.0](https://github.com/stkr22/inky-image-display/compare/shared-v4.8.0...shared-v4.9.0) (2026-07-19)


### Features

* decouple display-job generation from grid display schedules ([94f9c5c](https://github.com/stkr22/inky-image-display/commit/94f9c5c9679da4f82f3743e5965f934832bb2618))
* decouple display-job generation from grid display schedules ([5b77cc0](https://github.com/stkr22/inky-image-display/commit/5b77cc0ae01412de67b468254a14f0ade965304a))

## [4.8.0](https://github.com/stkr22/inky-image-display/compare/shared-v4.7.0...shared-v4.8.0) (2026-07-19)


### Features

* restructure MOTD into grid-targeting display jobs ([d634095](https://github.com/stkr22/inky-image-display/commit/d6340950c52fa7687cea6dfa4776e8828b7ca7f9))
* restructure MOTD into grid-targeting display jobs ([1497c94](https://github.com/stkr22/inky-image-display/commit/1497c94ddef675ef7304eac941bfec0618eb98a0))

## [4.7.0](https://github.com/stkr22/inky-image-display/compare/shared-v4.6.0...shared-v4.7.0) (2026-07-18)


### Features

* **sync:** selectable AND/OR matching for album and person filters ([ef82f50](https://github.com/stkr22/inky-image-display/commit/ef82f50b2b315360e8de2573e1de209ae77517cc))
* **sync:** selectable AND/OR matching for album and person filters ([0c4499a](https://github.com/stkr22/inky-image-display/commit/0c4499ad68fb8ff5c106130851bec3835cd77c52))

## [4.6.0](https://github.com/stkr22/inky-image-display/compare/shared-v4.5.1...shared-v4.6.0) (2026-07-11)


### Features

* **api:** curation, quiet hours, refresh-health states, run tracking, e-ink preview ([3d14cbf](https://github.com/stkr22/inky-image-display/commit/3d14cbf315974813cb362d5c0cba6a51e1b5bebf))

## [4.5.1](https://github.com/stkr22/inky-image-display/compare/shared-v4.5.0...shared-v4.5.1) (2026-07-04)


### Bug Fixes

* **motd:** make story parts carry distinct information ([b4e545e](https://github.com/stkr22/inky-image-display/commit/b4e545eaae551992f2a07eca47ed71f7111996dc))
* **motd:** make story parts carry distinct information ([b97c1b2](https://github.com/stkr22/inky-image-display/commit/b97c1b2c3f2b1db71116cbad748da8a9489d110a))

## [4.5.0](https://github.com/stkr22/inky-image-display/compare/shared-v4.4.0...shared-v4.5.0) (2026-07-03)


### Features

* **motd:** render screens on demand, add 7-day story history with redisplay ([de79277](https://github.com/stkr22/inky-image-display/commit/de79277d35ce632150637e5b74b457b6160b6567))
* **motd:** render screens on demand, add 7-day story history with redisplay ([b933127](https://github.com/stkr22/inky-image-display/commit/b93312712a3fdb7d3ff64cb6f9ed720312b7c8b4))

## [4.4.0](https://github.com/stkr22/inky-image-display/compare/shared-v4.3.0...shared-v4.4.0) (2026-07-03)


### Features

* add message-of-the-day story takeover across displays ([6ad2020](https://github.com/stkr22/inky-image-display/commit/6ad20204fec338761d88b4a46e017a0feb216264))

## [4.3.0](https://github.com/stkr22/inky-image-display/compare/shared-v4.2.0...shared-v4.3.0) (2026-06-28)


### Features

* make Immich image cap per-job instead of global ([f0b5d6c](https://github.com/stkr22/inky-image-display/commit/f0b5d6c865566799a1091d44019ce7aa127cf2ae))
* make Immich image cap per-job instead of global ([82b720e](https://github.com/stkr22/inky-image-display/commit/82b720e1620eb7ca4a27c78b6aa02843c4affe0f))

## [4.2.0](https://github.com/stkr22/inky-image-display/compare/shared-v4.1.0...shared-v4.2.0) (2026-06-13)


### Features

* richer painterly defaults for Spectra 6 generation ([6302e3a](https://github.com/stkr22/inky-image-display/commit/6302e3a4dcc66c0adfd7e205e39928ccda94aa3f))

## [4.1.0](https://github.com/stkr22/inky-image-display/compare/shared-v4.0.0...shared-v4.1.0) (2026-06-13)


### Features

* detect stalled display refreshes and surface them in the UI ([3b41021](https://github.com/stkr22/inky-image-display/commit/3b4102172ada7bd72e8b759d7313572af61711d9))

## [4.0.0](https://github.com/stkr22/inky-image-display/compare/shared-v3.3.0...shared-v4.0.0) (2026-06-12)


### ⚠ BREAKING CHANGES

* replace NiceGUI UI with React frontend served by the API

### Features

* replace NiceGUI UI with React frontend served by the API ([701586a](https://github.com/stkr22/inky-image-display/commit/701586a95621eb09445ddae757f00d69ad0b3ad5))

## [3.3.0](https://github.com/stkr22/inky-image-display/compare/shared-v3.2.1...shared-v3.3.0) (2026-05-19)


### Features

* **ui:** chip inputs for ID lists and editable global default refresh ([06738ba](https://github.com/stkr22/inky-image-display/commit/06738ba802dbd87c34aa16de109a1b6cb393b220))
* **ui:** chip inputs for ID lists and editable global default refresh ([c8da96b](https://github.com/stkr22/inky-image-display/commit/c8da96b07740ba82efa44c709c5680243e28243c))

## [3.2.1](https://github.com/stkr22/inky-image-display/compare/shared-v3.2.0...shared-v3.2.1) (2026-05-17)


### Bug Fixes

* move resize to API endpoint; drop sync quality filters ([c3137f1](https://github.com/stkr22/inky-image-display/commit/c3137f19e0d8b70096379c17a4086c0ae0dc1ac0))

## [3.2.0](https://github.com/stkr22/inky-image-display/compare/shared-v3.1.0...shared-v3.2.0) (2026-05-17)


### Features

* user-editable refresh schedules and local-time rendering ([1fcfb9c](https://github.com/stkr22/inky-image-display/commit/1fcfb9c6d3bc53dc58065f6af1d522ff2cdd1a22))

## [3.1.0](https://github.com/stkr22/inky-image-display/compare/shared-v3.0.0...shared-v3.1.0) (2026-05-16)


### Features

* add grids for shared display across multiple Inky panels ([3b8db42](https://github.com/stkr22/inky-image-display/commit/3b8db423fd518edc1f49b80a697b1c4aad124385))
* add grids for shared display across multiple Inky panels ([a1d9fde](https://github.com/stkr22/inky-image-display/commit/a1d9fdedb3fb811c0c8e42b1da89e58ab22fd685))

## [3.0.0](https://github.com/stkr22/inky-image-display/compare/shared-v2.2.0...shared-v3.0.0) (2026-05-15)


### ⚠ BREAKING CHANGES

* ``DisplayInfo`` removed; ``DeviceRegistration`` reshaped; ``Device`` and both job models swap their spec / ``target_device_id`` fields for FKs to ``device_profiles``. Controllers must upgrade with the API.

### Features

* introduce device profiles to replace per-device hardware specs ([1268bbe](https://github.com/stkr22/inky-image-display/commit/1268bbe592b6fb6d92697b04ea09df1557582a5d))

## [2.2.0](https://github.com/stkr22/inky-image-display/compare/shared-v2.1.0...shared-v2.2.0) (2026-05-12)


### Features

* **genai:** add AI image generation with editable prompts and on-demand UI ([4344cf2](https://github.com/stkr22/inky-image-display/commit/4344cf2d03c2c3f7c1c5137fcd7f33f56945ddaf))
* **genai:** add AI image generation with editable prompts and on-demand UI ([3168737](https://github.com/stkr22/inky-image-display/commit/3168737d7fdc509bd016abe43c5daba54c7251f7))

## [2.1.0](https://github.com/stkr22/inky-image-display/compare/shared-v2.0.1...shared-v2.1.0) (2026-05-12)


### Features

* **controller:** centralize MQTT/S3 settings via registration response ([c030539](https://github.com/stkr22/inky-image-display/commit/c0305392c739f90bbc53733585932bcf0f25d7d1))
* **controller:** centralize MQTT/S3 settings via registration response ([b8c4c26](https://github.com/stkr22/inky-image-display/commit/b8c4c26d82877c816c7dd4e50f7021e270cc8d14))

## [2.0.1](https://github.com/stkr22/inky-image-display/compare/shared-v2.0.0...shared-v2.0.1) (2026-05-05)


### Bug Fixes

* **api:** :bug: trust mqtt-driven is_online flag instead of last_seen freshness ([063c459](https://github.com/stkr22/inky-image-display/commit/063c459083c0cbcace248961156f0029acbc5773))
* **api:** :bug: trust mqtt-driven is_online flag instead of last_seen freshness ([d824cf2](https://github.com/stkr22/inky-image-display/commit/d824cf25337fc9873c2ad0e5cbe8aeecf898e56b))

## [2.0.0](https://github.com/stkr22/inky-image-display/compare/shared-v1.1.1...shared-v2.0.0) (2026-05-04)


### ⚠ BREAKING CHANGES

* Devices and the API now require an MQTT broker. The /ws/devices/{id} WebSocket endpoint is removed; devices must call POST /api/devices/register over HTTP and connect to the broker. Controller env vars now require a CONTROLLER_ prefix (e.g. CONTROLLER_DEVICE__ID instead of DEVICE__ID); controller's API URL is HTTP not ws://. New required API setting: API_MQTT_HOST.

### Features

* :sparkles: replace device websocket transport with mqtt ([8d4fdcb](https://github.com/stkr22/inky-image-display/commit/8d4fdcbf3bf5981de675673eb25fb50fada46444))

## [1.1.1](https://github.com/stkr22/inky-image-display/compare/shared-v1.1.0...shared-v1.1.1) (2026-04-30)


### Bug Fixes

* **ws:** :bug: prevent stale-disconnect from clobbering live reconnects ([ebebfb6](https://github.com/stkr22/inky-image-display/commit/ebebfb631b4b4064acb3cb64b056a43a95ab315a))
* **ws:** :bug: prevent stale-disconnect from clobbering live reconnects ([1c7e285](https://github.com/stkr22/inky-image-display/commit/1c7e285f7c7bac00e2e76e919c479f2f740b29b7))

## [1.1.0](https://github.com/stkr22/inky-image-display/compare/shared-v1.0.0...shared-v1.1.0) (2026-04-21)


### Features

* **sync:** :sparkles: track source_id and sync_job_name on images ([dff583b](https://github.com/stkr22/inky-image-display/commit/dff583b3195593bf38a5d3a0797b2437a8410524))

## [1.0.0](https://github.com/stkr22/inky-image-display/compare/shared-v0.3.0...shared-v1.0.0) (2026-04-18)


### ⚠ BREAKING CHANGES

* drop support for python 3.12 and add python 3.14 support

### Features

* drop support for python 3.12 and add python 3.14 support ([e25fef7](https://github.com/stkr22/inky-image-display/commit/e25fef734d435a45734189ad0192840c658c62fd))
* drop support for python 3.12 and add python 3.14 support ([fbc18e0](https://github.com/stkr22/inky-image-display/commit/fbc18e090c8f19a125aad99c034407a9c4281f3b))

## [0.3.0](https://github.com/stkr22/inky-image-display/compare/shared-v0.2.0...shared-v0.3.0) (2026-04-18)


### Features

* :sparkles: add shared rich logging and fix sync service silent failures ([7b77ff3](https://github.com/stkr22/inky-image-display/commit/7b77ff30a7e97cc6fde52a7478e9b8e07e924735))

## [0.2.0](https://github.com/stkr22/inky-image-display/compare/shared-v0.1.0...shared-v0.2.0) (2026-04-17)


### Features

* :sparkles: add shared SQLModel models and Pydantic schemas ([5351760](https://github.com/stkr22/inky-image-display/commit/53517604edc3d627b3c2e46bc842215f26f6a277))
* :sparkles: publish inky-image-display-shared to PyPI ([bb97fab](https://github.com/stkr22/inky-image-display/commit/bb97fab28a4ae5458bc6a4f58f88823dfbb44dd6))
* :sparkles: publish inky-image-display-shared to PyPI ([1eaa8e8](https://github.com/stkr22/inky-image-display/commit/1eaa8e86a3d02a827c43693f1daeae3138cd6ed0))
