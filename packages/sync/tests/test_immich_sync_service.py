from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4
lazy from collections.abc import AsyncIterator

import pytest
from inky_image_display_shared.schemas.responses import (
    DeviceProfileResponse,
    DeviceResponse,
    ImageResponse,
    SyncJobResponse,
)
from inky_image_display_shared.time import utcnow
from inky_image_display_sync.api_client import ImageTooSmallError
from inky_image_display_sync.immich.api_client import ImmichDisplayAPIClient
from inky_image_display_sync.immich.client import SearchFilterCombo
from inky_image_display_sync.immich.config import DeviceRequirements, ImmichSyncConfig
from inky_image_display_sync.immich.models import ImmichAsset, ImmichExifInfo
from inky_image_display_sync.immich.sync_service import (
    CleanupResult,
    ImmichSyncService,
    ProcessResult,
    SyncResult,
)
from inky_image_display_sync.storage import S3WriterConfig

_NOW = utcnow()


def _make_service(
    api_client: ImmichDisplayAPIClient | MagicMock | None = None,
    retention_days: int = 7,
) -> ImmichSyncService:
    """Create an ImmichSyncService with mocked dependencies."""
    if api_client is None:
        api_client = AsyncMock(spec=ImmichDisplayAPIClient)
    logger = MagicMock()
    sync_config = ImmichSyncConfig(
        _env_file=None,
        retention_days=retention_days,
    )
    s3_config = S3WriterConfig(
        endpoint="localhost:9000",
        bucket="test-bucket",
        secure=False,
        access_key="test-key",
        secret_key="test-secret",
    )
    with patch("inky_image_display_sync.immich.sync_service.ImmichClient"):
        service = ImmichSyncService(
            api_client=api_client,
            logger=logger,
            connection_config=MagicMock(),
            sync_config=sync_config,
            s3_config=s3_config,
        )
    service.storage = AsyncMock()
    return service


def _make_image_item(
    *,
    source_id: str | None = "test-asset",
    expires_at: datetime | None = None,
    width: int | None = 1600,
    height: int | None = 1200,
) -> ImageResponse:
    return ImageResponse(
        id=uuid4(),
        source_name="immich",
        source_id=source_id,
        sync_job_name="test-job",
        storage_path=f"immich/{source_id}.jpg",
        source_url=None,
        title=None,
        description=None,
        author=None,
        original_width=width,
        original_height=height,
        is_portrait=False,
        display_duration_seconds=None,
        priority=0,
        last_displayed_at=None,
        expires_at=expires_at,
        created_at=_NOW,
        tags=None,
    )


def _make_device_item(current_image_id=None) -> DeviceResponse:
    return DeviceResponse(
        id=uuid4(),
        device_id="test-display",
        room=None,
        device_profile_id=uuid4(),
        display_orientation="landscape",
        is_online=True,
        current_image_id=current_image_id,
        claimed_by_grid_id=None,
        displayed_since=None,
        scheduled_next_at=_NOW,
        last_seen=_NOW,
    )


class TestCleanupExpiredImages:
    @pytest.mark.asyncio
    async def test_no_expired_images_returns_empty_result(self) -> None:
        api_client = AsyncMock(spec=ImmichDisplayAPIClient)
        api_client.list_all_images.return_value = []
        service = _make_service(api_client=api_client)

        result, _deleted_by_job = await service._cleanup_expired_images()

        assert result.expired == 0
        assert result.deleted == 0

    @pytest.mark.asyncio
    async def test_expired_images_deleted_via_api(self) -> None:
        api_client = AsyncMock(spec=ImmichDisplayAPIClient)
        expired_image = _make_image_item(expires_at=utcnow() - timedelta(days=1))
        api_client.list_all_images.return_value = [expired_image]
        api_client.get_devices.return_value = []
        service = _make_service(api_client=api_client)

        result, _deleted_by_job = await service._cleanup_expired_images()

        assert result.expired == 1
        assert result.deleted == 1
        assert result.protected == 0
        api_client.delete_image.assert_called_once_with(expired_image.id)
        # Only Immich's own images are candidates; other sources expire on their own terms.
        assert api_client.list_all_images.call_args.kwargs["source_name"] == "immich"

    @pytest.mark.asyncio
    async def test_currently_displayed_images_protected(self) -> None:
        api_client = AsyncMock(spec=ImmichDisplayAPIClient)
        expired_image = _make_image_item(expires_at=utcnow() - timedelta(days=1))
        api_client.list_all_images.return_value = [expired_image]
        # The expired image's ID is in use by a device
        api_client.get_devices.return_value = [_make_device_item(current_image_id=expired_image.id)]
        service = _make_service(api_client=api_client)

        result, _deleted_by_job = await service._cleanup_expired_images()

        assert result.expired == 1
        assert result.deleted == 0
        assert result.protected == 1
        api_client.delete_image.assert_not_called()

    @pytest.mark.asyncio
    async def test_api_failure_counts_storage_error(self) -> None:
        api_client = AsyncMock(spec=ImmichDisplayAPIClient)
        expired_image = _make_image_item(expires_at=utcnow() - timedelta(days=1))
        api_client.list_all_images.return_value = [expired_image]
        api_client.get_devices.return_value = []
        api_client.delete_image.side_effect = Exception("API connection failed")
        service = _make_service(api_client=api_client)

        result, _deleted_by_job = await service._cleanup_expired_images()

        assert result.deleted == 0
        assert result.storage_errors == 1


