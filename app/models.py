from sqlmodel import SQLModel, Field, Relationship, JSON, Column
from datetime import datetime
from typing import Optional, List, Dict, Any
from decimal import Decimal
from enum import Enum


# Enums for better type safety and validation
class VideoStatus(str, Enum):
    UPLOADING = "uploading"
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"


class TranslationJobStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class VoiceGender(str, Enum):
    MALE = "male"
    FEMALE = "female"
    NEUTRAL = "neutral"


# Persistent models (stored in database)
class User(SQLModel, table=True):
    __tablename__ = "users"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(max_length=100, unique=True)
    email: str = Field(unique=True, max_length=255)
    full_name: str = Field(max_length=200)
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    videos: List["Video"] = Relationship(back_populates="user")
    translation_jobs: List["TranslationJob"] = Relationship(back_populates="user")


class Language(SQLModel, table=True):
    __tablename__ = "languages"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    code: str = Field(max_length=10, unique=True)  # e.g., "en", "hi", "ja", "es"
    name: str = Field(max_length=100)  # e.g., "English", "Hindi", "Japanese", "Spanish"
    native_name: str = Field(max_length=100)  # e.g., "English", "हिन्दी", "日本語", "Español"
    is_supported: bool = Field(default=True)
    rtl: bool = Field(default=False)  # Right-to-left text direction
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    source_jobs: List["TranslationJob"] = Relationship(back_populates="source_language")
    target_jobs: List["TranslationJob"] = Relationship(back_populates="target_language")
    voices: List["AIVoice"] = Relationship(back_populates="language")


class AIVoice(SQLModel, table=True):
    __tablename__ = "ai_voices"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(max_length=100)
    provider: str = Field(max_length=50)  # e.g., "openai", "elevenlabs", "azure"
    provider_voice_id: str = Field(max_length=100)
    gender: VoiceGender
    age_range: str = Field(max_length=20)  # e.g., "young_adult", "middle_aged", "elderly"
    accent: Optional[str] = Field(default=None, max_length=50)
    language_id: int = Field(foreign_key="languages.id")
    is_premium: bool = Field(default=False)
    is_active: bool = Field(default=True)
    sample_url: Optional[str] = Field(default=None, max_length=500)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    # Relationships
    language: Language = Relationship(back_populates="voices")
    translation_jobs: List["TranslationJob"] = Relationship(back_populates="voice")


class Video(SQLModel, table=True):
    __tablename__ = "videos"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    title: str = Field(max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)
    original_filename: str = Field(max_length=255)
    file_path: str = Field(max_length=500)
    file_size: int  # in bytes
    duration: Decimal = Field(default=Decimal("0"), decimal_places=2)  # in seconds
    format: str = Field(max_length=10)  # e.g., "mp4", "avi", "mov"
    resolution: Optional[str] = Field(default=None, max_length=20)  # e.g., "1920x1080"
    fps: Optional[int] = Field(default=None)  # frames per second
    status: VideoStatus = Field(default=VideoStatus.UPLOADING)
    user_id: int = Field(foreign_key="users.id")
    upload_started_at: datetime = Field(default_factory=datetime.utcnow)
    upload_completed_at: Optional[datetime] = Field(default=None)
    processing_started_at: Optional[datetime] = Field(default=None)
    processing_completed_at: Optional[datetime] = Field(default=None)
    error_message: Optional[str] = Field(default=None, max_length=1000)
    video_metadata: Dict[str, Any] = Field(default={}, sa_column=Column(JSON))

    # Relationships
    user: User = Relationship(back_populates="videos")
    translation_jobs: List["TranslationJob"] = Relationship(back_populates="video")


class TranslationJob(SQLModel, table=True):
    __tablename__ = "translation_jobs"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    video_id: int = Field(foreign_key="videos.id")
    user_id: int = Field(foreign_key="users.id")
    source_language_id: int = Field(foreign_key="languages.id")
    target_language_id: int = Field(foreign_key="languages.id")
    voice_id: Optional[int] = Field(default=None, foreign_key="ai_voices.id")
    status: TranslationJobStatus = Field(default=TranslationJobStatus.PENDING)

    # Processing details
    progress_percentage: int = Field(default=0)
    estimated_completion_time: Optional[datetime] = Field(default=None)

    # Output details
    output_file_path: Optional[str] = Field(default=None, max_length=500)
    output_file_size: Optional[int] = Field(default=None)
    output_duration: Optional[Decimal] = Field(default=None, decimal_places=2)

    # Timestamps
    created_at: datetime = Field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = Field(default=None)
    completed_at: Optional[datetime] = Field(default=None)

    # Error handling
    error_message: Optional[str] = Field(default=None, max_length=1000)
    retry_count: int = Field(default=0)

    # Processing metadata
    processing_details: Dict[str, Any] = Field(default={}, sa_column=Column(JSON))
    translation_segments: List[Dict[str, Any]] = Field(default=[], sa_column=Column(JSON))

    # Relationships
    video: Video = Relationship(back_populates="translation_jobs")
    user: User = Relationship(back_populates="translation_jobs")
    source_language: Language = Relationship(back_populates="source_jobs")
    target_language: Language = Relationship(back_populates="target_jobs")
    voice: Optional[AIVoice] = Relationship(back_populates="translation_jobs")
    downloads: List["DownloadHistory"] = Relationship(back_populates="translation_job")


