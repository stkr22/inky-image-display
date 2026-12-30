"""Tests for image REST endpoints."""

import io
import json
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from inky_image_display_shared.models import Image
from inky_image_display_shared.time import utcnow
from PIL import Image as PILImage
from sqlmodel.ext.asyncio.session import AsyncSession
lazy from fastapi import FastAPI
lazy from fastapi.testclient import TestClient
lazy from sqlalchemy.ext.asyncio import AsyncEngine

from .conftest import add_images


class TestListImages:
    """Tests for GET /api/images."""

    def test_returns_seeded_image(self, client: TestClient, seed_image: Image):
        resp = client.get("/api/images")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) == 1
        assert data[0]["id"] == str(seed_image.id)

    @pytest.mark.usefixtures("seed_image")
    def test_filter_by_source_name(self, client: TestClient):
        resp = client.get("/api/images", params={"source_name": "manual"})
        assert len(resp.json()) == 1

        resp = client.get("/api/images", params={"source_name": "immich"})
        assert len(resp.json()) == 0

    @pytest.mark.usefixtures("seed_image")
    def test_filter_by_orientation(self, client: TestClient):
        resp = client.get("/api/images", params={"is_portrait": False})
        assert len(resp.json()) == 1

        resp = client.get("/api/images", params={"is_portrait": True})
        assert len(resp.json()) == 0


class TestGetImage:
    """Tests for GET /api/images/{image_id}."""

    def test_found(self, client: TestClient, seed_image: Image):
        resp = client.get(f"/api/images/{seed_image.id}")
        assert resp.status_code == 200
        assert resp.json()["title"] == "Test Image"

    def test_not_found(self, client: TestClient):
        resp = client.get("/api/images/00000000-0000-0000-0000-000000000000")
        assert resp.status_code == 404


class TestUploadImage:
    """Tests for POST /api/images."""

    def test_upload_success(self, test_app: FastAPI, client: TestClient):
        buf = io.BytesIO()
        PILImage.new("RGB", (1600, 1200), "red").save(buf, format="JPEG")
        buf.seek(0)

        metadata = json.dumps({"source_name": "test", "title": "Uploaded"})

        resp = client.post(
            "/api/images",
            files={"file": ("test.jpg", buf, "image/jpeg")},
            data={"metadata": metadata},
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["source_name"] == "test"
        assert data["title"] == "Uploaded"
        assert data["original_width"] == 1600
        assert data["original_height"] == 1200
        assert data["is_portrait"] is False

        # Verify S3 upload was called
        test_app.state.s3_service.upload_image.assert_called_once()


class TestDeleteImage:
    """Tests for DELETE /api/images/{image_id}."""

    def test_delete_success(self, client: TestClient, seed_image: Image):
        resp = client.delete(f"/api/images/{seed_image.id}")
        assert resp.status_code == 204

        # Verify gone
        resp = client.get(f"/api/images/{seed_image.id}")
        assert resp.status_code == 404

    def test_delete_not_found(self, client: TestClient):
        resp = client.delete("/api/images/00000000-0000-0000-0000-000000000000")
        assert resp.status_code == 404


@pytest.fixture
async def seed_immich_image(async_engine: AsyncEngine) -> Image:
    """Insert an Immich-sourced image with source_url and expires_at."""
    image = Image(
        id=uuid4(),
        source_name="test-job",
        storage_path="immich/abc123.jpg",
        source_url="immich://abc123",
        title="Immich Photo",
        original_width=1600,
        original_height=1200,
        is_portrait=False,
        expires_at=utcnow() - timedelta(days=1),
    )
    async with AsyncSession(async_engine) as session:
        session.add(image)
        await session.commit()
        await session.refresh(image)
    return image


class TestListImagesFilters:
    """Tests for new filter params on GET /api/images."""

    def test_filter_by_source_url_exact_match(self, client: TestClient, seed_immich_image: Image):
        resp = client.get("/api/images", params={"source_url": "immich://abc123"})
        assert resp.status_code == 200
        assert len(resp.json()) == 1
        assert resp.json()[0]["source_url"] == "immich://abc123"

        resp = client.get("/api/images", params={"source_url": "immich://other"})
        assert resp.json() == []

    def test_filter_by_source_url_prefix(self, client: TestClient, seed_immich_image: Image):
        resp = client.get("/api/images", params={"source_url_prefix": "immich://"})
        assert resp.status_code == 200
        assert len(resp.json()) == 1

    def test_filter_by_expires_before(self, client: TestClient, seed_immich_image: Image):
        # The seeded image expired one day ago: a now-cutoff matches it...
        resp = client.get("/api/images", params={"expires_before": utcnow().isoformat()})
        assert resp.status_code == 200
        assert len(resp.json()) == 1

        # ...but a cutoff before its expiry excludes it.
        past = (utcnow() - timedelta(days=2)).isoformat()
        resp = client.get("/api/images", params={"expires_before": past})
        assert resp.json() == []


class TestRegisterImage:
    """Tests for POST /api/images/register."""

    def test_register_success(self, client: TestClient):
        payload = {
            "source_name": "immich",
            "storage_path": "immich/asset123.jpg",
            "source_url": "immich://asset123",
            "title": "A synced photo",
            "original_width": 1600,
            "original_height": 1200,
            "is_portrait": False,
        }
        resp = client.post("/api/images/register", json=payload)
        assert resp.status_code == 201
        data = resp.json()
        assert data["storage_path"] == "immich/asset123.jpg"
        assert data["source_url"] == "immich://asset123"
        assert data["title"] == "A synced photo"

    def test_register_does_not_call_s3(self, test_app: FastAPI, client: TestClient):
        payload = {"storage_path": "immich/x.jpg"}
        client.post("/api/images/register", json=payload)
        test_app.state.s3_service.upload_image.assert_not_called()

    def test_register_with_expires_at(self, client: TestClient):
        # Sync workers send aware UTC; storage is naive UTC, so the instant
        # must survive the round-trip rather than be read as local time.
        resp = client.post(
            "/api/images/register",
            json={"storage_path": "immich/y.jpg", "expires_at": "2030-01-02T03:04:05+02:00"},
        )
        assert resp.status_code == 201
        expires = datetime.fromisoformat(resp.json()["expires_at"])
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=UTC)
        assert expires == datetime(2030, 1, 2, 1, 4, 5, tzinfo=UTC)

        fetched = client.get(f"/api/images/{resp.json()['id']}").json()
        assert fetched["expires_at"] == resp.json()["expires_at"]