@pytest.mark.parametrize(("retention_days", "cleanup_calls"), [(0, 0), (7, 1)])
async def test_cleanup_runs_only_with_positive_retention(retention_days: int, cleanup_calls: int) -> None:
    api_client = AsyncMock(spec=ImmichDisplayAPIClient)
    api_client.get_active_sync_jobs.return_value = [_make_random_job(max_images=10)]
    service = _make_service(api_client=api_client, retention_days=retention_days)

    with (
        patch.object(service, "_cleanup_expired_images", new_callable=AsyncMock) as mock_cleanup,
        patch.object(service, "_count_job_images", new_callable=AsyncMock, return_value=10),
    ):
        mock_cleanup.return_value = (CleanupResult(), {})
        await service.sync_jobs(all_active=True)

    assert mock_cleanup.await_count == cleanup_calls


@pytest.mark.asyncio
async def test_cleanup_called_before_capacity_check() -> None:
    """Verify cleanup runs before a job's per-job capacity check."""
    api_client = AsyncMock(spec=ImmichDisplayAPIClient)
    api_client.get_active_sync_jobs.return_value = [_make_random_job(max_images=5)]

    call_order: list[str] = []

    async def mock_cleanup() -> tuple[CleanupResult, dict[str, int]]:
        call_order.append("cleanup")
        return CleanupResult(expired=3, deleted=3), {}

    async def mock_count(_job_name: str) -> int:
        call_order.append("count")
        return 5  # At limit

    service = _make_service(api_client=api_client, retention_days=7)

    with (
        patch.object(service, "_cleanup_expired_images", side_effect=mock_cleanup),
        patch.object(service, "_count_job_images", side_effect=mock_count),
    ):
        await service.sync_jobs(all_active=True)

    assert call_order[0] == "cleanup"
    assert "count" in call_order


def _make_profile_item(width: int = 1600, height: int = 1200) -> DeviceProfileResponse:
    return DeviceProfileResponse(
        id=uuid4(),
        key="inky_impression_13_spectra6",
        name="Test profile",
        width=width,
        height=height,
        physical_width_cm=27.0,
        physical_height_cm=20.0,
        model="test-model",
        is_default=True,
        created_at=_NOW,
        updated_at=_NOW,
    )


class TestGetDeviceRequirementsPortrait:
    """Test that _get_device_requirements swaps dimensions for portrait orientation."""

    def _service(self) -> ImmichSyncService:
        api_client = AsyncMock(spec=ImmichDisplayAPIClient)
        api_client.get_device_profile.return_value = _make_profile_item()
        service = ImmichSyncService.__new__(ImmichSyncService)
        service.api_client = api_client
        service.logger = MagicMock()
        return service

    @pytest.mark.asyncio
    async def test_landscape_and_none_preserve_dimensions(self) -> None:
        service = self._service()

        reqs = await service._get_device_requirements(uuid4(), "landscape")
        assert (reqs.width, reqs.height, reqs.orientation) == (1600, 1200, "landscape")

        # Missing orientation defaults to landscape.
        reqs = await service._get_device_requirements(uuid4(), None)
        assert (reqs.width, reqs.height, reqs.orientation) == (1600, 1200, "landscape")

    @pytest.mark.asyncio
    async def test_portrait_swaps_dimensions(self) -> None:
        service = self._service()

        reqs = await service._get_device_requirements(uuid4(), "portrait")

        assert reqs.width == 1200
        assert reqs.height == 1600
        assert reqs.orientation == "portrait"


