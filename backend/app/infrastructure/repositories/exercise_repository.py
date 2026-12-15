from sqlalchemy import ColumnElement, Select, delete, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.entities.exercise import (
    Equipment,
    ExerciseEntity,
    MovementType,
    Muscle,
    NewExerciseEntity,
    RecordType,
    WeightType,
)
from app.domain.interfaces.exercise_repository import IExerciseRepository
from app.domain.services.search_text import (
    build_search_text,
    normalize_search_text,
    split_query,
)
from app.infrastructure.models import ExerciseModel, WorkoutExerciseModel

# Shorter words have too few trigrams to be matched with typos.
_MIN_FUZZY_LENGTH = 4


def map_model_to_entity(model: ExerciseModel, language: str = "ru") -> ExerciseEntity:
    english = language == "en"
    return ExerciseEntity(
        slug=model.slug,
        id=model.id,
        owner_id=model.owner_id,
        name=model.name_en if english and model.name_en else model.name_ru,
        name_en=model.name_en,
        synonyms=tuple(model.synonyms),
        primary_muscles=tuple(Muscle(value) for value in model.primary_muscles),
        secondary_muscles=tuple(Muscle(value) for value in model.secondary_muscles),
        equipment=Equipment(model.equipment),
        movement_type=MovementType(model.movement_type),
        is_compound=model.is_compound,
        weight_type=WeightType(model.weight_type),
        step=model.step,
        images=tuple(model.images),
        technique=tuple((english and model.technique_en) or model.technique),
        technique_mistakes=tuple(
            (english and model.technique_mistakes_en) or model.technique_mistakes
        ),
        technique_tips=tuple((english and model.technique_tips_en) or model.technique_tips),
        record_type=RecordType(model.record_type),
        has_distance=model.has_distance,
    )


def map_entity_to_values(exercise: ExerciseEntity | NewExerciseEntity) -> dict[str, object]:
    """Columns a user can set on an own exercise."""
    return {
        "name_ru": exercise.name,
        "name_key": normalize_search_text(exercise.name),
        "search_text": build_search_text(exercise.name, None, []),
        "primary_muscles": list(exercise.primary_muscles),
        "secondary_muscles": list(exercise.secondary_muscles),
        "equipment": exercise.equipment,
        "movement_type": exercise.movement_type,
        "is_compound": exercise.is_compound,
        "weight_type": exercise.weight_type,
        "record_type": exercise.record_type,
        "has_distance": exercise.has_distance,
        "step": exercise.step,
    }


def _visible_to(user_id: int) -> ColumnElement[bool]:
    return or_(ExerciseModel.owner_id.is_(None), ExerciseModel.owner_id == user_id)


class ExerciseRepository(IExerciseRepository):
    def __init__(
        self, session: AsyncSession, similarity_threshold: float, language: str = "ru"
    ) -> None:
        self._session = session
        self._similarity_threshold = similarity_threshold
        self._language = language

    def _match(self, statement: Select[ExerciseModel], query: str) -> Select[ExerciseModel]:
        """Keep rows where every word occurs, possibly misspelled; best matches first."""
        words = split_query(query)
        if not words:
            return statement.order_by(
                ExerciseModel.owner_id.is_(None), ExerciseModel.name_key, ExerciseModel.id
            )

        phrase = normalize_search_text(query)
        score = func.word_similarity(phrase, ExerciseModel.search_text) + func.similarity(
            ExerciseModel.name_key, phrase
        )
        for word in words:
            similarity = func.word_similarity(word, ExerciseModel.search_text)
            condition = ExerciseModel.search_text.contains(word, autoescape=True)
            if len(word) >= _MIN_FUZZY_LENGTH:
                condition = or_(condition, similarity >= self._similarity_threshold)
            statement = statement.where(condition)
            score = score + similarity / len(words)
        return statement.order_by(score.desc(), ExerciseModel.name_key, ExerciseModel.id)

    async def search(
        self, user_id: int, query: str, muscle: Muscle | None, equipment: Equipment | None
    ) -> list[ExerciseEntity]:
        statement = select(ExerciseModel).where(
            _visible_to(user_id), ExerciseModel.hidden.is_(False)
        )
        if muscle is not None:
            statement = statement.where(ExerciseModel.primary_muscles.contains([muscle]))
        if equipment is not None:
            statement = statement.where(ExerciseModel.equipment == equipment)
        models = await self._session.scalars(self._match(statement, query))
        return [map_model_to_entity(model, self._language) for model in models]

    async def get_visible(self, exercise_id: int, user_id: int) -> ExerciseEntity | None:
        statement = select(ExerciseModel).where(
            ExerciseModel.id == exercise_id, _visible_to(user_id)
        )
        model = await self._session.scalar(statement)
        return None if model is None else map_model_to_entity(model, self._language)

    async def create_if_absent(self, exercise: NewExerciseEntity) -> ExerciseEntity | None:
        statement = (
            insert(ExerciseModel)
            .values(
                owner_id=exercise.owner_id,
                synonyms=[],
                images=[],
                technique=[],
                **map_entity_to_values(exercise),
            )
            .on_conflict_do_nothing(constraint="uq_exercises_owner_name")
            .returning(ExerciseModel)
        )
        model = await self._session.scalar(statement)
        return None if model is None else map_model_to_entity(model, self._language)

    async def update(self, exercise: ExerciseEntity) -> bool:
        statement = (
            update(ExerciseModel)
            .where(ExerciseModel.id == exercise.id)
            .values(**map_entity_to_values(exercise))
        )
        try:
            async with self._session.begin_nested():
                await self._session.execute(statement)
        except IntegrityError:
            return False
        return True

    async def delete(self, exercise_id: int) -> None:
        # "Done instead of" is only a remark: it must not keep the exercise alive.
        await self._session.execute(
            update(WorkoutExerciseModel)
            .where(WorkoutExerciseModel.replaced_exercise_id == exercise_id)
            .values(replaced_exercise_id=None, replace_reason=None)
        )
        await self._session.execute(delete(ExerciseModel).where(ExerciseModel.id == exercise_id))

    async def set_images(self, exercise_id: int, images: tuple[str, ...]) -> None:
        await self._session.execute(
            update(ExerciseModel).where(ExerciseModel.id == exercise_id).values(images=list(images))
        )

    async def own_images(self, user_id: int) -> list[str]:
        rows = await self._session.scalars(
            select(ExerciseModel.images).where(ExerciseModel.owner_id == user_id)
        )
        return [image for images in rows for image in images]
