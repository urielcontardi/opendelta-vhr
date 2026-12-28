# SPDX-License-Identifier: GPL-3.0-or-later
"""Configuration, DPG/license guardrails, and BYO-Key connector contracts for OpenDelta-VHR."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import date
from enum import Enum
from typing import Any, Protocol, runtime_checkable

from pydantic import BaseModel, Field, field_validator


class CutoffPreset(str, Enum):
    """Parametrizable regulatory cutoff dates (UN DPGA multi-country portability)."""

    CMN_5303 = "2019-07-31"       # Brazil CMN 5.193/2024 (MCR 2-9) & CMN 5.303/2026
    EUDR_2025_2650 = "2020-12-31" # EU Deforestation Regulation (Reg. UE 2025/2650)
    CUSTOM = "custom"


# Official launch date of CBERS-4A (INPE/CRESDA) — physical temporal floor for VHR layer
CBERS4A_LAUNCH_DATE = date(2019, 12, 20)

# Post-NICFI scientific and diplomatic positioning (verified 2025/2026 facts)
POST_NICFI_NOTICE = (
    "O programa gratuito NICFI/PlanetScope encerrou em janeiro/2025 e a licitação da nova "
    "fase foi cancelada em setembro/2025. O OpenDelta-VHR adota o CBERS-4A WPM L4 (2 m real, "
    "INPE, CC-BY) como resposta aberta e soberana pós-NICFI — respeitando seu lançamento em "
    "20/12/2019 e revisita nominal de 31 dias — combinado com Sentinel-2 L2A (10 m), "
    "fallback Sentinel-1 RTC SAR para nuvens persistentes e conector BYO-Key agnóstico."
)

# Sources explicitly forbidden by OpenDelta-VHR DPG / license / scientific rigor policy
FORBIDDEN_SOURCES: dict[str, str] = {
    "google_earth_engine": "Vendor lock-in proprietário incompatível com UN DPGA / GPL-3.0.",
    "alphaearth": "Dependência proprietária Google incompatível com soberania DPG.",
    "sen2sr": "Super-resolução generativa (pixels sintéticos) vedada para evidência PEC-PCD.",
    "fabdem": "Licença CC BY-NC-SA incompatível com uso comercial e critérios UN DPGA.",
    "omnicloudmask_v1": "Licença CC BY-NC incompatível com critérios UN DPGA / GPL-3.0.",
    "nicfi_free": "Contrato NICFI gratuito encerrado em jan/2025 (licitação cancelada set/2025).",
}

# Allowed SICAR AD / OpenDelta-VHR thematic class domain (ISO 19157 domain consistency)
SICAR_AD_CLASS_DOMAIN: frozenset[str] = frozenset(
    {
        "VEGETACAO_NATIVA",
        "AREA_CONSOLIDADA_2008",
        "SUPRESSAO_POS_CORTE_CANDIDATA",
        "REGENERACAO_CANDIDATA",
        "APP",
        "HIDROGRAFIA",
        "INFRAESTRUTURA",
        "PENDENTE_JANELA_OPTICA_VHR",
    }
)


class BYOKeyProviderConfig(BaseModel):
    """Agnostic Bring-Your-Own-Key (BYO-Key) VHR provider configuration (STAC/COG/TMS)."""

    provider_name: str = Field(..., description="Ex.: planet_tfo, brasil_mais, sccon, ortofoto_estadual")
    protocol: str = Field(..., pattern="^(stac|cog|tms)$")
    endpoint_url: str
    collection: str | None = None
    auth_header: str = "Authorization"
    auth_scheme: str = "Bearer"
    api_key_env_var: str = Field(
        ...,
        description="Nome da variável de ambiente que guarda a chave do órgão/usuário (nunca hardcoded).",
    )
    nominal_gsd_m: float = Field(default=3.0, gt=0.05, le=10.0)
    license_note: str = "Licença própria do contratante (BYO-Key fora do núcleo GPL-3.0)."

    def resolve_api_key(self) -> str | None:
        return os.environ.get(self.api_key_env_var)

    def build_headers(self) -> dict[str, str]:
        key = self.resolve_api_key()
        if not key:
            return {}
        value = f"{self.auth_scheme} {key}".strip() if self.auth_scheme else key
        return {self.auth_header: value}


@runtime_checkable
class BYOKeyConnector(Protocol):
    """Pluggable interface for state/private VHR providers without locking the open core."""

    config: BYOKeyProviderConfig

    def is_configured(self) -> bool:
        """Return True if credentials are available in the runtime environment."""
        ...

    def search_scenes(
        self,
        bbox: tuple[float, float, float, float],
        start_date: str,
        end_date: str,
        max_cloud_cover: float = 20.0,
    ) -> list[dict[str, Any]]:
        """Return normalized scene descriptors for the given bbox and temporal window."""
        ...


class OpenDeltaConfig(BaseModel):
    """Main runtime configuration for the OpenDelta-VHR cascade."""

    cutoff_date: str = Field(
        default=CutoffPreset.CMN_5303.value,
        description="Data de corte regulatória parametrizável (ISO YYYY-MM-DD). Padrão: 2019-07-31 (CMN 5.303).",
    )
    baseline_v0_date: str = Field(
        default="2008-07-22",
        description="Marco histórico imutável v0 (Lei 12.651/2012). Nunca reescrito por deltas.",
    )
    jurisdiction_code: str = Field(
        default="BR-SICAR",
        description="Código da jurisdição (ex.: BR-SICAR, CO-RURAL, ID-KPH) para portabilidade UN DPGA.",
    )
    element84_stac_url: str = "https://earth-search.aws.element84.com/v1"
    inpe_bdc_stac_url: str = "https://data.inpe.br/bdc/stac/v1"

    sentinel2_collection: str = "sentinel-2-l2a"
    cbers4a_l4_dn_collection: str = "CB4A-WPM-L4-DN-1"
    cbers4a_l4_fused_collection: str = "CB4A-WPM-PCA-FUSED-1"
    sentinel1_rtc_collection: str = "sentinel-1-rtc-1"

    max_optical_cloud_cover: float = Field(default=25.0, ge=0.0, le=100.0)
    local_cloud_fallback_threshold_pct: float = Field(default=25.0, ge=0.0, le=100.0)
    dndvi_loss_threshold: float = Field(default=-0.18, ge=-1.0, le=0.0)
    dnbr_loss_threshold: float = Field(default=-0.15, ge=-1.0, le=0.0)
    min_delta_polygon_ha: float = Field(default=0.5, ge=0.05)
    bbox_buffer_m: float = Field(default=450.0, ge=50.0, le=5000.0)
    http_timeout_s: float = Field(default=30.0, ge=5.0, le=120.0)
    byo_providers: list[BYOKeyProviderConfig] = Field(default_factory=list)

    @field_validator("cutoff_date", "baseline_v0_date")
    @classmethod
    def _validate_iso_date(cls, value: str) -> str:
        date.fromisoformat(value)
        return value

    def assert_source_allowed(self, source_key: str) -> None:
        normalized = source_key.strip().lower().replace("-", "_")
        if normalized in FORBIDDEN_SOURCES:
            raise ValueError(
                f"Fonte '{source_key}' bloqueada pela política DPG/científica do OpenDelta-VHR: "
                f"{FORBIDDEN_SOURCES[normalized]}"
            )


@dataclass(frozen=True)
class RegulatoryContext:
    """Factual regulatory metadata attached to dossiers (neutral Do No Harm)."""

    cmn_5193_mcr_2_9: str = "Resolução CMN nº 5.193/2024 (MCR 2-9 — substituiu a norma revogada de 2023)"
    cmn_5267_gt_300ha: str = "Resolução CMN nº 5.267/2025 (monitoramento remoto > 300 ha desde 01/03/2026)"
    cmn_5303_prodes: str = (
        "Resolução CMN nº 5.303/2026 (trava PRODES pós-31/07/2019: >15 MF em 04/01/2027; "
        ">4–15 MF em 01/07/2027; <=4 MF em 03/01/2028; aceita laudo técnico de sensoriamento remoto)"
    )
    eudr_2025_2650: str = (
        "Regulamento (UE) 2025/2650 (EUDR corte 31/12/2020: grandes/médias 30/12/2026; PMEs 30/06/2027)"
    )
    hitl_non_ocr_disclaimer: str = (
        "Evidência cartográfica reproduzível para apoio à revisão humana (HITL) em QGIS/OEMA. "
        "Nenhuma decisão jurídica automatizada por OCR e nenhuma imputação automática de ilegalidade."
    )
    license_spdx: str = "GPL-3.0-or-later"
    post_nicfi_note: str = field(default=POST_NICFI_NOTICE)