class TestFilterAssets:
    """Test _filter_assets uses top-level dimensions with EXIF fallback."""

    def _make_service(self) -> ImmichSyncService:
        with patch("inky_image_display_sync.immich.sync_service.ImmichClient"):
            service = ImmichSyncService(
                api_client=AsyncMock(spec=ImmichDisplayAPIClient),
                logger=MagicMock(),
                connection_config=MagicMock(),
                sync_config=ImmichSyncConfig(),
                s3_config=S3WriterConfig(
                    endpoint="localhost:9000",
                    bucket="test",
                    secure=False,
                    access_key="k",
                    secret_key="s",
                ),
            )
        service.storage = AsyncMock()
        return service

    def _make_asset(
        self,
        asset_id: str = "a1",
        width: int | None = None,
        height: int | None = None,
        exif_width: int | None = None,
        exif_height: int | None = None,
    ) -> ImmichAsset:
        exif = None
        if exif_width is not None or exif_height is not None:
            exif = ImmichExifInfo(exifImageWidth=exif_width, exifImageHeight=exif_height)
        return ImmichAsset(
            id=asset_id,
            type="IMAGE",
            fileCreatedAt=utcnow(),
            width=width,
            height=height,
            exifInfo=exif,
        )

    def _make_job(self, count: int = 10) -> SyncJobResponse:
        return _make_random_job(count=count)

    def _landscape_reqs(self) -> DeviceRequirements:
        return DeviceRequirements(width=1920, height=1080, orientation="landscape")

    def _portrait_reqs(self) -> DeviceRequirements:
        return DeviceRequirements(width=1080, height=1920, orientation="portrait")

    def test_top_level_dimensions_select_matching_orientation(self) -> None:
        service = self._make_service()
        assets = [
            self._make_asset("landscape", width=4000, height=3000),
            self._make_asset("portrait", width=3000, height=4000),
        ]
        landscape = service._filter_assets(assets, self._make_job(), self._landscape_reqs())
        assert [a.id for a in landscape] == ["landscape"]

        portrait = service._filter_assets(assets, self._make_job(), self._portrait_reqs())
        assert [a.id for a in portrait] == ["portrait"]

    def test_exif_fallback_when_no_top_level_dims(self) -> None:
        service = self._make_service()
        assets = [
            self._make_asset("exif-landscape", exif_width=4000, exif_height=3000),
        ]
        result = service._filter_assets(assets, self._make_job(), self._landscape_reqs())
        assert len(result) == 1
        assert result[0].id == "exif-landscape"

    def test_skips_asset_without_any_dimensions(self) -> None:
        service = self._make_service()
        assets = [self._make_asset("no-dims")]
        result = service._filter_assets(assets, self._make_job(), self._landscape_reqs())
        assert len(result) == 0

    def test_skips_undersized_assets(self) -> None:
        service = self._make_service()
        assets = [
            self._make_asset("too-small", width=800, height=600),
        ]
        result = service._filter_assets(assets, self._make_job(), self._landscape_reqs())
        assert len(result) == 0

    def test_limits_to_job_count(self) -> None:
        service = self._make_service()
        assets = [self._make_asset(f"a{i}", width=4000, height=3000) for i in range(20)]
        result = service._filter_assets(assets, self._make_job(count=5), self._landscape_reqs())
        assert len(result) == 5

    def test_top_level_preferred_over_exif(self) -> None:
        service = self._make_service()
        assets = [
            self._make_asset("mixed", width=4000, height=3000, exif_width=3000, exif_height=4000),
        ]
        result = service._filter_assets(assets, self._make_job(), self._landscape_reqs())
        assert len(result) == 1