class DownloadHistory(SQLModel, table=True):
    __tablename__ = "download_history"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    translation_job_id: int = Field(foreign_key="translation_jobs.id")
    user_id: int = Field(foreign_key="users.id")
    download_started_at: datetime = Field(default_factory=datetime.utcnow)
    download_completed_at: Optional[datetime] = Field(default=None)
    client_ip: Optional[str] = Field(default=None, max_length=45)
    user_agent: Optional[str] = Field(default=None, max_length=500)
    file_size_downloaded: Optional[int] = Field(default=None)
    success: bool = Field(default=False)

    # Relationships
    translation_job: TranslationJob = Relationship(back_populates="downloads")


class SystemSettings(SQLModel, table=True):
    __tablename__ = "system_settings"  # type: ignore[assignment]

    id: Optional[int] = Field(default=None, primary_key=True)
    key: str = Field(max_length=100, unique=True)
    value: str = Field(max_length=1000)
    description: Optional[str] = Field(default=None, max_length=500)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


# Non-persistent schemas (for validation, forms, API requests/responses)
class UserCreate(SQLModel, table=False):
    username: str = Field(max_length=100)
    email: str = Field(max_length=255)
    full_name: str = Field(max_length=200)


class UserUpdate(SQLModel, table=False):
    username: Optional[str] = Field(default=None, max_length=100)
    email: Optional[str] = Field(default=None, max_length=255)
    full_name: Optional[str] = Field(default=None, max_length=200)
    is_active: Optional[bool] = Field(default=None)


class VideoCreate(SQLModel, table=False):
    title: str = Field(max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)
    original_filename: str = Field(max_length=255)
    file_path: str = Field(max_length=500)
    file_size: int
    duration: Decimal = Field(decimal_places=2)
    format: str = Field(max_length=10)
    resolution: Optional[str] = Field(default=None, max_length=20)
    fps: Optional[int] = Field(default=None)
    user_id: int


class VideoUpdate(SQLModel, table=False):
    title: Optional[str] = Field(default=None, max_length=200)
    description: Optional[str] = Field(default=None, max_length=1000)
    status: Optional[VideoStatus] = Field(default=None)
    processing_started_at: Optional[datetime] = Field(default=None)
    processing_completed_at: Optional[datetime] = Field(default=None)
    error_message: Optional[str] = Field(default=None, max_length=1000)


class TranslationJobCreate(SQLModel, table=False):
    video_id: int
    source_language_id: int
    target_language_id: int
    voice_id: Optional[int] = Field(default=None)
    user_id: int


class TranslationJobUpdate(SQLModel, table=False):
    status: Optional[TranslationJobStatus] = Field(default=None)
    progress_percentage: Optional[int] = Field(default=None)
    estimated_completion_time: Optional[datetime] = Field(default=None)
    output_file_path: Optional[str] = Field(default=None, max_length=500)
    output_file_size: Optional[int] = Field(default=None)
    output_duration: Optional[Decimal] = Field(default=None, decimal_places=2)
    started_at: Optional[datetime] = Field(default=None)
    completed_at: Optional[datetime] = Field(default=None)
    error_message: Optional[str] = Field(default=None, max_length=1000)


class LanguageCreate(SQLModel, table=False):
    code: str = Field(max_length=10)
    name: str = Field(max_length=100)
    native_name: str = Field(max_length=100)
    is_supported: bool = Field(default=True)
    rtl: bool = Field(default=False)


class AIVoiceCreate(SQLModel, table=False):
    name: str = Field(max_length=100)
    provider: str = Field(max_length=50)
    provider_voice_id: str = Field(max_length=100)
    gender: VoiceGender
    age_range: str = Field(max_length=20)
    accent: Optional[str] = Field(default=None, max_length=50)
    language_id: int
    is_premium: bool = Field(default=False)
    sample_url: Optional[str] = Field(default=None, max_length=500)


class DownloadHistoryCreate(SQLModel, table=False):
    translation_job_id: int
    user_id: int
    client_ip: Optional[str] = Field(default=None, max_length=45)
    user_agent: Optional[str] = Field(default=None, max_length=500)


# Response schemas for API endpoints
class VideoResponse(SQLModel, table=False):
    id: int
    title: str
    description: Optional[str]
    original_filename: str
    file_size: int
    duration: Decimal
    format: str
    resolution: Optional[str]
    fps: Optional[int]
    status: VideoStatus
    upload_started_at: str  # ISO format
    upload_completed_at: Optional[str]
    processing_started_at: Optional[str]
    processing_completed_at: Optional[str]
    error_message: Optional[str]


class TranslationJobResponse(SQLModel, table=False):
    id: int
    video_id: int
    source_language_code: str
    source_language_name: str
    target_language_code: str
    target_language_name: str
    voice_name: Optional[str]
    status: TranslationJobStatus
    progress_percentage: int
    estimated_completion_time: Optional[str]
    output_file_path: Optional[str]
    output_file_size: Optional[int]
    output_duration: Optional[Decimal]
    created_at: str
    started_at: Optional[str]
    completed_at: Optional[str]
    error_message: Optional[str]
