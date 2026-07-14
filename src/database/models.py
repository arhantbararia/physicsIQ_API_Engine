from sqlalchemy import Column, Integer, String, Boolean, DateTime, func, Index
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import declarative_base

Base = declarative_base()

class Rule(Base):
    __tablename__ = 'rule_versions'

    id = Column(Integer, primary_key=True, autoincrement=True)
    rule_id = Column(String(128), nullable=False)
    version = Column(Integer, nullable=False, default=1)
    asset_type = Column(String(64), nullable=False)
    parameter = Column(String(128), nullable=False)
    operator = Column(String(16), nullable=False)
    threshold = Column(JSONB, nullable=False)
    unit = Column(String(32))
    severity = Column(String(16), nullable=False, server_default='warning')
    standard = Column(String(64))
    section = Column(String(32))
    active = Column(Boolean, nullable=False, server_default='true')
    effective_from = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    effective_to = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        Index('idx_rules_asset_type', 'asset_type'),
        Index('idx_rules_active', 'active'),
        Index('idx_rules_asset_active', 'asset_type', 'active'),
        Index('idx_rules_rule_id', 'rule_id'),
        Index('idx_rules_effective_to', 'effective_to'),
        __import__('sqlalchemy').UniqueConstraint('rule_id', 'version', name='uq_rule_version')
    )

class ValidationAudit(Base):
    __tablename__ = 'validation_audit'

    id = Column(Integer, primary_key=True, autoincrement=True)
    asset_type = Column(String(64), nullable=False)
    asset_id = Column(String(128))
    telemetry = Column(JSONB, nullable=False)
    decision = Column(String(32), nullable=False)
    overall_score = Column(Integer, nullable=False)
    evidence = Column(JSONB, nullable=False)
    domain_scores = Column(JSONB)
    rules_evaluated = Column(Integer, nullable=False, server_default='0')
    validated_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