class TestProcessAssetCallsApiForResize:
    """``_process_asset`` should forward bytes to the API for resize/crop and
    map an ``ImageTooSmallError`` to ``SKIPPED_UNDERSIZED``.
    """

    def _make_service(self) -> ImmichSyncService:
        with patch("inky_image_display_sync.immich.sync_service.ImmichClient"):
            service = ImmichSyncService(
                api_client=AsyncMock(spec=ImmichDisplayAPIClient),
                logger=MagicMock(),
                connection_config=MagicMock(),
                sync_config=ImmichSyncConfig(),
                s3_config=S3WriterConfig(
                    endpoint="localhost:9000",
                    bucket="test",
                    secure=False,
                    access_key="k",
                    secret_key="s",
                ),
            )
        service.storage = AsyncMock()
        service.storage.object_exists.return_value = False
        return service

    def _make_asset(self) -> ImmichAsset:
        return ImmichAsset(
            id="test-asset",
            type="IMAGE",
            fileCreatedAt=utcnow(),
            width=4000,
            height=3000,
        )

    def _make_job(self) -> SyncJobResponse:
        return _make_random_job()

    def _landscape_reqs(self) -> DeviceRequirements:
        return DeviceRequirements(width=1920, height=1080, orientation="landscape")

    @pytest.mark.asyncio
    async def test_processes_via_api_and_uploads(self) -> None:
        service = self._make_service()
        service.immich = MagicMock()

        async def fake_stream() -> AsyncIterator[bytes]:
            yield b"raw-image-data"

        service.immich.download_original = MagicMock(return_value=fake_stream())
        process_mock = AsyncMock(return_value=b"processed-image")

        with (
            patch.object(service.api_client, "process_image", process_mock),
            patch.object(service, "_find_existing_image", new_callable=AsyncMock, return_value=None),
            patch.object(service, "_upsert_image_record", new_callable=AsyncMock),
        ):
            result = await service._process_asset(self._make_asset(), self._make_job(), self._landscape_reqs())

        assert result == ProcessResult.DOWNLOADED
        process_mock.assert_awaited_once()
        # Payload uploaded to S3 must be the API's processed bytes, not the raw download.
        upload_kwargs = service.storage.upload_from_bytes.call_args.kwargs  # ty: ignore[missing-attribute]
        assert upload_kwargs["data"] == b"processed-image"

    @pytest.mark.asyncio
    async def test_too_small_maps_to_skipped_undersized(self) -> None:
        service = self._make_service()
        service.immich = MagicMock()

        async def fake_stream() -> AsyncIterator[bytes]:
            yield b"raw-image-data"

        service.immich.download_original = MagicMock(return_value=fake_stream())
        process_mock = AsyncMock(side_effect=ImageTooSmallError("too small"))

        with (
            patch.object(service.api_client, "process_image", process_mock),
            patch.object(service, "_find_existing_image", new_callable=AsyncMock, return_value=None),
            patch.object(service, "_upsert_image_record", new_callable=AsyncMock),
        ):
            result = await service._process_asset(self._make_asset(), self._make_job(), self._landscape_reqs())

        assert result == ProcessResult.SKIPPED_UNDERSIZED
        service.storage.upload_from_bytes.assert_not_called()  # ty: ignore[missing-attribute]


def _make_random_job(**overrides: object) -> SyncJobResponse:
    fields: dict[str, object] = {
        "id": uuid4(),
        "name": "test-job",
        "is_active": True,
        "target_device_profile_id": uuid4(),
        "orientation": None,
        "strategy": "RANDOM",
        "query": None,
        "count": 10,
        "max_images": 10,
        "random_pick": False,
        "overfetch_multiplier": 3,
        "album_ids": None,
        "person_ids": None,
        "tag_ids": None,
        "album_match_mode": "all",
        "person_match_mode": "all",
        "is_favorite": None,
        "city": None,
        "state": None,
        "country": None,
        "taken_after": None,
        "taken_before": None,
        "rating": None,
        "created_at": _NOW,
        "updated_at": _NOW,
    }
    fields.update(overrides)
    return SyncJobResponse.model_validate(fields)


def _make_landscape_asset(asset_id: str) -> ImmichAsset:
    return ImmichAsset(
        id=asset_id,
        type="IMAGE",
        fileCreatedAt=utcnow(),
        width=4000,
        height=3000,
    )


