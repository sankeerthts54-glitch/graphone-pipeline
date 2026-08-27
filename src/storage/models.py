"""
Pydantic models for all entity types in the GraphOne Intelligence Pipeline.
These models enforce the canonical JSON schema required by the specification.
"""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


# ── Source Info ──────────────────────────────────────────────────────


class SourceInfo(BaseModel):
    """Source metadata for every record."""

    name: str = Field(..., description="Name of the source site")
    url: str = Field(..., description="Original source URL")


# ── Startup Entity ──────────────────────────────────────────────────


class StartupEntity(BaseModel):
    schemaVersion: str = "1.0"
    recordType: str = "STARTUP"
    source: SourceInfo
    entityName: str = Field(..., description="Canonical startup name")
    description: Optional[str] = ""
    employeeCount: Optional[int] = Field(None, description="Number of employees")
    foundedYear: Optional[int] = None
    location: Optional[str] = ""
    fundingStage: Optional[str] = ""
    totalFunding: Optional[str] = ""
    website: Optional[str] = ""
    categories: list[str] = Field(default_factory=list)
    collectedAt: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    @property
    def dedup_id(self) -> str:
        return hashlib.md5(self.source.url.encode()).hexdigest()

    def to_flat_dict(self) -> dict:
        """Flatten for CSV export."""
        return {
            "schemaVersion": self.schemaVersion,
            "recordType": self.recordType,
            "source_name": self.source.name,
            "source_url": self.source.url,
            "entityName": self.entityName,
            "description": self.description or "",
            "employeeCount": self.employeeCount if self.employeeCount is not None else "",
            "foundedYear": self.foundedYear if self.foundedYear is not None else "",
            "location": self.location or "",
            "fundingStage": self.fundingStage or "",
            "totalFunding": self.totalFunding or "",
            "website": self.website or "",
            "categories": "; ".join(self.categories),
            "collectedAt": self.collectedAt,
        }


# ── Product Entity ──────────────────────────────────────────────────


class ProductEntity(BaseModel):
    schemaVersion: str = "1.0"
    recordType: str = "PRODUCT"
    source: SourceInfo
    productName: str = Field(..., description="Name of the product")
    startupName: str = Field("Unknown", description="Canonical startup/company name")
    description: Optional[str] = ""
    pricingModel: str = Field("FREE", description="FREE, FREEMIUM, PAID, ENTERPRISE")
    categories: list[str] = Field(default_factory=list)
    collectedAt: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    @property
    def dedup_id(self) -> str:
        return hashlib.md5(self.source.url.encode()).hexdigest()

    def to_flat_dict(self) -> dict:
        """Flatten for CSV export."""
        return {
            "schemaVersion": self.schemaVersion,
            "recordType": self.recordType,
            "source_name": self.source.name,
            "source_url": self.source.url,
            "productName": self.productName,
            "startupName": self.startupName,
            "description": self.description or "",
            "pricingModel": self.pricingModel,
            "categories": "; ".join(self.categories),
            "collectedAt": self.collectedAt,
        }


# ── Research Paper Entity ───────────────────────────────────────────


class PaperEntity(BaseModel):
    schemaVersion: str = "1.0"
    recordType: str = "RESEARCH_PAPER"
    source: SourceInfo
    title: str = Field(..., description="Title of the research paper")
    authors: list[str] = Field(default_factory=list, description="List of author names")
    abstract: Optional[str] = ""
    paper_url: str = Field(..., description="Link to the Arxiv/PDF page")
    github_url: Optional[str] = Field(None, description="Link to associated code repo")
    github_stars: Optional[int] = Field(None, description="Current GitHub stars")
    published_date: str = Field(..., description="ISO-8601 publication date")
    categories: list[str] = Field(default_factory=list)
    collectedAt: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    @property
    def dedup_id(self) -> str:
        return hashlib.md5(self.paper_url.encode()).hexdigest()

    def to_flat_dict(self) -> dict:
        """Flatten for CSV export."""
        return {
            "schemaVersion": self.schemaVersion,
            "recordType": self.recordType,
            "source_name": self.source.name,
            "source_url": self.source.url,
            "title": self.title,
            "authors": "; ".join(self.authors),
            "abstract": (self.abstract or "")[:500],
            "paper_url": self.paper_url,
            "github_url": self.github_url or "",
            "github_stars": self.github_stars if self.github_stars is not None else "",
            "published_date": self.published_date,
            "categories": "; ".join(self.categories),
            "collectedAt": self.collectedAt,
        }


# ── Job Entity ──────────────────────────────────────────────────────


class JobEntity(BaseModel):
    schemaVersion: str = "1.0"
    recordType: str = "JOB"
    source: SourceInfo
    title: str = Field(..., description="Job title")
    company: str = Field(..., description="Canonical company name")
    location: Optional[str] = ""
    date: str = Field(..., description="ISO-8601 publication date")
    is_remote: bool = Field(False, description="Remote eligibility")
    role_family: str = Field("Engineering", description="Functional category")
    salary: Optional[str] = ""
    description: Optional[str] = ""
    apply_url: Optional[str] = ""
    collectedAt: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    @property
    def dedup_id(self) -> str:
        return hashlib.md5(self.source.url.encode()).hexdigest()

    def to_flat_dict(self) -> dict:
        """Flatten for CSV export."""
        return {
            "schemaVersion": self.schemaVersion,
            "recordType": self.recordType,
            "source_name": self.source.name,
            "source_url": self.source.url,
            "title": self.title,
            "company": self.company,
            "location": self.location or "",
            "date": self.date,
            "is_remote": self.is_remote,
            "role_family": self.role_family,
            "salary": self.salary or "",
            "description": (self.description or "")[:300],
            "apply_url": self.apply_url or "",
            "collectedAt": self.collectedAt,
        }


# ── News Entity ─────────────────────────────────────────────────────


class NewsEntity(BaseModel):
    schemaVersion: str = "1.0"
    recordType: str = "NEWS"
    source: SourceInfo
    title: str = Field(..., description="Article headline")
    author: Optional[str] = ""
    published_date: str = Field(..., description="ISO-8601 publication date")
    summary: Optional[str] = ""
    full_text: Optional[str] = ""
    categories: list[str] = Field(default_factory=list)
    collectedAt: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    @property
    def dedup_id(self) -> str:
        return hashlib.md5(self.source.url.encode()).hexdigest()

    def to_flat_dict(self) -> dict:
        """Flatten for CSV export."""
        return {
            "schemaVersion": self.schemaVersion,
            "recordType": self.recordType,
            "source_name": self.source.name,
            "source_url": self.source.url,
            "title": self.title,
            "author": self.author or "",
            "published_date": self.published_date,
            "summary": (self.summary or "")[:500],
            "full_text": (self.full_text or "")[:1000],
            "categories": "; ".join(self.categories),
            "collectedAt": self.collectedAt,
        }


# ── Entity Mapping Log ─────────────────────────────────────────────


class EntityMapping(BaseModel):
    raw_name: str = Field(..., description="Original extracted name")
    canonical_name: str = Field(..., description="Resolved canonical name")
    confidence: float = Field(..., description="Match confidence 0.0-1.0")
    method: str = Field(..., description="Resolution method used")
    entity_type: str = Field(..., description="STARTUP, PRODUCT, etc.")
