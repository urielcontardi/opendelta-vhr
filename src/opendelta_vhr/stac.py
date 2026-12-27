# SPDX-License-Identifier: GPL-3.0-or-later
"""Open STAC multi-sensor client & COG windowed reader with strict CBERS-4A L4 guardrails."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any

import httpx
import numpy as np
import rasterio
from rasterio.transform import Affine
from rasterio.warp import Resampling, reproject, transform_bounds
from rasterio.windows import Window, from_bounds

from opendelta_vhr.config import (
    BYOKeyConnector,
    BYOKeyProviderConfig,
    CBERS4A_LAUNCH_DATE,
    OpenDeltaConfig,
)

logger = logging.getLogger(__name__)


class CbersProcessingLevelError(ValueError):
    """Raised when a non-L4 CBERS-4A scene (e.g., L2/L2B) is submitted to the VHR pipeline."""


@dataclass
class STACScene:
    """Normalized STAC item descriptor returned by open or BYO-Key catalogs."""

    scene_id: str
    collection: str
    sensor: str
    acquisition_date: str
    cloud_cover: float | None
    processing_level: str
    gsd_m: float
    catalog_url: str
    assets: dict[str, str]
    bbox: list[float] | None = None
    properties: dict[str, Any] = field(default_factory=dict)

    def to_metadata_dict(self) -> dict[str, Any]:
        return {
            "scene_id": self.scene_id,
            "collection": self.collection,
            "sensor": self.sensor,
            "acquisition_date": self.acquisition_date,
            "cloud_cover_scene_pct": self.cloud_cover,
            "processing_level": self.processing_level,
            "nominal_gsd_m": self.gsd_m,
            "catalog_url": self.catalog_url,
            "asset_keys": sorted(self.assets.keys()),
        }


@dataclass
class RasterWindow:
    """In-memory georeferenced raster cutout read via HTTP COG windowing."""

    data: np.ndarray  # shape: (bands, height, width)
    transform: Affine
    crs: Any
    nodata: float | int | None
    bounds_native: tuple[float, float, float, float]
    source_url: str
    scene_id: str
    coverage_ratio: float = 1.0


@dataclass
class CascadeSelection:
    """Result of the honest multi-sensor cascade for a single CAR property / AOI."""

    s2_anchor: STACScene | None
    s2_recent: STACScene | None
    cbers4a_l4_dn: STACScene | None
    cbers4a_l4_fused: STACScene | None
    sentinel1_sar: STACScene | None
    byo_vhr_scenes: list[STACScene] = field(default_factory=list)
    rejected_non_l4_count: int = 0
    sar_fallback_triggered: bool = False
    sar_fallback_reason: str | None = None
    optical_status: str = "optico_vhr_disponivel"
    notes: list[str] = field(default_factory=list)


_L4_TOKEN_RE = re.compile(r"(?:^|[_\-])L4(?:$|[_\-])", re.IGNORECASE)
_NON_L4_TOKEN_RE = re.compile(r"(?:^|[_\-])L(?:0|1|2|2A|2B|3)(?:$|[_\-])", re.IGNORECASE)


def validate_cbers4a_l4_item(item: dict[str, Any], collection: str | None = None) -> str:
    """Strictly validate that a CBERS-4A WPM item is orthorectified Level-4 (L4).

    Rejects L2, L2B, L1, or unverified processing levels to preserve geometric rigor
    before sub-pixel coregistration and PEC-PCD reporting.

    Returns the verified processing level string ("L4" or "L4-PCA-FUSED").
    Raises CbersProcessingLevelError for any non-L4 item.
    """
    item_id = str(item.get("id", ""))
    col_id = str(collection or item.get("collection", ""))
    props = item.get("properties", {}) or {}
    prop_level = str(
        props.get("processing:level")
        or props.get("bdc:processing_level")
        or props.get("level")
        or ""
    ).strip()

    # Reject explicit L2 / L2B / L1 tokens anywhere in collection, id, or property
    for label, text in (("collection", col_id), ("item_id", item_id), ("property", prop_level)):
        if text and _NON_L4_TOKEN_RE.search(text):
            raise CbersProcessingLevelError(
                f"Cena CBERS-4A rejeitada por nível não ortorretificado ({label}='{text}'). "
                "OpenDelta-VHR exige estritamente CBERS-4A WPM nível L4 ortorretificado (rejeita L2/L2B)."
            )

    # Accept INPE BDC official L4 collections
    col_upper = col_id.upper()
    if col_upper == "CB4A-WPM-PCA-FUSED-1":
        if "CBERS4A_WPM_PCA" in item_id.upper():
            return "L4-PCA-FUSED"
        raise CbersProcessingLevelError(
            f"Item '{item_id}' na coleção '{col_id}' não corresponde ao padrão oficial CBERS4A_WPM_PCA."
        )

    if _L4_TOKEN_RE.search(col_id) or _L4_TOKEN_RE.search(item_id) or _L4_TOKEN_RE.search(prop_level):
        return "L4"

    raise CbersProcessingLevelError(
        f"Cena CBERS-4A '{item_id}' (coleção '{col_id}') sem comprovação explícita de nível L4. "
        "Rejeitada preventivamente para evitar erro geométrico de cenas L2/L2B."
    )


def _extract_assets(item: dict[str, Any]) -> dict[str, str]:
    raw_assets = item.get("assets", {}) or {}
    return {k: v["href"] for k, v in raw_assets.items() if isinstance(v, dict) and v.get("href")}


class BYOKeySTACProvider:
    """Concrete BYO-Key STAC connector for state/commercial VHR catalogs (Planet TFO, SCCON, etc.)."""

    def __init__(self, config: BYOKeyProviderConfig, timeout_s: float = 25.0) -> None:
        self.config = config
        self.timeout_s = timeout_s

    def is_configured(self) -> bool:
        return bool(self.config.resolve_api_key())

    def search_scenes(
        self,
        bbox: tuple[float, float, float, float],
        start_date: str,
        end_date: str,
        max_cloud_cover: float = 20.0,
    ) -> list[dict[str, Any]]:
        if not self.is_configured():
            return []
        if self.config.protocol == "tms":
            return [
                {
                    "scene_id": f"{self.config.provider_name}_tms_template",
                    "collection": self.config.collection or "tms",
                    "sensor": self.config.provider_name,
                    "acquisition_date": end_date,
                    "cloud_cover": None,
                    "processing_level": "BYO-TMS",
                    "gsd_m": self.config.nominal_gsd_m,
                    "catalog_url": self.config.endpoint_url,
                    "assets": {"tms": self.config.endpoint_url},
                }
            ]
        payload: dict[str, Any] = {
            "bbox": list(bbox),
            "datetime": f"{start_date}T00:00:00Z/{end_date}T23:59:59Z",
            "limit": 10,
        }
        if self.config.collection:
            payload["collections"] = [self.config.collection]
        headers = {"Content-Type": "application/json", **self.config.build_headers()}
        with httpx.Client(timeout=self.timeout_s) as client:
            resp = client.post(f"{self.config.endpoint_url.rstrip('/')}/search", json=payload, headers=headers)
            resp.raise_for_status()
            features = resp.json().get("features", [])
        results = []
        for feat in features:
            cc = feat.get("properties", {}).get("eo:cloud_cover")
            if cc is not None and float(cc) > max_cloud_cover:
                continue
            results.append(
                {
                    "scene_id": feat["id"],
                    "collection": feat.get("collection", self.config.collection or "byo"),
                    "sensor": self.config.provider_name,
                    "acquisition_date": str(feat.get("properties", {}).get("datetime", ""))[:10],
                    "cloud_cover": float(cc) if cc is not None else None,
                    "processing_level": "BYO-VHR",
                    "gsd_m": self.config.nominal_gsd_m,
                    "catalog_url": self.config.endpoint_url,
                    "assets": _extract_assets(feat),
                }
            )
        return results


class OpenSTACClient:
    """Open STAC 1.0 client for Element84 Earth Search (S2) and INPE BDC (CBERS-4A L4 & S1 RTC)."""

    def __init__(self, config: OpenDeltaConfig | None = None) -> None:
        self.config = config or OpenDeltaConfig()
        self._client = httpx.Client(
            timeout=self.config.http_timeout_s,
            headers={"User-Agent": "OpenDelta-VHR/0.1 (GPL-3.0-or-later; InovaCAR-D2)"},
        )

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "OpenSTACClient":
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()

    def _post_search(self, base_url: str, payload: dict[str, Any]) -> list[dict[str, Any]]:
        url = f"{base_url.rstrip('/')}/search"
        resp = self._client.post(url, json=payload)
        resp.raise_for_status()
        data = resp.json()
        return list(data.get("features", []))

    def search_sentinel2(
        self,
        bbox: tuple[float, float, float, float],
        start_date: str,
        end_date: str,
        max_cloud_cover: float | None = None,
        limit: int = 12,
    ) -> list[STACScene]:
        """Query Element84 Earth Search for Sentinel-2 L2A scenes sorted by cloud cover then recency."""
        cloud_lim = max_cloud_cover if max_cloud_cover is not None else self.config.max_optical_cloud_cover
        payload: dict[str, Any] = {
            "collections": [self.config.sentinel2_collection],
            "bbox": list(bbox),
            "datetime": f"{start_date}T00:00:00Z/{end_date}T23:59:59Z",
            "query": {"eo:cloud_cover": {"lt": cloud_lim}},
            "limit": limit,
        }
        features = self._post_search(self.config.element84_stac_url, payload)
        scenes: list[STACScene] = []
        for feat in features:
            props = feat.get("properties", {}) or {}
            assets = _extract_assets(feat)
            if not {"red", "green", "blue", "nir"}.issubset(assets.keys()):
                continue
            scenes.append(
                STACScene(
                    scene_id=feat["id"],
                    collection=feat.get("collection", self.config.sentinel2_collection),
                    sensor="Sentinel-2 L2A",
                    acquisition_date=str(props.get("datetime", ""))[:10],
                    cloud_cover=float(props["eo:cloud_cover"]) if props.get("eo:cloud_cover") is not None else None,
                    processing_level="L2A",
                    gsd_m=10.0,
                    catalog_url=self.config.element84_stac_url,
                    assets=assets,
                    bbox=feat.get("bbox"),
                    properties=props,
                )
            )
        scenes.sort(key=lambda s: (s.cloud_cover if s.cloud_cover is not None else 999.0, s.acquisition_date))
        return scenes

    def search_cbers4a_l4(
        self,
        bbox: tuple[float, float, float, float],
        start_date: str,
        end_date: str,
        collection: str | None = None,
        limit: int = 10,
    ) -> tuple[list[STACScene], int]:
        """Query INPE BDC STAC for CBERS-4A WPM strictly Level-4 orthorectified scenes.

        Enforces both post-launch temporal honesty (>= 2019-12-20) and L4 validation.
        Returns (accepted_scenes, rejected_non_l4_count).
        """
        end_dt = date.fromisoformat(end_date)
        if end_dt < CBERS4A_LAUNCH_DATE:
            logger.info(
                "Janela solicitada termina em %s (anterior ao lançamento do CBERS-4A em %s).",
                end_date,
                CBERS4A_LAUNCH_DATE.isoformat(),
            )
            return [], 0

        start_dt = max(date.fromisoformat(start_date), CBERS4A_LAUNCH_DATE)
        col = collection or self.config.cbers4a_l4_dn_collection
        payload = {
            "collections": [col],
            "bbox": list(bbox),
            "datetime": f"{start_dt.isoformat()}T00:00:00Z/{end_date}T23:59:59Z",
            "limit": limit,
        }
        features = self._post_search(self.config.inpe_bdc_stac_url, payload)
        accepted: list[STACScene] = []
        rejected = 0
        for feat in features:
            try:
                verified_level = validate_cbers4a_l4_item(feat, collection=col)
            except CbersProcessingLevelError as exc:
                rejected += 1
                logger.warning("Rejeitando item CBERS-4A: %s", exc)
                continue
            props = feat.get("properties", {}) or {}
            cc = props.get("eo:cloud_cover")
            accepted.append(
                STACScene(
                    scene_id=feat["id"],
                    collection=feat.get("collection", col),
                    sensor="CBERS-4A WPM",
                    acquisition_date=str(props.get("datetime", ""))[:10],
                    cloud_cover=float(cc) if cc is not None else None,
                    processing_level=verified_level,
                    gsd_m=2.0,
                    catalog_url=self.config.inpe_bdc_stac_url,
                    assets=_extract_assets(feat),
                    bbox=feat.get("bbox"),
                    properties=props,
                )
            )
        # Prefer most recent scenes first (with low cloud cover when reported)
        accepted.sort(
            key=lambda s: (s.cloud_cover if s.cloud_cover is not None else 50.0, -int(s.acquisition_date.replace("-", "") or "0"))
        )
        return accepted, rejected

    def search_sentinel1_sar(
        self,
        bbox: tuple[float, float, float, float],
        start_date: str,
        end_date: str,
        limit: int = 8,
    ) -> list[STACScene]:
        """Query INPE BDC STAC for Sentinel-1 RTC SAR scenes (all-weather Amazonia fallback)."""
        payload = {
            "collections": [self.config.sentinel1_rtc_collection],
            "bbox": list(bbox),
            "datetime": f"{start_date}T00:00:00Z/{end_date}T23:59:59Z",
            "limit": limit,
        }
        features = self._post_search(self.config.inpe_bdc_stac_url, payload)
        scenes: list[STACScene] = []
        for feat in features:
            props = feat.get("properties", {}) or {}
            assets = _extract_assets(feat)
            if not any(k in assets for k in ("Gamma0_VV", "Gamma0_VH", "vv", "vh")):
                continue
            scenes.append(
                STACScene(
                    scene_id=feat["id"],
                    collection=feat.get("collection", self.config.sentinel1_rtc_collection),
                    sensor="Sentinel-1 RTC SAR",
                    acquisition_date=str(props.get("datetime", ""))[:10],
                    cloud_cover=0.0,  # Active C-band radar penetrates cloud cover
                    processing_level="RTC",
                    gsd_m=10.0,
                    catalog_url=self.config.inpe_bdc_stac_url,
                    assets=assets,
                    bbox=feat.get("bbox"),
                    properties=props,
                )
            )
        scenes.sort(key=lambda s: s.acquisition_date, reverse=True)
        return scenes

    def select_cascade(
        self,
        bbox: tuple[float, float, float, float],
        recent_start: str = "2025-05-01",
        recent_end: str = "2026-12-27",
        anchor_window_days: int = 120,
        force_sar_fallback: bool = False,
        byo_connectors: list[BYOKeyConnector] | None = None,
    ) -> CascadeSelection:
        """Run the 4-layer honest multi-sensor cascade for an AOI bbox (EPSG:4326)."""
        cutoff = date.fromisoformat(self.config.cutoff_date)
        anchor_start = (cutoff - timedelta(days=anchor_window_days)).isoformat()
        anchor_end = cutoff.isoformat()

        notes: list[str] = []

        # Layer 1A: Sentinel-2 Anchor around cutoff_date
        s2_anchor_list = self.search_sentinel2(bbox, anchor_start, anchor_end)
        if not s2_anchor_list:
            # Expand cloud tolerance slightly while staying strictly <= cutoff_date
            s2_anchor_list = self.search_sentinel2(bbox, anchor_start, anchor_end, max_cloud_cover=60.0)
        s2_anchor = s2_anchor_list[0] if s2_anchor_list else None

        # Layer 1B: Sentinel-2 Recent
        s2_recent_list = self.search_sentinel2(bbox, recent_start, recent_end)
        if not s2_recent_list:
            s2_recent_list = self.search_sentinel2(bbox, recent_start, recent_end, max_cloud_cover=65.0)
        s2_recent = s2_recent_list[0] if s2_recent_list else None

        # Layer 2: CBERS-4A WPM L4 (2m PAN/MS + 2m PCA Fused RGB)
        cbers_dn_list, rej_dn = self.search_cbers4a_l4(
            bbox, "2024-01-01", recent_end, collection=self.config.cbers4a_l4_dn_collection
        )
        cbers_fused_list, rej_fused = self.search_cbers4a_l4(
            bbox, "2024-01-01", recent_end, collection=self.config.cbers4a_l4_fused_collection
        )
        cbers_dn = cbers_dn_list[0] if cbers_dn_list else None
        cbers_fused = cbers_fused_list[0] if cbers_fused_list else None

        # Layer 3: Sentinel-1 RTC SAR fallback if persistent clouds or requested
        sar_triggered = force_sar_fallback
        sar_reason: str | None = "Bioma Amazônia Legal / verificação proativa de nuvens persistentes" if force_sar_fallback else None
        if s2_recent is None or (s2_recent.cloud_cover is not None and s2_recent.cloud_cover >= self.config.local_cloud_fallback_threshold_pct):
            sar_triggered = True
            sar_reason = (
                f"Cobertura de nuvens na cena óptica recente excede limiar ({self.config.local_cloud_fallback_threshold_pct}%)."
            )
        if cbers_dn is None and cbers_fused is None:
            sar_triggered = True
            sar_reason = "Sem cena CBERS-4A WPM L4 disponível na janela recente; acionado fallback SAR."

        s1_list = self.search_sentinel1_sar(bbox, "2025-01-01", recent_end) if sar_triggered else []
        s1_sar = s1_list[0] if s1_list else None

        # Layer 4: Pluggable BYO-Key providers (only active if user configured env key)
        byo_scenes: list[STACScene] = []
        for connector in byo_connectors or []:
            if connector.is_configured():
                for raw in connector.search_scenes(bbox, recent_start, recent_end):
                    byo_scenes.append(STACScene(**raw))

        optical_status = "optico_vhr_disponivel"
        if cbers_dn is None and cbers_fused is None:
            optical_status = "pendente_janela_optica_vhr"
            notes.append(
                "Nenhuma cena CBERS-4A WPM L4 livre de nuvens encontrada; marcado como pendente_janela_optica_vhr."
            )

        return CascadeSelection(
            s2_anchor=s2_anchor,
            s2_recent=s2_recent,
            cbers4a_l4_dn=cbers_dn,
            cbers4a_l4_fused=cbers_fused,
            sentinel1_sar=s1_sar,
            byo_vhr_scenes=byo_scenes,
            rejected_non_l4_count=rej_dn + rej_fused,
            sar_fallback_triggered=sar_triggered,
            sar_fallback_reason=sar_reason,
            optical_status=optical_status,
            notes=notes,
        )


def read_cog_window(
    url: str,
    bbox_wgs84: tuple[float, float, float, float],
    scene_id: str = "",
    band_indexes: list[int] | None = None,
    max_dim: int | None = None,
) -> RasterWindow:
    """Stream ONLY the AOI window of a remote COG via HTTP range requests."""
    gdal_env = {
        "GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR",
        "CPL_VSIL_CURL_ALLOWED_EXTENSIONS": ".tif,.tiff,.jp2",
        "GDAL_HTTP_TIMEOUT": "30",
        "GDAL_HTTP_MAX_RETRY": "3",
        "GDAL_HTTP_RETRY_DELAY": "1",
        "VSI_CACHE": "TRUE",
    }
    with rasterio.Env(**gdal_env):
        with rasterio.open(url) as src:
            native_bounds = transform_bounds("EPSG:4326", src.crs, *bbox_wgs84, densify_pts=21)
            req_win: Window = from_bounds(*native_bounds, transform=src.transform)
            req_win = req_win.round_offsets().round_lengths()
            # Clip window to raster bounds and measure exact AOI coverage ratio
            full = Window(0, 0, src.width, src.height)
            win = req_win.intersection(full)
            if win.width <= 0 or win.height <= 0:
                raise ValueError(f"AOI bbox não intersecta a cena remota '{scene_id}' ({url}).")
            req_area = max(float(req_win.width * req_win.height), 1.0)
            cov_ratio = min(1.0, float(win.width * win.height) / req_area)

            indexes = band_indexes or list(range(1, src.count + 1))
            out_h, out_w = int(win.height), int(win.width)
            if max_dim and max(out_h, out_w) > max_dim:
                scale = max_dim / float(max(out_h, out_w))
                out_h = max(1, int(round(out_h * scale)))
                out_w = max(1, int(round(out_w * scale)))
                data = src.read(
                    indexes,
                    window=win,
                    out_shape=(len(indexes), out_h, out_w),
                    resampling=Resampling.bilinear,
                )
                win_transform = src.window_transform(win) * Affine.scale(
                    win.width / float(out_w), win.height / float(out_h)
                )
            else:
                data = src.read(indexes, window=win)
                win_transform = src.window_transform(win)

            win_bounds = rasterio.windows.bounds(win, src.transform)
            return RasterWindow(
                data=data,
                transform=win_transform,
                crs=src.crs,
                nodata=src.nodata,
                bounds_native=win_bounds,
                source_url=url,
                scene_id=scene_id,
                coverage_ratio=round(cov_ratio, 4),
            )


def reproject_to_match(
    src_data: np.ndarray,
    src_transform: Affine,
    src_crs: Any,
    dst_shape: tuple[int, int],
    dst_transform: Affine,
    dst_crs: Any,
    resampling: Resampling = Resampling.bilinear,
    src_nodata: float | int | None = None,
    dst_nodata: float | int | None = 0,
) -> np.ndarray:
    """Reproject a 2D or 3D (bands, H, W) array onto a target reference grid."""
    is_2d = src_data.ndim == 2
    arr = src_data[np.newaxis, ...] if is_2d else src_data
    out = np.full((arr.shape[0], dst_shape[0], dst_shape[1]), dst_nodata or 0, dtype=arr.dtype)
    for b in range(arr.shape[0]):
        reproject(
            source=arr[b],
            destination=out[b],
            src_transform=src_transform,
            src_crs=src_crs,
            dst_transform=dst_transform,
            dst_crs=dst_crs,
            resampling=resampling,
            src_nodata=src_nodata,
            dst_nodata=dst_nodata,
        )
    return out[0] if is_2d else out