class TestFetchRandomPool:
    """``_fetch_random_pool`` builds the candidate pool with per-combo union."""

    @pytest.mark.parametrize(
        ("overrides", "expected_combo"),
        [
            ({}, SearchFilterCombo(album_ids=None, person_ids=None, tag_ids=None)),
            ({"tag_ids": ["t1"]}, SearchFilterCombo(album_ids=None, person_ids=None, tag_ids=["t1"])),
            # 'all' keeps Immich's native intersection: one query, full list.
            (
                {"album_ids": ["al1", "al2"]},
                SearchFilterCombo(album_ids=["al1", "al2"], person_ids=None, tag_ids=None),
            ),
        ],
        ids=["no-filters", "single-tag", "albums-all-mode"],
    )
    async def test_single_combo_is_one_query(self, overrides: dict, expected_combo: SearchFilterCombo) -> None:
        service = _make_service()
        service.immich = AsyncMock()
        assets = [_make_landscape_asset("a1")]
        service.immich.search_random.return_value = assets

        result = await service._fetch_random_pool(_make_random_job(**overrides), fetch_count=30)

        assert result == assets
        service.immich.search_random.assert_awaited_once()
        assert service.immich.search_random.call_args.kwargs["combo"] == expected_combo

    @pytest.mark.asyncio
    async def test_multi_tag_union_dedupes(self) -> None:
        service = _make_service()
        service.immich = AsyncMock()
        a1, a2, a3 = (_make_landscape_asset("a1"), _make_landscape_asset("a2"), _make_landscape_asset("a3"))
        # a2 appears under both tags and must be deduped.
        service.immich.search_random.side_effect = [[a1, a2], [a2, a3]]

        result = await service._fetch_random_pool(_make_random_job(tag_ids=["t1", "t2"]), fetch_count=30)

        # Set membership — order is shuffled, so never assert list order.
        assert {a.id for a in result} == {"a1", "a2", "a3"}
        assert service.immich.search_random.await_count == 2
        overrides = {tuple(c.kwargs["combo"].tag_ids) for c in service.immich.search_random.call_args_list}
        assert overrides == {("t1",), ("t2",)}

    @pytest.mark.asyncio
    async def test_albums_any_mode_unions_per_album(self) -> None:
        service = _make_service()
        service.immich = AsyncMock()
        a1, a2 = _make_landscape_asset("a1"), _make_landscape_asset("a2")
        service.immich.search_random.side_effect = [[a1], [a1, a2]]

        result = await service._fetch_random_pool(
            _make_random_job(album_ids=["al1", "al2"], album_match_mode="any"), fetch_count=30
        )

        assert {a.id for a in result} == {"a1", "a2"}
        assert service.immich.search_random.await_count == 2
        albums = {tuple(c.kwargs["combo"].album_ids) for c in service.immich.search_random.call_args_list}
        assert albums == {("al1",), ("al2",)}

    @pytest.mark.asyncio
    async def test_any_modes_cartesian_across_fields(self) -> None:
        service = _make_service()
        service.immich = AsyncMock()
        service.immich.search_random.return_value = [_make_landscape_asset("a1")]

        await service._fetch_random_pool(
            _make_random_job(
                album_ids=["al1", "al2"],
                person_ids=["p1", "p2"],
                album_match_mode="any",
                person_match_mode="any",
            ),
            fetch_count=30,
        )

        # (any of 2 albums) x (any of 2 persons) = 4 single-id queries whose
        # union is exactly per-field OR with AND between the fields.
        assert service.immich.search_random.await_count == 4
        combos = {
            (tuple(c.kwargs["combo"].album_ids), tuple(c.kwargs["combo"].person_ids))
            for c in service.immich.search_random.call_args_list
        }
        assert combos == {
            (("al1",), ("p1",)),
            (("al1",), ("p2",)),
            (("al2",), ("p1",)),
            (("al2",), ("p2",)),
        }

    @pytest.mark.asyncio
    async def test_multi_tag_shuffled_single_tag_not(self) -> None:
        service = _make_service()
        service.immich = AsyncMock()
        service.immich.search_random.return_value = [_make_landscape_asset("a1")]

        with patch("inky_image_display_sync.immich.sync_service.random.shuffle") as shuffle_mock:
            await service._fetch_random_pool(_make_random_job(tag_ids=["t1"]), fetch_count=30)
            shuffle_mock.assert_not_called()  # single tag: results already random

            service.immich.search_random.side_effect = [[_make_landscape_asset("a1")], [_make_landscape_asset("a2")]]
            await service._fetch_random_pool(_make_random_job(tag_ids=["t1", "t2"]), fetch_count=30)
            shuffle_mock.assert_called_once()  # multi-tag union mixed before truncation


