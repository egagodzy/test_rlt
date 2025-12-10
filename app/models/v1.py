from uuid import UUID
from sqlalchemy import Integer, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from datetime import datetime
from app.models.base_model import Base


class Video(Base):
    __tablename__ = 'videos'
    
    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    creator_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), nullable=False, index=True)
    video_created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    views_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    likes_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    comments_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    reports_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    
    # Связь со снапшотами
    snapshots: Mapped[list["VideoSnapshot"]] = relationship(
        "VideoSnapshot", 
        back_populates="video",
        cascade="all, delete-orphan"
    )


class VideoSnapshot(Base):
    __tablename__ = 'video_snapshots'
    
    id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    video_id: Mapped[UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        ForeignKey("videos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    
    # Текущие значения
    views_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    likes_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    comments_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    reports_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    
    # Дельты (приросты)
    delta_views_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    delta_likes_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    delta_comments_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    delta_reports_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    
    # Связь с видео
    video: Mapped["Video"] = relationship("Video", back_populates="snapshots")
    
