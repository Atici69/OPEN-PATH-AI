"""Aşama 2: mekân, giriş, erişim özelliği, kanıt ve durum geçmişi modelleri."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    JSON,
    String,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.models import TimestampMixin


class Organization(TimestampMixin, Base):
    __tablename__ = "organizations"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    slug: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)

    places: Mapped[list[Place]] = relationship(back_populates="organization")


class Place(TimestampMixin, Base):
    __tablename__ = "places"
    __table_args__ = (
        CheckConstraint(
            "latitude IS NULL OR (latitude >= -90 AND latitude <= 90)", name="ck_places_lat"
        ),
        CheckConstraint(
            "longitude IS NULL OR (longitude >= -180 AND longitude <= 180)", name="ck_places_lon"
        ),
        Index("ix_places_city", "city"),
        Index("ix_places_category", "category"),
        Index("ix_places_coords", "latitude", "longitude"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("organizations.id", ondelete="SET NULL"), index=True, nullable=True
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    category: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    address: Mapped[str | None] = mapped_column(String(500), nullable=True)
    city: Mapped[str | None] = mapped_column(String(120), nullable=True)
    country_code: Mapped[str | None] = mapped_column(String(2), nullable=True)
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    website: Mapped[str | None] = mapped_column(String(500), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(40), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    organization: Mapped[Organization | None] = relationship(back_populates="places")
    entrances: Mapped[list[PlaceEntrance]] = relationship(
        back_populates="place", cascade="all, delete-orphan"
    )
    features: Mapped[list[AccessFeature]] = relationship(
        back_populates="place", cascade="all, delete-orphan"
    )
    evidence: Mapped[list[EvidenceRecord]] = relationship(back_populates="place")
    status_history: Mapped[list[AccessStatusHistory]] = relationship(back_populates="place")


class PlaceEntrance(TimestampMixin, Base):
    __tablename__ = "place_entrances"
    __table_args__ = (Index("ix_place_entrances_place_id", "place_id"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    place_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("places.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_public: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    place: Mapped[Place] = relationship(back_populates="entrances")
    features: Mapped[list[AccessFeature]] = relationship(back_populates="entrance")
    evidence: Mapped[list[EvidenceRecord]] = relationship(back_populates="entrance")


class AccessFeature(TimestampMixin, Base):
    __tablename__ = "access_features"
    __table_args__ = (
        Index("ix_access_features_place_id", "place_id"),
        Index("ix_access_features_entrance_id", "entrance_id"),
        Index("ix_access_features_feature_type", "feature_type"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    place_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("places.id", ondelete="CASCADE"), nullable=False
    )
    entrance_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("place_entrances.id", ondelete="SET NULL"), nullable=True
    )
    feature_type: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="unknown")
    description: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    measurements: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    place: Mapped[Place] = relationship(back_populates="features")
    entrance: Mapped[PlaceEntrance | None] = relationship(back_populates="features")
    evidence: Mapped[list[EvidenceRecord]] = relationship(back_populates="feature")


class EvidenceRecord(Base):
    __tablename__ = "evidence_records"
    __table_args__ = (
        Index("ix_evidence_records_place_id", "place_id"),
        Index("ix_evidence_records_verification_status", "verification_status"),
        Index("ix_evidence_records_observed_at", "observed_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    place_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("places.id", ondelete="CASCADE"), nullable=False
    )
    entrance_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("place_entrances.id", ondelete="SET NULL"), nullable=True
    )
    feature_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("access_features.id", ondelete="SET NULL"), nullable=True
    )
    source_type: Mapped[str] = mapped_column(String(32), nullable=False)
    source_reference: Mapped[str | None] = mapped_column(String(500), nullable=True)
    description: Mapped[str | None] = mapped_column(String(2000), nullable=True)
    submitted_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    verification_status: Mapped[str] = mapped_column(
        String(16), nullable=False, default="pending"
    )
    verified_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    place: Mapped[Place] = relationship(back_populates="evidence")
    entrance: Mapped[PlaceEntrance | None] = relationship(back_populates="evidence")
    feature: Mapped[AccessFeature | None] = relationship(back_populates="evidence")


class AccessStatusHistory(Base):
    __tablename__ = "access_status_history"
    __table_args__ = (
        Index("ix_access_status_history_place_id", "place_id"),
        Index("ix_access_status_history_created_at", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    place_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("places.id", ondelete="CASCADE"), nullable=False
    )
    entrance_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("place_entrances.id", ondelete="SET NULL"), nullable=True
    )
    feature_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("access_features.id", ondelete="SET NULL"), nullable=True
    )
    previous_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    new_status: Mapped[str] = mapped_column(String(32), nullable=False)
    reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    evidence_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("evidence_records.id", ondelete="SET NULL"), nullable=True
    )
    changed_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    place: Mapped[Place] = relationship(back_populates="status_history")