class TestFetchSmartPool:
    """``_fetch_smart_pool`` mirrors the union trick with rank-fair merging."""

    @pytest.mark.asyncio
    async def test_single_combo_delegates_with_enrichment(self) -> None:
        service = _make_service()
        service.immich = AsyncMock()
        assets = [_make_landscape_asset("a1")]
        service.immich.search_smart.return_value = assets

        job = _make_random_job(strategy="SMART", query="beach", album_ids=["al1", "al2"])
        result = await service._fetch_smart_pool(job, fetch_count=30)

        assert result == assets
        # One combination: the plain search_smart path (with its built-in
        # enrichment) is used, no separate enrich_assets pass.
        service.immich.search_smart.assert_awaited_once()
        assert "enrich_with_people" not in service.immich.search_smart.call_args.kwargs
        service.immich.enrich_assets.assert_not_called()

    @pytest.mark.asyncio
    async def test_multi_tag_smart_keeps_and_semantics(self) -> None:
        service = _make_service()
        service.immich = AsyncMock()
        service.immich.search_smart.return_value = [_make_landscape_asset("a1")]

        await service._fetch_smart_pool(
            _make_random_job(strategy="SMART", query="beach", tag_ids=["t1", "t2"]), fetch_count=30
        )

        service.immich.search_smart.assert_awaited_once()
        assert service.immich.search_smart.call_args.kwargs["combo"].tag_ids == ["t1", "t2"]

    @pytest.mark.asyncio
    async def test_any_mode_merges_rank_fair_and_enriches_once(self) -> None:
        service = _make_service()
        service.immich = AsyncMock()
        a1, a2, a3 = (_make_landscape_asset("a1"), _make_landscape_asset("a2"), _make_landscape_asset("a3"))
        # a1 is the top match of both combos and must be deduped.
        service.immich.search_smart.side_effect = [[a1, a2], [a1, a3]]
        service.immich.enrich_assets.side_effect = lambda assets: assets

        job = _make_random_job(strategy="SMART", query="beach", person_ids=["p1", "p2"], person_match_mode="any")
        result = await service._fetch_smart_pool(job, fetch_count=30)

        # Round-robin by rank: both combos' top matches come first.
        assert [a.id for a in result] == ["a1", "a2", "a3"]
        assert service.immich.search_smart.await_count == 2
        assert all(c.kwargs["enrich_with_people"] is False for c in service.immich.search_smart.call_args_list)
        service.immich.enrich_assets.assert_awaited_once()

    @pytest.mark.asyncio
    async def test_merged_pool_capped_at_fetch_count(self) -> None:
        service = _make_service()
        service.immich = AsyncMock()
        first = [_make_landscape_asset(f"x{i}") for i in range(4)]
        second = [_make_landscape_asset(f"y{i}") for i in range(4)]
        service.immich.search_smart.side_effect = [first, second]
        service.immich.enrich_assets.side_effect = lambda assets: assets

        job = _make_random_job(strategy="SMART", query="beach", album_ids=["al1", "al2"], album_match_mode="any")
        result = await service._fetch_smart_pool(job, fetch_count=5)

        # Cap keeps the rank-fair head: top ranks of each combo survive.
        assert [a.id for a in result] == ["x0", "y0", "x1", "y1", "x2"]


class TestSyncJobRandomFlow:
    """RANDOM jobs fetch a pool then filter down to job.count (no extra sampling)."""

    def _reqs(self) -> DeviceRequirements:
        return DeviceRequirements(width=1920, height=1080, orientation="landscape")

    @pytest.mark.asyncio
    async def test_multi_tag_job_filters_to_count(self) -> None:
        service = _make_service()
        pool = [_make_landscape_asset(f"a{i}") for i in range(20)]

        with (
            patch.object(service, "_get_device_requirements", new_callable=AsyncMock, return_value=self._reqs()),
            patch.object(service, "_fetch_random_pool", new_callable=AsyncMock, return_value=pool),
            patch.object(
                service, "_process_asset", new_callable=AsyncMock, return_value=ProcessResult.DOWNLOADED
            ) as process_mock,
        ):
            result = await service._sync_job(_make_random_job(count=5, tag_ids=["t1", "t2"]))

        assert result.filtered == 5
        assert process_mock.await_count == 5

    @pytest.mark.asyncio
    async def test_pool_smaller_than_count(self) -> None:
        service = _make_service()
        pool = [_make_landscape_asset(f"a{i}") for i in range(3)]

        with (
            patch.object(service, "_get_device_requirements", new_callable=AsyncMock, return_value=self._reqs()),
            patch.object(service, "_fetch_random_pool", new_callable=AsyncMock, return_value=pool),
            patch.object(
                service, "_process_asset", new_callable=AsyncMock, return_value=ProcessResult.DOWNLOADED
            ) as process_mock,
        ):
            result = await service._sync_job(_make_random_job(count=5))

        assert result.filtered == 3
        assert process_mock.await_count == 3

    @pytest.mark.asyncio
    async def test_smart_path_does_not_call_fetch_random_pool(self) -> None:
        service = _make_service()
        service.immich = AsyncMock()
        service.immich.search_smart.return_value = [_make_landscape_asset(f"a{i}") for i in range(5)]

        with (
            patch.object(service, "_get_device_requirements", new_callable=AsyncMock, return_value=self._reqs()),
            patch.object(service, "_fetch_random_pool", new_callable=AsyncMock) as fetch_pool_mock,
            patch.object(service, "_process_asset", new_callable=AsyncMock, return_value=ProcessResult.DOWNLOADED),
        ):
            await service._sync_job(_make_random_job(count=10, strategy="SMART", query="beach"))

        fetch_pool_mock.assert_not_called()
        service.immich.search_smart.assert_awaited_once()


