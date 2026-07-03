from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, Boolean, Enum
from sqlalchemy.orm import sessionmaker, declarative_base
from datetime import datetime
import os

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "mysql+pymysql://root:root123@localhost:3308/sentinel?charset=utf8mb4"
)

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class ScanJob(Base):
    __tablename__ = "scan_jobs"
    id = Column(Integer, primary_key=True, index=True)
    scan_type = Column(Enum("git", "database"), nullable=False)
    target = Column(String(512))
    status = Column(Enum("pending", "running", "completed", "failed"), default="pending")
    created_at = Column(DateTime, default=datetime.utcnow)

class SensitiveFinding(Base):
    __tablename__ = "sensitive_findings"
    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, nullable=False)
    source = Column(String(255))
    data_sample = Column(Text)
    pattern_type = Column(String(50))
    confidence = Column(Integer)
    is_confirmed = Column(Boolean, default=False)
    is_false_positive = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)