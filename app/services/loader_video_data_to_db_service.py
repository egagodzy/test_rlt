import aiofiles
import orjson
from uuid import UUID
from sqlalchemy import select
from app.models.v1 import Video, VideoSnapshot
from app.connections.db_connection import get_async_db_session
from app.utils.parse_dt_native import parse_dt_naive
from app.loggers.service_logger import service_logger


async def load_data_from_json(json_path: str) -> None:
    """Загружает данные из JSON в PostgreSQL с проверкой на дубликаты"""
    
    service_logger.info("Начало загрузки данных из файла: %s", json_path)
    
    async with aiofiles.open(json_path, "rb") as f:
        content = await f.read()
        raw = orjson.loads(content)

    videos_data = raw["videos"]
    service_logger.info("Найдено %d видео для обработки", len(videos_data))

    async with get_async_db_session() as session:
        videos_added = videos_skipped = 0
        snaps_added = snaps_skipped = 0
        batch_count = 0

        for video_data in videos_data:
            vid = UUID(video_data["id"])
            creator = UUID(video_data["creator_id"])

            # Проверяем видео
            existing_video = (
                await session.execute(select(Video).where(Video.id == vid))
            ).scalar_one_or_none()

            if existing_video is None:
                video = Video(
                    id=vid,
                    creator_id=creator,
                    video_created_at=parse_dt_naive(video_data["video_created_at"]),
                    views_count=video_data["views_count"],
                    likes_count=video_data["likes_count"],
                    comments_count=video_data["comments_count"],
                    reports_count=video_data["reports_count"],
                    created_at=parse_dt_naive(video_data["created_at"]),
                    updated_at=parse_dt_naive(video_data["updated_at"]),
                )
                session.add(video)
                videos_added += 1
            else:
                videos_skipped += 1

            # Снапшоты
            for snap in video_data["snapshots"]:
                snap_id = UUID(snap["id"])

                existing_snap = (
                    await session.execute(
                        select(VideoSnapshot).where(VideoSnapshot.id == snap_id)
                    )
                ).scalar_one_or_none()

                if existing_snap is None:
                    snapshot = VideoSnapshot(
                        id=snap_id,
                        video_id=vid,
                        views_count=snap["views_count"],
                        likes_count=snap["likes_count"],
                        comments_count=snap["comments_count"],
                        reports_count=snap["reports_count"],
                        delta_views_count=snap["delta_views_count"],
                        delta_likes_count=snap["delta_likes_count"],
                        delta_comments_count=snap["delta_comments_count"],
                        delta_reports_count=snap["delta_reports_count"],
                        created_at=parse_dt_naive(snap["created_at"]),
                        updated_at=parse_dt_naive(snap["updated_at"]),
                    )
                    session.add(snapshot)
                    snaps_added += 1
                else:
                    snaps_skipped += 1

            batch_count += 1
            # Коммитим батчами по 100 видео
            if batch_count % 100 == 0:
                await session.commit()
                service_logger.info(
                    "Обработано батч %d: +%d видео, +%d снапшотов",
                    batch_count, videos_added, snaps_added
                )

        # Финальный коммит
        await session.commit()

    service_logger.info("Загрузка завершена успешно:")
    service_logger.info("Видео: добавлено %d, пропущено %d", videos_added, videos_skipped)
    service_logger.info("Снапшотов: добавлено %d, пропущено %d", snaps_added, snaps_skipped)