class TestRunReporting:
    """Every job outcome must POST a run report — the UI's only feedback."""

    async def test_successful_job_reports_counts(self) -> None:
        api_client = AsyncMock(spec=ImmichDisplayAPIClient)
        job = _make_random_job(name="test-job", max_images=0)  # no cap check
        api_client.get_active_sync_jobs.return_value = [job]
        service = _make_service(api_client=api_client)

        sync_result = SyncResult(fetched=10, filtered=6, downloaded=4, skipped_existing=1, skipped_undersized=1)
        with (
            patch.object(
                service, "_cleanup_expired_images", new_callable=AsyncMock, return_value=(None, {"test-job": 2})
            ),
            patch.object(service, "_sync_job", new_callable=AsyncMock, return_value=sync_result),
        ):
            await service.sync_jobs(all_active=True)

        api_client.report_sync_run.assert_awaited_once()
        payload = api_client.report_sync_run.await_args.args[0]
        assert payload.job_type == "immich"
        assert payload.job_id == job.id
        assert payload.status == "success"
        assert payload.images_added == 4
        assert payload.images_skipped == 2
        assert payload.images_deleted == 2

    async def test_failed_job_reports_error_and_next_job_still_runs(self) -> None:
        api_client = AsyncMock(spec=ImmichDisplayAPIClient)
        api_client.get_active_sync_jobs.return_value = [
            _make_random_job(name="broken", max_images=0),
            _make_random_job(name="healthy", max_images=0),
        ]
        service = _make_service(api_client=api_client, retention_days=0)

        with patch.object(
            service, "_sync_job", new_callable=AsyncMock, side_effect=[RuntimeError("immich down"), SyncResult()]
        ):
            await service.sync_jobs(all_active=True)

        reports = [c.args[0] for c in api_client.report_sync_run.await_args_list]
        assert [(r.job_name, r.status) for r in reports] == [("broken", "error"), ("healthy", "success")]
        assert "immich down" in reports[0].error

    async def test_at_cap_skip_still_reports(self) -> None:
        api_client = AsyncMock(spec=ImmichDisplayAPIClient)
        api_client.get_active_sync_jobs.return_value = [_make_random_job(max_images=5)]
        service = _make_service(api_client=api_client, retention_days=0)

        with patch.object(service, "_count_job_images", new_callable=AsyncMock, return_value=5):
            await service.sync_jobs(all_active=True)

        payload = api_client.report_sync_run.await_args.args[0]
        assert payload.status == "success"
        assert payload.images_added == 0
        assert "max_images cap" in payload.detail

    async def test_cleanup_failure_after_claim_still_runs_and_reports_jobs(self) -> None:
        # The claim already advanced the schedules; a broken cleanup must not
        # take the claimed jobs (and their run reports) down with it.
        api_client = AsyncMock(spec=ImmichDisplayAPIClient)
        api_client.claim_due_sync_jobs.return_value = [_make_random_job(name="a"), _make_random_job(name="b")]
        service = _make_service(api_client=api_client, retention_days=7)

        with (
            patch.object(service, "_cleanup_expired_images", new_callable=AsyncMock, side_effect=RuntimeError("boom")),
            patch.object(service, "_count_job_images", new_callable=AsyncMock, return_value=0),
            patch.object(service, "_sync_job", new_callable=AsyncMock, return_value=SyncResult(downloaded=1)),
        ):
            await service.sync_jobs()

        reports = [c.args[0] for c in api_client.report_sync_run.await_args_list]
        assert [(r.job_name, r.status) for r in reports] == [("a", "success"), ("b", "success")]