class TestUpdateImage:
    """Tests for PUT /api/images/{image_id}."""

    def test_partial_update_sets_title_and_preserves_other_fields(self, client: TestClient, seed_image: Image):
        resp = client.put(f"/api/images/{seed_image.id}", json={"title": "New Title"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["title"] == "New Title"
        assert data["source_name"] == seed_image.source_name
        assert data["storage_path"] == seed_image.storage_path

    def test_update_not_found(self, client: TestClient):
        resp = client.put(
            "/api/images/00000000-0000-0000-0000-000000000000",
            json={"title": "Ghost"},
        )
        assert resp.status_code == 404


class TestSearchImages:
    """Tests for the free-text ``search`` filter on GET /api/images."""

    @pytest.fixture
    async def seed_searchable_images(self, async_engine: AsyncEngine) -> list[Image]:
        """Insert images with distinct title/description/tags content."""
        images = [
            Image(
                id=uuid4(),
                source_name="manual",
                storage_path="manual/sunset.jpg",
                title="Sunset over the Alps",
                is_portrait=False,
            ),
            Image(
                id=uuid4(),
                source_name="manual",
                storage_path="manual/portrait.jpg",
                title="Untitled",
                description="A heron at the lake during sunset",
                is_portrait=True,
            ),
            Image(
                id=uuid4(),
                source_name="manual",
                storage_path="manual/tagged.jpg",
                title="City",
                tags="architecture, night",
                is_portrait=False,
            ),
        ]
        async with AsyncSession(async_engine) as session:
            for image in images:
                session.add(image)
            await session.commit()
        return images

    @pytest.mark.usefixtures("seed_searchable_images")
    def test_search_matches_title_case_insensitive(self, client: TestClient):
        resp = client.get("/api/images", params={"search": "alps"})
        assert resp.status_code == 200
        assert [img["title"] for img in resp.json()] == ["Sunset over the Alps"]

        resp = client.get("/api/images", params={"search": "nonexistent"})
        assert resp.json() == []

    @pytest.mark.usefixtures("seed_searchable_images")
    def test_search_matches_description_and_title(self, client: TestClient):
        resp = client.get("/api/images", params={"search": "sunset"})
        assert len(resp.json()) == 2

    @pytest.mark.usefixtures("seed_searchable_images")
    def test_search_matches_tags(self, client: TestClient):
        resp = client.get("/api/images", params={"search": "architecture"})
        assert [img["title"] for img in resp.json()] == ["City"]


class TestImageStats:
    """Tests for GET /api/images/stats."""

    @pytest.fixture
    async def seed_mixed_sources(self, async_engine: AsyncEngine) -> None:
        """Insert one manual and two immich images."""
        async with AsyncSession(async_engine) as session:
            session.add(Image(id=uuid4(), source_name="manual", storage_path="manual/a.jpg", is_portrait=False))
            for index in range(2):
                session.add(
                    Image(
                        id=uuid4(),
                        source_name="immich",
                        storage_path=f"immich/{index}.jpg",
                        is_portrait=False,
                    )
                )
            await session.commit()

    def test_empty_library(self, client: TestClient):
        resp = client.get("/api/images/stats")
        assert resp.status_code == 200
        assert resp.json() == {"total": 0, "by_source": {}}

    @pytest.mark.usefixtures("seed_mixed_sources")
    def test_counts_grouped_by_source(self, client: TestClient):
        resp = client.get("/api/images/stats")
        assert resp.status_code == 200
        assert resp.json() == {"total": 3, "by_source": {"manual": 1, "immich": 2}}


class TestImagesTotalCount:
    """``X-Total-Count`` reports the filtered total, not the page size."""

    async def test_header_reports_filtered_total(self, client: TestClient, async_engine: AsyncEngine) -> None:
        await add_images(async_engine, 7)
        response = client.get("/api/images", params={"limit": 3})
        assert len(response.json()) == 3
        assert response.headers["X-Total-Count"] == "7"

    async def test_excluded_filter(self, client: TestClient, async_engine: AsyncEngine) -> None:
        images = await add_images(async_engine, 3)
        update = client.put(f"/api/images/{images[0].id}", json={"excluded_from_rotation": True})
        assert update.status_code == 200
        assert update.json()["excluded_from_rotation"] is True

        excluded = client.get("/api/images", params={"excluded": "true"})
        assert [img["id"] for img in excluded.json()] == [str(images[0].id)]
        assert excluded.headers["X-Total-Count"] == "1"
