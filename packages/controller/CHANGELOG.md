# Changelog

## [5.0.0](https://github.com/stkr22/inky-image-display/compare/controller-v4.8.1...controller-v5.0.0) (2026-12-30)


### ⚠ BREAKING CHANGES

* require Python 3.15 ([#171](https://github.com/stkr22/inky-image-display/issues/171))

### Features

* require Python 3.15 ([#171](https://github.com/stkr22/inky-image-display/issues/171)) ([03a3b8b](https://github.com/stkr22/inky-image-display/commit/03a3b8b59f53c187a68baf7bac1e2dc90c456624))

## [4.8.1](https://github.com/stkr22/inky-image-display/compare/controller-v4.8.0...controller-v4.8.1) (2026-12-29)


### Bug Fixes

* require the current inky-image-display-shared release ([#168](https://github.com/stkr22/inky-image-display/issues/168)) ([904d30d](https://github.com/stkr22/inky-image-display/commit/904d30d938dbae0c5d117f5bef0085b88f9ed01d))

## [4.8.0](https://github.com/stkr22/inky-image-display/compare/controller-v4.7.1...controller-v4.8.0) (2026-12-15)


### Features

* **web:** apply design review UX fixes ([afe184a](https://github.com/stkr22/inky-image-display/commit/afe184a8bebb6f6603a45d477ed88920297a2191))

## [4.7.1](https://github.com/stkr22/inky-image-display/compare/controller-v4.7.0...controller-v4.7.1) (2026-11-12)


### Bug Fixes

* review fixes across api, sync, controller, shared and web ([081b5d3](https://github.com/stkr22/inky-image-display/commit/081b5d3493ba7db605372ac68447598d4c80da30))
* **shared,controller:** bound Gemini calls and exit cleanly on SIGTERM ([53d8fdd](https://github.com/stkr22/inky-image-display/commit/53d8fddcc9bc4fa62351c2769422d53e7fa9946e))

## [4.7.0](https://github.com/stkr22/inky-image-display/compare/controller-v4.6.2...controller-v4.7.0) (2026-11-12)


### Features

* **sync,api,web:** OPDS auth, book tracking, bookcase mode ([#156](https://github.com/stkr22/inky-image-display/issues/156)) ([ada0773](https://github.com/stkr22/inky-image-display/commit/ada0773cd4d50a789ecebac4b69669b40c5b8d71))

## [4.6.2](https://github.com/stkr22/inky-image-display/compare/controller-v4.6.1...controller-v4.6.2) (2026-08-24)


### Bug Fixes

* **ci:** correct release-please changelog paths and de-flake upload e2e ([7051351](https://github.com/stkr22/inky-image-display/commit/705135125f33202ccd34333bbcb69e3ee8883d91))
* **ci:** correct release-please changelog paths and de-flake upload e2e ([8a0c2e7](https://github.com/stkr22/inky-image-display/commit/8a0c2e7e69ddff9ace8031e0f8e342c3a25525a6))

## [4.6.1](https://github.com/stkr22/inky-image-display/compare/controller-v4.6.0...controller-v4.6.1) (2026-08-24)


### Bug Fixes

* **deps:** refresh all dependencies and migrate off EOL httpx ([a93a8e1](https://github.com/stkr22/inky-image-display/commit/a93a8e15b2c57ee5996eb5630ad8e94e7699ce95))
* **deps:** refresh all dependencies and migrate off EOL httpx ([ccf3f93](https://github.com/stkr22/inky-image-display/commit/ccf3f932cb1df0a7bdd5d65fcaba4013b3d560c9))

## [4.6.0](https://github.com/stkr22/inky-image-display/compare/controller-v4.5.2...controller-v4.6.0) (2026-07-21)


### Features

* anchor job schedules to a fixed interval grid ([1f4e02a](https://github.com/stkr22/inky-image-display/commit/1f4e02a8aef89ef05df06fd5f0c4aa9631bdcf62))
* anchor job schedules to a fixed interval grid ([0762dbb](https://github.com/stkr22/inky-image-display/commit/0762dbb55c57c8ec39566af532c8fc1148679ab4))

## [4.5.2](https://github.com/stkr22/inky-image-display/compare/controller-v4.5.1...controller-v4.5.2) (2026-07-11)


### Bug Fixes

* stop failed-refresh halt from outliving the controller retry ([33a537d](https://github.com/stkr22/inky-image-display/commit/33a537d26112658a7f15f3ee8302cc09a81d78ac))

## [4.5.1](https://github.com/stkr22/inky-image-display/compare/controller-v4.5.0...controller-v4.5.1) (2026-07-10)


### Bug Fixes

* **controller:** stop powering off EL133UF1 mid-refresh ([82a0b65](https://github.com/stkr22/inky-image-display/commit/82a0b65790cf4ebbf2a780e6ef1376dba2c211f1))
* **controller:** stop powering off EL133UF1 mid-refresh ([ff0ab74](https://github.com/stkr22/inky-image-display/commit/ff0ab74c475f14485adb05511dff5d3255d62d37))
* **controller:** type patched driver class as Any for ty ([d6b2283](https://github.com/stkr22/inky-image-display/commit/d6b2283824ff8d9e361623ffdb607003fce9d060))

## [4.5.0](https://github.com/stkr22/inky-image-display/compare/controller-v4.4.1...controller-v4.5.0) (2026-07-05)


### Features

* **auth:** optional OIDC auth, guest invite links, machine tokens ([d9efe13](https://github.com/stkr22/inky-image-display/commit/d9efe13edf8bd8545e2ee4b76856d22f51a33ecc))
* **auth:** optional OIDC auth, guest invite links, machine tokens ([4086244](https://github.com/stkr22/inky-image-display/commit/4086244b9be7332480d2b1142f3764bf9b367a9d))

## [4.4.1](https://github.com/stkr22/inky-image-display/compare/controller-v4.4.0...controller-v4.4.1) (2026-06-14)


### Bug Fixes

* correct BUSY-pin polarity so healthy 13.3 refreshes aren't flagged as stalled ([ad9c3f8](https://github.com/stkr22/inky-image-display/commit/ad9c3f8ea581fcb5224a7954ce6c014ed139ad57))
* correct BUSY-pin polarity so healthy 13.3 refreshes aren't flagged as stalled ([fff8b68](https://github.com/stkr22/inky-image-display/commit/fff8b686f60ffa4cfcdf6afb7076df9316f80eb7))

## [4.4.0](https://github.com/stkr22/inky-image-display/compare/controller-v4.3.0...controller-v4.4.0) (2026-06-14)


### Features

* stop auto-dispatching images to devices with a failed refresh ([c08c683](https://github.com/stkr22/inky-image-display/commit/c08c68363d038d1d315de853757f59138ca4a512))
* stop auto-dispatching images to devices with a failed refresh ([fc9745e](https://github.com/stkr22/inky-image-display/commit/fc9745e625aa9b4221743c456f5a6f9e2890eae8))

## [4.3.0](https://github.com/stkr22/inky-image-display/compare/controller-v4.2.0...controller-v4.3.0) (2026-06-13)


### Features

* detect silent 13.3 refresh stalls via BUSY-pin watching ([711bb2d](https://github.com/stkr22/inky-image-display/commit/711bb2dbee61f7b971b3cfea6f232982afa263b6))
* detect silent 13.3 refresh stalls via BUSY-pin watching ([d80c4cb](https://github.com/stkr22/inky-image-display/commit/d80c4cbd722cc9abd29e99a5b0ed774c32cb872c))

## [4.2.0](https://github.com/stkr22/inky-image-display/compare/controller-v4.1.0...controller-v4.2.0) (2026-06-13)


### Features

* richer painterly defaults for Spectra 6 generation ([6302e3a](https://github.com/stkr22/inky-image-display/commit/6302e3a4dcc66c0adfd7e205e39928ccda94aa3f))


### Bug Fixes

* keep benign Inky ResourceWarning out of the refresh log ([22732ab](https://github.com/stkr22/inky-image-display/commit/22732ab267fcdfb5260f92e0ff2444c8f6412330))

## [4.1.0](https://github.com/stkr22/inky-image-display/compare/controller-v4.0.0...controller-v4.1.0) (2026-06-13)


### Features

* detect stalled display refreshes and surface them in the UI ([3b41021](https://github.com/stkr22/inky-image-display/commit/3b4102172ada7bd72e8b759d7313572af61711d9))

## [4.0.0](https://github.com/stkr22/inky-image-display/compare/controller-v3.0.0...controller-v4.0.0) (2026-06-12)


### ⚠ BREAKING CHANGES

* replace NiceGUI UI with React frontend served by the API

### Features

* replace NiceGUI UI with React frontend served by the API ([701586a](https://github.com/stkr22/inky-image-display/commit/701586a95621eb09445ddae757f00d69ad0b3ad5))

## [3.0.0](https://github.com/stkr22/inky-image-display/compare/controller-v2.2.1...controller-v3.0.0) (2026-05-15)


### ⚠ BREAKING CHANGES

* ``DisplayInfo`` removed; ``DeviceRegistration`` reshaped; ``Device`` and both job models swap their spec / ``target_device_id`` fields for FKs to ``device_profiles``. Controllers must upgrade with the API.

### Features

* introduce device profiles to replace per-device hardware specs ([1268bbe](https://github.com/stkr22/inky-image-display/commit/1268bbe592b6fb6d92697b04ea09df1557582a5d))


### Bug Fixes

* **deps:** bump inky-image-display-shared pin to ~=3.0 ([b49cc93](https://github.com/stkr22/inky-image-display/commit/b49cc9394cf08cb63e16b096019e3f0ea3c261bc))

## [2.2.1](https://github.com/stkr22/inky-image-display/compare/controller-v2.2.0...controller-v2.2.1) (2026-05-13)


### Bug Fixes

* **deps:** require inky-image-display-shared ~=2.2 across packages ([61969a8](https://github.com/stkr22/inky-image-display/commit/61969a8e0dda3cec7de5d615f4a386258dab65dc))

## [2.2.0](https://github.com/stkr22/inky-image-display/compare/controller-v2.1.0...controller-v2.2.0) (2026-05-12)


### Features

* **controller:** centralize MQTT/S3 settings via registration response ([c030539](https://github.com/stkr22/inky-image-display/commit/c0305392c739f90bbc53733585932bcf0f25d7d1))
* **controller:** centralize MQTT/S3 settings via registration response ([b8c4c26](https://github.com/stkr22/inky-image-display/commit/b8c4c26d82877c816c7dd4e50f7021e270cc8d14))

## [2.1.0](https://github.com/stkr22/inky-image-display/compare/controller-v2.0.0...controller-v2.1.0) (2026-05-04)


### Features

* **mqtt:** :sparkles: support MQTT-over-WebSockets transport ([ebdeb53](https://github.com/stkr22/inky-image-display/commit/ebdeb53449877985ee40ec3bd4a74547d1bf7e12))
* **mqtt:** :sparkles: support MQTT-over-WebSockets transport ([7ea0154](https://github.com/stkr22/inky-image-display/commit/7ea0154e04159a8b020416880f72786b48fbc75a))


### Bug Fixes

* **controller:** :pushpin: tighten inky-image-display-shared pin ([4d339aa](https://github.com/stkr22/inky-image-display/commit/4d339aa535469fc4b4e1f62c704bc960fd1a26c8))
* **controller:** :pushpin: tighten inky-image-display-shared pin ([0fb8be7](https://github.com/stkr22/inky-image-display/commit/0fb8be7852df4dff2c14b2986054ebc5941ea778))

## [2.0.0](https://github.com/stkr22/inky-image-display/compare/controller-v1.0.3...controller-v2.0.0) (2026-05-04)


### ⚠ BREAKING CHANGES

* Devices and the API now require an MQTT broker. The /ws/devices/{id} WebSocket endpoint is removed; devices must call POST /api/devices/register over HTTP and connect to the broker. Controller env vars now require a CONTROLLER_ prefix (e.g. CONTROLLER_DEVICE__ID instead of DEVICE__ID); controller's API URL is HTTP not ws://. New required API setting: API_MQTT_HOST.

### Features

* :sparkles: replace device websocket transport with mqtt ([8d4fdcb](https://github.com/stkr22/inky-image-display/commit/8d4fdcbf3bf5981de675673eb25fb50fada46444))

## [1.0.3](https://github.com/stkr22/inky-image-display/compare/controller-v1.0.2...controller-v1.0.3) (2026-04-30)


### Bug Fixes

* **ws:** :bug: prevent stale-disconnect from clobbering live reconnects ([ebebfb6](https://github.com/stkr22/inky-image-display/commit/ebebfb631b4b4064acb3cb64b056a43a95ab315a))
* **ws:** :bug: prevent stale-disconnect from clobbering live reconnects ([1c7e285](https://github.com/stkr22/inky-image-display/commit/1c7e285f7c7bac00e2e76e919c479f2f740b29b7))

## [1.0.2](https://github.com/stkr22/inky-image-display/compare/controller-v1.0.1...controller-v1.0.2) (2026-04-26)


### Bug Fixes

* **controller:** :bug: bound MinIO HTTP timeouts ([e49d62a](https://github.com/stkr22/inky-image-display/commit/e49d62ae430e8c34eedeb11cc20e79889c44d619))
* **controller:** :bug: bound MinIO HTTP timeouts ([c4c423b](https://github.com/stkr22/inky-image-display/commit/c4c423bb35a477bbe392116f13e10f46204aafee))

## [1.0.1](https://github.com/stkr22/inky-image-display/compare/controller-v1.0.0...controller-v1.0.1) (2026-04-18)


### Bug Fixes

* :bug: pin inky-image-display-shared&gt;=0.3.0 in controller ([b852249](https://github.com/stkr22/inky-image-display/commit/b85224984b228fc4d2f5050ac48be783a998a471))
* :bug: pin inky-image-display-shared&gt;=0.3.0 in controller ([e6fdabe](https://github.com/stkr22/inky-image-display/commit/e6fdabe267f22b52a8d5445bf54e2a63e5f9176f))

## [1.0.0](https://github.com/stkr22/inky-image-display/compare/controller-v0.17.0...controller-v1.0.0) (2026-04-18)


### ⚠ BREAKING CHANGES

* drop support for python 3.12 and add python 3.14 support

### Features

* drop support for python 3.12 and add python 3.14 support ([e25fef7](https://github.com/stkr22/inky-image-display/commit/e25fef734d435a45734189ad0192840c658c62fd))
* drop support for python 3.12 and add python 3.14 support ([fbc18e0](https://github.com/stkr22/inky-image-display/commit/fbc18e090c8f19a125aad99c034407a9c4281f3b))


### Bug Fixes

* :bug: resolve websocket test hang with NullPool and temp-file SQLite ([38b2f60](https://github.com/stkr22/inky-image-display/commit/38b2f607efc320c3ad74a5c5b49cd139ec5b8d8d))

## [0.17.0](https://github.com/stkr22/inky-image-display/compare/controller-v0.16.0...controller-v0.17.0) (2026-04-18)


### Features

* :sparkles: add shared rich logging and fix sync service silent failures ([7b77ff3](https://github.com/stkr22/inky-image-display/commit/7b77ff30a7e97cc6fde52a7478e9b8e07e924735))

## [0.16.0](https://github.com/stkr22/inky-image-display/compare/controller-v0.15.0...controller-v0.16.0) (2026-04-16)


### Features

* :sparkles: add GET /health endpoint to api service ([1c05a87](https://github.com/stkr22/inky-image-display/commit/1c05a8711fbc8e94071f4692a3419190155baa27))
* :sparkles: add GET /health endpoint to api service ([479afb3](https://github.com/stkr22/inky-image-display/commit/479afb3a999f94753a19522ff7aeab35f71f59d9))

## [0.15.0](https://github.com/stkr22/inky-image-display/compare/controller-v0.14.0...controller-v0.15.0) (2026-04-16)


### Features

* :sparkles: add Inky display controller for Raspberry Pi ([bdb2752](https://github.com/stkr22/inky-image-display/commit/bdb27522529897129a36733b47960f0faea93198))