class TestCountsAndCleanupScale:
    """Counting and cleanup must stay exact past one API page."""

    async def test_count_uses_the_api_total(self) -> None:
        api_client = AsyncMock(spec=ImmichDisplayAPIClient)
        api_client.count_images.return_value = 4321
        service = _make_service(api_client=api_client)

        assert await service._count_job_images("job") == 4321
        api_client.count_images.assert_awaited_once_with(source_name="immich", sync_job_name="job")

    async def test_cleanup_deletes_every_expired_image(self) -> None:
        api_client = AsyncMock(spec=ImmichDisplayAPIClient)
        expired = [_make_image_item(expires_at=_NOW - timedelta(days=1)) for _ in range(1200)]
        api_client.list_all_images.return_value = expired
        api_client.get_devices.return_value = []
        service = _make_service(api_client=api_client)

        result, _ = await service._cleanup_expired_images()

        assert result.deleted == 1200
        cutoff = api_client.list_all_images.call_args.kwargs["expires_before"]
        # Naive UTC, matching how the API stores expiries.
        assert cutoff.tzinfo is None
        assert abs((cutoff - utcnow()).total_seconds()) < 60


class TestSizeAwareStorage:
    """The same asset synced for two panel sizes must yield two images."""

    def _service(self, existing: list[ImageResponse]) -> tuple[ImmichSyncService, AsyncMock, AsyncMock]:
        api_client = AsyncMock(spec=ImmichDisplayAPIClient)
        api_client.find_images_by_source.return_value = existing
        api_client.process_image.return_value = b"jpeg"
        service = _make_service(api_client=api_client, retention_days=7)
        storage = AsyncMock()
        storage.object_exists.return_value = False
        service.storage = storage
        immich = MagicMock()

        async def fake_stream() -> AsyncIterator[bytes]:
            yield b"raw"

        immich.download_original = MagicMock(side_effect=lambda _id: fake_stream())
        immich.get_asset_albums = AsyncMock(return_value=[])
        service.immich = immich
        return service, api_client, storage

    async def test_storage_path_includes_target_size(self) -> None:
        service, api_client, storage = self._service(existing=[])
        reqs = DeviceRequirements(width=800, height=480, orientation="landscape")

        await service._process_asset(_make_landscape_asset("asset-1"), _make_random_job(), reqs)

        path = storage.upload_from_bytes.call_args.kwargs["object_path"]
        assert path == "immich/asset-1-800x480.jpg"
        assert api_client.register_image.call_args.args[0].storage_path == path

    async def test_existing_image_at_another_size_does_not_skip(self) -> None:
        service, _, storage = self._service(existing=[_make_image_item(source_id="asset-1", width=1600, height=1200)])
        reqs = DeviceRequirements(width=800, height=480, orientation="landscape")

        outcome = await service._process_asset(_make_landscape_asset("asset-1"), _make_random_job(), reqs)

        assert outcome == ProcessResult.DOWNLOADED
        storage.upload_from_bytes.assert_awaited_once()

    async def test_existing_image_at_same_size_skips(self) -> None:
        service, _, storage = self._service(existing=[_make_image_item(source_id="asset-1", width=800, height=480)])
        reqs = DeviceRequirements(width=800, height=480, orientation="landscape")

        outcome = await service._process_asset(_make_landscape_asset("asset-1"), _make_random_job(), reqs)

        assert outcome == ProcessResult.SKIPPED_EXISTING
        storage.upload_from_bytes.assert_not_awaited()

    async def test_expiry_is_naive_utc(self) -> None:
        service, api_client, _ = self._service(existing=[])
        reqs = DeviceRequirements(width=800, height=480, orientation="landscape")

        await service._process_asset(_make_landscape_asset("asset-1"), _make_random_job(), reqs)

        expires_at = api_client.register_image.call_args.args[0].expires_at
        assert expires_at.tzinfo is None
        assert timedelta(days=6, hours=23) < expires_at - utcnow() <= timedelta(days=7)
