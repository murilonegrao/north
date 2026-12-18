"""Runtime settings, read from environment variables with the ``NORTH_`` prefix."""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import AliasChoices, Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_GTM_ID_RE = re.compile(r"^GTM-[A-Z0-9]+$")
_GA4_ID_RE = re.compile(r"^G-[A-Z0-9]+$")
_ADS_ID_RE = re.compile(r"^AW-[A-Z0-9]+$")
_META_PIXEL_ID_RE = re.compile(r"^[0-9]{5,20}$")
_ADS_LABEL_RE = re.compile(r"^[A-Za-z0-9_-]{1,128}$")
_VERIFICATION_RE = re.compile(r"^[A-Za-z0-9_.-]{1,256}$")

# Meta Pixel "Harpia - Marketing" (public), on by default only where the public URL is production.
PRODUCTION_URL = "https://north.harpia.info"
PRODUCTION_META_PIXEL_ID = "1258581715493166"


def _clean_optional(value: str | None, pattern: re.Pattern[str], name: str) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    if not pattern.fullmatch(cleaned):
        raise ValueError(f"invalid {name} format")
    return cleaned


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="NORTH_", extra="ignore")

    # PostgreSQL URL (SQLAlchemy format) used by the API and the loaders: a DML-only role
    # (north_app in compose.yaml).
    database_url: str | None = None
    # URL of the role that owns the schema (north_owner), used only by Alembic migrations.
    # When unset, migrations fall back to database_url (a single-role setup, e.g. tests).
    migration_database_url: str | None = None
    # Directory of the Vue build. When unset, the usual locations are tried (see web_dist_dir).
    web_dist: Path | None = None

    # ---- Admin area (docs/design/admin-and-sync.md, record 0006)
    # Raw official files (worker only): fetched or accepted uploads, never overwritten.
    raw_dir: Path | None = None
    # Uploads land here first (the web process writes only here; the worker moves them).
    incoming_dir: Path | None = None
    # Largest upload accepted, in MiB (Cloudflare cuts request bodies at 100 MB).
    upload_max_mib: int = 95
    # Session cookie: Secure and the __Host- prefix. Turn off only for plain-http local runs.
    cookie_secure: bool = True
    # A second factor (TOTP) is required before any admin action. Off only for local runs.
    admin_require_totp: bool = True
    session_idle_minutes: int = 120
    session_max_hours: int = 12
    # Request header that carries the client address set by the edge proxy (for example
    # cf-connecting-ip behind Cloudflare). Unset: the TCP peer address is used.
    client_ip_header: str | None = None
    # Shown as the issuer in authenticator apps.
    totp_issuer: str = "North admin"

    # ---- Email (record 0007). The web process only queues messages (table email_outbox);
    # the worker sends them over SMTP. Without smtp_host the queue waits and the admin shows why.
    # Links in emails start here; never taken from the request Host header (reset poisoning).
    public_url: str = "http://localhost:8000"
    smtp_host: str | None = None
    smtp_port: int = 465
    # ssl: TLS from the first byte (port 465); starttls: upgrade (port 587); none: local only.
    smtp_security: str = "ssl"
    smtp_username: str | None = None
    smtp_password: str | None = None
    # Sender, e.g. "North <north@harpia.info>"; the address must be the SMTP account's.
    mail_from: str | None = None
    mail_reply_to: str | None = None
    # "Report a problem or suggestion" (record 0012): where the reports go. Set only on the
    # server; never sent to the browser.
    feedback_to: str = "contato@harpia.info"
    # Commit the image was built from (Dockerfile build argument); shown in feedback reports.
    git_sha: str | None = None

    # ---- Google products & SEO (docs/google-seo-setup.md).
    # All optional; when unset, no Google scripts, verification meta, or consent banner render.
    gtm_id: str | None = Field(
        default=None,
        validation_alias=AliasChoices("NORTH_GTM_ID", "GTM_ID", "gtm_id"),
    )
    ga4_measurement_id: str | None = Field(
        default=None,
        validation_alias=AliasChoices("NORTH_GA4_MEASUREMENT_ID", "GA4_MEASUREMENT_ID",
                                      "ga4_measurement_id"),
    )
    google_ads_id: str | None = Field(
        default=None,
        validation_alias=AliasChoices("NORTH_GOOGLE_ADS_ID", "GOOGLE_ADS_ID", "google_ads_id"),
    )
    google_ads_conversion_label: str | None = Field(
        default=None,
        validation_alias=AliasChoices("NORTH_GOOGLE_ADS_CONVERSION_LABEL",
                                      "GOOGLE_ADS_CONVERSION_LABEL",
                                      "google_ads_conversion_label"),
    )
    google_site_verification: str | None = Field(
        default=None,
        validation_alias=AliasChoices("NORTH_GOOGLE_SITE_VERIFICATION",
                                      "GOOGLE_SITE_VERIFICATION",
                                      "google_site_verification"),
    )

    # Meta Pixel (docs/google-seo-setup.md). Unset: the production pixel when public_url is
    # production, otherwise off. Set but empty: off everywhere.
    meta_pixel_id: str | None = Field(
        default=None,
        validation_alias=AliasChoices("NORTH_META_PIXEL_ID", "META_PIXEL_ID", "meta_pixel_id"),
    )

    @field_validator("meta_pixel_id", mode="before")
    @classmethod
    def _validate_meta_pixel_id(cls, value: str | None) -> str | None:
        return _clean_optional(value, _META_PIXEL_ID_RE, "meta_pixel_id")

    @model_validator(mode="after")
    def _default_meta_pixel(self) -> Settings:
        if ("meta_pixel_id" not in self.model_fields_set
                and self.canonical_public_url() == PRODUCTION_URL):
            self.meta_pixel_id = PRODUCTION_META_PIXEL_ID
        return self

    @field_validator("gtm_id", mode="before")
    @classmethod
    def _validate_gtm_id(cls, value: str | None) -> str | None:
        return _clean_optional(value, _GTM_ID_RE, "gtm_id")

    @field_validator("ga4_measurement_id", mode="before")
    @classmethod
    def _validate_ga4_id(cls, value: str | None) -> str | None:
        return _clean_optional(value, _GA4_ID_RE, "ga4_measurement_id")

    @field_validator("google_ads_id", mode="before")
    @classmethod
    def _validate_ads_id(cls, value: str | None) -> str | None:
        return _clean_optional(value, _ADS_ID_RE, "google_ads_id")

    @field_validator("google_ads_conversion_label", mode="before")
    @classmethod
    def _validate_ads_label(cls, value: str | None) -> str | None:
        return _clean_optional(value, _ADS_LABEL_RE, "google_ads_conversion_label")

    @field_validator("google_site_verification", mode="before")
    @classmethod
    def _validate_site_verification(cls, value: str | None) -> str | None:
        return _clean_optional(value, _VERIFICATION_RE, "google_site_verification")

    def canonical_public_url(self) -> str:
        return self.public_url.strip().rstrip("/")

    def google_tracking_mode(self) -> Literal["gtm", "gtag", "none"]:
        """Load via GTM when GTM_ID is set (never duplicate with gtag.js); otherwise gtag.js."""
        if self.gtm_id:
            return "gtm"
        if self.ga4_measurement_id or self.google_ads_id:
            return "gtag"
        return "none"

    def google_tracking_enabled(self) -> bool:
        return self.google_tracking_mode() != "none"

    def mail_configured(self) -> bool:
        return bool(self.smtp_host and self.mail_from)

    def web_dist_dir(self) -> Path | None:
        """Return the first existing Vue build directory, or None if there is none."""
        if self.web_dist is not None:
            return self.web_dist if self.web_dist.is_dir() else None
        here = Path(__file__).resolve()
        # Image layout: /app/north/settings.py -> /app/web/dist
        # Source tree:  <repo>/backend/north/settings.py -> <repo>/web/dist
        for candidate in (here.parents[1] / "web" / "dist", here.parents[2] / "web" / "dist"):
            if candidate.is_dir():
                return candidate
        return None


@lru_cache
def get_settings() -> Settings:
    return Settings()
