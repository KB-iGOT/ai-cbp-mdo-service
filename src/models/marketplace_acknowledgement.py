"""
Mirror of the marketplace_acknowledgements table owned by cbp-ai-service
(src/models/marketplace_acknowledgement.py there); keep both definitions in sync.

This service only INSERTS rows (stage MDO_PUBLISH). Rows are never updated or deleted.
"""
import uuid
from sqlalchemy import Column, DateTime, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.sql import func

from ..core.database import Base


class AckStage:
    PLAN_SAVE = "PLAN_SAVE"
    SEND_FOR_APPROVAL = "SEND_FOR_APPROVAL"
    MDO_PUBLISH = "MDO_PUBLISH"


class AckActorType:
    CBP_USER = "CBP_USER"
    MDO_USER = "MDO_USER"


class MarketplaceAcknowledgement(Base):
    """Insert-only audit trail of marketplace licence acknowledgements (all stages)."""
    __tablename__ = "marketplace_acknowledgements"
    __table_args__ = {"extend_existing": True}

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, nullable=False)
    event_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    stage = Column(String(30), nullable=False)

    actor_id = Column(String(255), nullable=False, index=True)
    actor_type = Column(String(20), nullable=False)

    role_mapping_id = Column(UUID(as_uuid=True), nullable=True)
    cbp_plan_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    approval_request_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    approval_request_item_id = Column(UUID(as_uuid=True), nullable=True, index=True)

    ack_type = Column(String(50), nullable=False, default="MARKETPLACE_LICENCE")
    ack_version = Column(String(20), nullable=False)

    course_identifiers = Column(JSONB, nullable=False, default=list)
    free_count = Column(Integer, nullable=False, default=0)
    paid_count = Column(Integer, nullable=False, default=0)

    ip_address = Column(String(64), nullable=True)
    user_agent = Column(Text, nullable=True)

    acknowledged_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
