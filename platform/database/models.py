"""
Database Models
"""
from sqlalchemy import Column, String, Integer, DateTime, Text, JSON, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
from datetime import datetime

Base = declarative_base()


class UserSession(Base):
    """User session model"""
    __tablename__ = "user_sessions"
    
    id = Column(String, primary_key=True)
    user_id = Column(String, nullable=False)
    aws_credentials = Column(JSON)  # Encrypted in production
    user_mode = Column(String, default="beginner")
    created_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=False)
    session_metadata = Column(JSON, default={})  # Renamed from 'metadata' (reserved in SQLAlchemy)


class ClusterDeployment(Base):
    """Cluster deployment model"""
    __tablename__ = "cluster_deployments"
    
    id = Column(String, primary_key=True)
    cluster_name = Column(String, nullable=False, unique=True)
    blueprint_id = Column(String, nullable=False)
    configuration = Column(JSON, nullable=False)
    status = Column(String, nullable=False, default="pending")
    terraform_workspace = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    error_message = Column(Text, nullable=True)
    outputs = Column(JSON, nullable=True)


class BlueprintTemplate(Base):
    """Blueprint template model"""
    __tablename__ = "blueprint_templates"
    
    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    description = Column(Text)
    blueprint_id = Column(String, nullable=False)
    configuration = Column(JSON, nullable=False)
    one_click = Column(Boolean, default=False)
    beginner_friendly = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

