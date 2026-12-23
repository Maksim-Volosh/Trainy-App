from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.application.services.access_policy import AccessPolicy
from app.application.services.init_data import InitDataVerifier
from app.application.services.workout_planner import WorkoutPlanner
from app.application.services.workout_view import RestRules, WorkoutViewBuilder
from app.application.use_cases.accept_consent import AcceptConsent
from app.application.use_cases.access_requests import DecideAccess, RequestAccess
from app.application.use_cases.analyze_program import AnalyzeProgram
from app.application.use_cases.answer_survey import AnswerSurvey
from app.application.use_cases.apply_import import ApplyImport
from app.application.use_cases.authenticate_user import AuthenticateUser
from app.application.use_cases.body_weights import (
    DeleteBodyWeight,
    ListBodyWeights,
    RecordBodyWeight,
)
from app.application.use_cases.bot_language import BotLanguage
from app.application.use_cases.change_planned_sets import ChangePlannedSets
from app.application.use_cases.change_workout import ChangeWorkout
from app.application.use_cases.control_rest import ControlRest
from app.application.use_cases.create_exercise import CreateExercise
from app.application.use_cases.delete_account import DeleteAccount
from app.application.use_cases.delete_exercise import DeleteExercise
from app.application.use_cases.delete_inactive_users import DeleteInactiveUsers
from app.application.use_cases.deliver_rest_messages import DeliverRestMessages
from app.application.use_cases.exercise_image import SetExerciseImage
from app.application.use_cases.explain_progress import ExplainProgress
from app.application.use_cases.export_data import ExportData
from app.application.use_cases.finish_workout import FinishWorkout
from app.application.use_cases.get_admin_overview import GetAdminOverview
from app.application.use_cases.get_admin_stats import GetAdminStats
from app.application.use_cases.get_exercise import GetExercise
from app.application.use_cases.get_exercise_graph import GetExerciseGraph
from app.application.use_cases.get_history_insights import GetHistoryInsights
from app.application.use_cases.get_muscle_progress import GetMuscleProgress
from app.application.use_cases.get_progress import GetProgress
from app.application.use_cases.get_progress_changes import GetProgressChanges
from app.application.use_cases.get_start_path import GetStartPath
from app.application.use_cases.get_today import GetToday
from app.application.use_cases.improve_program import ImproveProgram
from app.application.use_cases.list_history import ListHistory
from app.application.use_cases.log_sets import LogSets
from app.application.use_cases.manage_light_week import ManageLightWeek
from app.application.use_cases.manage_limits import ManageLimits
from app.application.use_cases.manage_plan import ManagePlan
from app.application.use_cases.manage_preferences import ManagePreferences
from app.application.use_cases.manage_programs import ManagePrograms
from app.application.use_cases.manage_start_path import ManageStartPath
from app.application.use_cases.preview_import import PreviewImport
from app.application.use_cases.program_from_template import ProgramFromTemplate
from app.application.use_cases.read_workout import ReadWorkout
from app.application.use_cases.record_event import RecordEvent
from app.application.use_cases.register_user import RegisterUser
from app.application.use_cases.save_exercise_settings import SaveExerciseSettings
from app.application.use_cases.save_program import SaveProgram
from app.application.use_cases.search_exercises import SearchExercises
from app.application.use_cases.send_feedback_to_owner import SendFeedbackToOwner
from app.application.use_cases.send_reminders import SendReminders
from app.application.use_cases.send_summaries import SendSummaries
from app.application.use_cases.send_survey import SendSurvey
from app.application.use_cases.send_survey_texts_to_owner import SendSurveyTextsToOwner
from app.application.use_cases.set_warmup_mode import SetWarmupMode
from app.application.use_cases.start_workout import StartWorkout
from app.application.use_cases.submit_feedback import SubmitFeedback
from app.application.use_cases.suggest_exercise import SuggestExercise
from app.application.use_cases.tell_progress import TellProgress
from app.application.use_cases.update_exercise import UpdateExercise
from app.application.use_cases.upload_import import UploadImport
from app.core.config import Settings
from app.domain.interfaces.exercise_image_store import IExerciseImageStore
from app.domain.interfaces.messenger import IMessenger
from app.domain.interfaces.share_store import IShareStore
from app.domain.services.exercise_defaults import ExerciseDefaults
from app.domain.services.survey import SurveyRules
from app.engine.config import EngineConfig
from app.infrastructure.bot.messenger import TelegramMessenger
from app.infrastructure.db import UnitOfWork
from app.infrastructure.exercise_image_store import FileExerciseImageStore
from app.infrastructure.repositories.access_request_repository import AccessRequestRepository
from app.infrastructure.repositories.admin_stats_repository import AdminStatsRepository
from app.infrastructure.repositories.body_weight_repository import BodyWeightRepository
from app.infrastructure.repositories.event_repository import EventRepository
from app.infrastructure.repositories.exercise_repository import ExerciseRepository
from app.infrastructure.repositories.exercise_settings_repository import (
    ExerciseSettingsRepository,
)
from app.infrastructure.repositories.feedback_repository import FeedbackRepository
from app.infrastructure.repositories.import_repository import ImportRepository
from app.infrastructure.repositories.limit_repository import LimitRepository
from app.infrastructure.repositories.plan_repository import PlanRepository
from app.infrastructure.repositories.preferences_repository import PreferencesRepository
from app.infrastructure.repositories.program_repository import ProgramRepository
from app.infrastructure.repositories.rest_message_repository import RestMessageRepository
from app.infrastructure.repositories.start_path_repository import StartPathRepository
from app.infrastructure.repositories.suggestion_repository import SuggestionRepository
from app.infrastructure.repositories.survey_repository import SurveyRepository
from app.infrastructure.repositories.user_repository import UserRepository
from app.infrastructure.repositories.workout_log_repository import WorkoutLogRepository
from app.infrastructure.repositories.workout_repository import WorkoutRepository
from app.infrastructure.share_store import FileShareStore


class RequestContainer:
    """Builds the objects of one request on top of its database session."""

    def __init__(
        self,
        settings: Settings,
        session: AsyncSession,
        messenger: IMessenger,
        language: str = "ru",
    ) -> None:
        self._language = language
        self._settings = settings
        self._session = session
        self._messenger = messenger

    def authenticate_user(self) -> AuthenticateUser:
        return AuthenticateUser(
            verifier=InitDataVerifier(
                bot_token=self._settings.bot_token.get_secret_value(),
                ttl_seconds=self._settings.init_data_ttl_seconds,
            ),
            register_user=self.register_user(),
            users=UserRepository(self._session),
            uow=UnitOfWork(self._session),
            clock=lambda: datetime.now(UTC),
            seen_interval=timedelta(seconds=self._settings.last_seen_interval_seconds),
        )

    def register_user(self) -> RegisterUser:
        return RegisterUser(
            users=UserRepository(self._session),
            uow=UnitOfWork(self._session),
            policy=self.access_policy(),
        )

    def access_policy(self) -> AccessPolicy:
        return AccessPolicy(
            AccessRequestRepository(self._session), self._settings.allowed_telegram_ids
        )

    def request_access(self) -> RequestAccess:
        return RequestAccess(
            AccessRequestRepository(self._session),
            UnitOfWork(self._session),
            timedelta(days=self._settings.access_retry_days),
        )

    def decide_access(self) -> DecideAccess:
        return DecideAccess(AccessRequestRepository(self._session), UnitOfWork(self._session))

    def bot_language(self) -> BotLanguage:
        return BotLanguage(
            UserRepository(self._session),
            AccessRequestRepository(self._session),
            self.access_policy(),
            self.register_user(),
            UnitOfWork(self._session),
        )

    def exercise_image_store(self) -> IExerciseImageStore:
        return FileExerciseImageStore(Path(self._settings.exercise_image_dir))

    def exercise_image_max_bytes(self) -> int:
        return self._settings.exercise_image_max_bytes

    def set_exercise_image(self) -> SetExerciseImage:
        return SetExerciseImage(
            self._exercises(), self.exercise_image_store(), UnitOfWork(self._session)
        )

    def share_store(self) -> IShareStore:
        return FileShareStore(Path(self._settings.share_dir), self._settings.share_ttl_seconds)

    def preview_import(self) -> PreviewImport:
        return PreviewImport(ImportRepository(self._session), self._exercises())

    def upload_import(self) -> UploadImport:
        return UploadImport(
            ImportRepository(self._session), self.preview_import(), UnitOfWork(self._session)
        )

    def apply_import(self) -> ApplyImport:
        return ApplyImport(
            ImportRepository(self._session),
            self._exercises(),
            WorkoutRepository(self._session),
            UnitOfWork(self._session),
            self.exercise_defaults(),
        )

    def exercise_defaults(self) -> ExerciseDefaults:
        return ExerciseDefaults(
            rest_compound_seconds=self._settings.rest_compound_seconds,
            rest_isolation_seconds=self._settings.rest_isolation_seconds,
        )

    def exercise_image_base_url(self) -> str:
        return self._settings.exercise_image_base_url

    def search_exercises(self) -> SearchExercises:
        return SearchExercises(self._exercises(), WorkoutRepository(self._session))

    def get_exercise_graph(self) -> GetExerciseGraph:
        return GetExerciseGraph(
            self._exercises(),
            ExerciseSettingsRepository(self._session),
            WorkoutRepository(self._session),
            self._settings.engine,
        )

    def get_exercise(self) -> GetExercise:
        return GetExercise(
            self._exercises(),
            ExerciseSettingsRepository(self._session),
            WorkoutRepository(self._session),
            self.suggest_exercise(),
            PreferencesRepository(self._session),
            WorkoutLogRepository(self._session),
            self._settings.engine,
            self.workout_planner(),
        )

    def save_program(self) -> SaveProgram:
        return SaveProgram(
            ProgramRepository(self._session, self._language),
            self._exercises(),
            UnitOfWork(self._session),
        )

    def program_from_template(self) -> ProgramFromTemplate:
        return ProgramFromTemplate(
            PreferencesRepository(self._session),
            self._exercises(),
            ProgramRepository(self._session, self._language),
            WorkoutLogRepository(self._session),
            self.save_program(),
            self.rest_rules(),
            self._settings.engine,
            UnitOfWork(self._session),
            self._language,
        )

    def analyze_program(self) -> AnalyzeProgram:
        return AnalyzeProgram(
            PreferencesRepository(self._session),
            self._exercises(),
            ProgramRepository(self._session, self._language),
            self.rest_rules(),
            self._settings.program_norms,
            self._settings.engine,
        )

    def improve_program(self) -> ImproveProgram:
        return ImproveProgram(
            PreferencesRepository(self._session),
            self._exercises(),
            ProgramRepository(self._session, self._language),
            LimitRepository(self._session),
            self.save_program(),
            self.rest_rules(),
            self._settings.program_norms,
            self._settings.engine,
            UnitOfWork(self._session),
            self._language,
        )

    def manage_programs(self) -> ManagePrograms:
        return ManagePrograms(
            ProgramRepository(self._session, self._language), UnitOfWork(self._session)
        )

    def engine_config(self) -> EngineConfig:
        return self._settings.engine

    def suggest_exercise(self) -> SuggestExercise:
        return SuggestExercise(self._settings.engine)

    def rest_rules(self) -> RestRules:
        return RestRules(self.exercise_defaults(), self._settings.rest_warmup_seconds)

    def workout_views(self) -> WorkoutViewBuilder:
        return WorkoutViewBuilder(
            self._exercises(),
            ExerciseSettingsRepository(self._session),
            PreferencesRepository(self._session),
            self.suggest_exercise(),
            self.rest_rules(),
            self._settings.engine,
            LimitRepository(self._session),
        )

    def workout_planner(self) -> WorkoutPlanner:
        return WorkoutPlanner(
            WorkoutLogRepository(self._session),
            ProgramRepository(self._session, self._language),
            ExerciseSettingsRepository(self._session),
            self._settings.engine,
        )

    def finish_workout(self) -> FinishWorkout:
        return FinishWorkout(
            WorkoutLogRepository(self._session),
            WorkoutRepository(self._session),
            RestMessageRepository(self._session),
            SuggestionRepository(self._session),
            self.workout_views(),
            UnitOfWork(self._session),
            self._settings.auto_finish_hours,
        )

    def read_workout(self) -> ReadWorkout:
        return ReadWorkout(
            WorkoutLogRepository(self._session), self.workout_views(), self.finish_workout()
        )

    def start_workout(self) -> StartWorkout:
        return StartWorkout(
            WorkoutLogRepository(self._session),
            WorkoutRepository(self._session),
            ProgramRepository(self._session, self._language),
            self.workout_planner(),
            self.finish_workout(),
            SuggestionRepository(self._session),
            self.workout_views(),
            UnitOfWork(self._session),
            self.get_today(),
            PreferencesRepository(self._session),
            self._settings.engine,
        )

    def manage_limits(self) -> ManageLimits:
        return ManageLimits(
            LimitRepository(self._session),
            WorkoutLogRepository(self._session),
            WorkoutRepository(self._session),
            self._exercises(),
            UnitOfWork(self._session),
            self._settings.pain_ask_days,
        )

    def set_warmup_mode(self) -> SetWarmupMode:
        return SetWarmupMode(
            WorkoutLogRepository(self._session),
            ProgramRepository(self._session),
            UnitOfWork(self._session),
        )

    def change_workout(self) -> ChangeWorkout:
        return ChangeWorkout(
            WorkoutLogRepository(self._session),
            WorkoutRepository(self._session),
            self._exercises(),
            RestMessageRepository(self._session),
            self.workout_planner(),
            UnitOfWork(self._session),
            LimitRepository(self._session),
            PreferencesRepository(self._session),
            self._settings.engine,
        )

    def log_sets(self) -> LogSets:
        return LogSets(
            WorkoutLogRepository(self._session),
            WorkoutRepository(self._session),
            self._exercises(),
            PreferencesRepository(self._session),
            RestMessageRepository(self._session),
            self.rest_rules(),
            UnitOfWork(self._session),
            self._settings.engine,
            ExerciseSettingsRepository(self._session),
        )

    def control_rest(self) -> ControlRest:
        return ControlRest(
            WorkoutLogRepository(self._session),
            WorkoutRepository(self._session),
            ExerciseSettingsRepository(self._session),
            RestMessageRepository(self._session),
            UnitOfWork(self._session),
            self._exercises(),
            PreferencesRepository(self._session),
            self.rest_rules(),
            self._settings.engine.rest_more_seconds,
        )

    def send_reminders(self) -> SendReminders:
        return SendReminders(
            PreferencesRepository(self._session),
            WorkoutLogRepository(self._session),
            ProgramRepository(self._session, self._language),
            PlanRepository(self._session),
            self._messenger,
            UnitOfWork(self._session),
        )

    def send_summaries(self) -> SendSummaries:
        return SendSummaries(
            PreferencesRepository(self._session),
            WorkoutLogRepository(self._session),
            self.get_progress(),
            self._messenger,
            self._settings.program_norms,
            UnitOfWork(self._session),
        )

    def deliver_rest_messages(self) -> DeliverRestMessages:
        return DeliverRestMessages(
            RestMessageRepository(self._session),
            self._messenger,
            UnitOfWork(self._session),
            self._settings.rest_message_ttl_seconds,
        )

    def get_today(self) -> GetToday:
        return GetToday(
            WorkoutLogRepository(self._session),
            ProgramRepository(self._session, self._language),
            self._exercises(),
            ExerciseSettingsRepository(self._session),
            PreferencesRepository(self._session),
            self.suggest_exercise(),
            self.finish_workout(),
            self.rest_rules(),
            PlanRepository(self._session),
            self._settings.engine,
            LimitRepository(self._session),
            BodyWeightRepository(self._session),
            UserRepository(self._session),
        )

    def manage_plan(self) -> ManagePlan:
        return ManagePlan(
            ProgramRepository(self._session, self._language),
            PlanRepository(self._session),
            UnitOfWork(self._session),
        )

    def explain_progress(self) -> ExplainProgress:
        return ExplainProgress(
            self._exercises(),
            ExerciseSettingsRepository(self._session),
            PreferencesRepository(self._session),
            WorkoutLogRepository(self._session),
            ProgramRepository(self._session, self._language),
            self._settings.engine,
        )

    def get_history_insights(self) -> GetHistoryInsights:
        return GetHistoryInsights(self._exercises(), WorkoutLogRepository(self._session))

    def get_muscle_progress(self) -> GetMuscleProgress:
        return GetMuscleProgress(
            self._exercises(),
            WorkoutLogRepository(self._session),
            PreferencesRepository(self._session),
        )

    def get_progress(self) -> GetProgress:
        return GetProgress(
            self._exercises(),
            WorkoutLogRepository(self._session),
            PreferencesRepository(self._session),
            ExerciseSettingsRepository(self._session),
            ProgramRepository(self._session, self._language),
            self._settings.engine,
        )

    def get_progress_changes(self) -> GetProgressChanges:
        return GetProgressChanges(WorkoutLogRepository(self._session), self.get_progress())

    def tell_progress(self) -> TellProgress:
        return TellProgress(
            PreferencesRepository(self._session),
            self.get_progress_changes(),
            self._messenger,
            WorkoutLogRepository(self._session),
        )

    @property
    def language(self) -> str:
        return self._language

    def list_history(self) -> ListHistory:
        return ListHistory(
            WorkoutLogRepository(self._session),
            self._exercises(),
            self.finish_workout(),
            self._settings.engine,
        )

    def manage_preferences(self) -> ManagePreferences:
        return ManagePreferences(
            PreferencesRepository(self._session),
            WorkoutRepository(self._session),
            UnitOfWork(self._session),
        )

    def manage_light_week(self) -> ManageLightWeek:
        return ManageLightWeek(PreferencesRepository(self._session), UnitOfWork(self._session))

    def rest_warmup_default(self) -> int:
        return self._settings.rest_warmup_seconds

    def record_body_weight(self) -> RecordBodyWeight:
        return RecordBodyWeight(
            BodyWeightRepository(self._session),
            PreferencesRepository(self._session),
            UnitOfWork(self._session),
        )

    def list_body_weights(self) -> ListBodyWeights:
        return ListBodyWeights(
            BodyWeightRepository(self._session),
            PreferencesRepository(self._session),
            UnitOfWork(self._session),
        )

    def delete_body_weight(self) -> DeleteBodyWeight:
        return DeleteBodyWeight(
            BodyWeightRepository(self._session),
            PreferencesRepository(self._session),
            UnitOfWork(self._session),
        )

    def submit_feedback(self) -> SubmitFeedback:
        return SubmitFeedback(
            FeedbackRepository(self._session),
            UnitOfWork(self._session),
            self._settings.feedback_max_length,
        )

    def get_admin_stats(self) -> GetAdminStats:
        return GetAdminStats(
            AdminStatsRepository(self._session, self._settings.engine),
            SurveyRepository(self._session),
            self._settings.admin_telegram_ids,
            self._settings.admin_stats_max_days,
        )

    def record_event(self) -> RecordEvent:
        return RecordEvent(EventRepository(self._session), UnitOfWork(self._session))

    def get_admin_overview(self) -> GetAdminOverview:
        return GetAdminOverview(
            FeedbackRepository(self._session), self._settings.admin_telegram_ids, 50
        )

    def accept_consent(self) -> AcceptConsent:
        return AcceptConsent(UserRepository(self._session), UnitOfWork(self._session))

    def delete_account(self) -> DeleteAccount:
        return DeleteAccount(
            UserRepository(self._session),
            self._exercises(),
            self.exercise_image_store(),
            UnitOfWork(self._session),
        )

    def delete_inactive_users(self) -> DeleteInactiveUsers:
        return DeleteInactiveUsers(
            UserRepository(self._session),
            self.delete_account(),
            self._messenger,
            UnitOfWork(self._session),
            self._settings.inactive_days,
            self._settings.inactive_warning_days,
        )

    def send_feedback_to_owner(self) -> SendFeedbackToOwner:
        return SendFeedbackToOwner(
            FeedbackRepository(self._session),
            self._messenger,
            UnitOfWork(self._session),
            self._settings.admin_telegram_ids,
        )

    def get_start_path(self) -> GetStartPath:
        # The smallest pair of windows of the progress status: the workouts of one exercise
        # it needs to say anything.
        needed = 2 * min(step.size for step in self._settings.engine.window_steps)
        return GetStartPath(
            StartPathRepository(self._session),
            PreferencesRepository(self._session),
            ProgramRepository(self._session, self._language),
            WorkoutLogRepository(self._session),
            self.get_progress(),
            UnitOfWork(self._session),
            needed,
        )

    def manage_start_path(self) -> ManageStartPath:
        return ManageStartPath(StartPathRepository(self._session), UnitOfWork(self._session))

    def survey_rules(self) -> SurveyRules:
        settings = self._settings
        return SurveyRules(
            start_on=settings.survey_start_on,
            hour=settings.survey_hour,
            window_hours=settings.survey_window_hours,
            days=settings.survey_days,
            grace_days=settings.survey_grace_days,
            gap_days=settings.survey_gap_days,
            gone_days=settings.survey_gone_days,
            idle_days=settings.survey_idle_days,
        )

    def send_survey(self) -> SendSurvey:
        return SendSurvey(
            SurveyRepository(self._session),
            WorkoutLogRepository(self._session),
            self._messenger,
            UnitOfWork(self._session),
            self.survey_rules(),
        )

    def answer_survey(self) -> AnswerSurvey:
        return AnswerSurvey(
            UserRepository(self._session),
            SurveyRepository(self._session),
            UnitOfWork(self._session),
            timedelta(hours=self._settings.survey_text_hours),
            self._settings.survey_text_max_length,
        )

    def send_survey_texts_to_owner(self) -> SendSurveyTextsToOwner:
        return SendSurveyTextsToOwner(
            SurveyRepository(self._session),
            self._messenger,
            UnitOfWork(self._session),
            self._settings.admin_telegram_ids,
        )

    def export_data(self) -> ExportData:
        return ExportData(
            WorkoutLogRepository(self._session),
            self._exercises(),
            ExerciseSettingsRepository(self._session),
            self._messenger,
        )

    def create_exercise(self) -> CreateExercise:
        return CreateExercise(self._exercises(), UnitOfWork(self._session))

    def update_exercise(self) -> UpdateExercise:
        return UpdateExercise(self._exercises(), UnitOfWork(self._session))

    def delete_exercise(self) -> DeleteExercise:
        return DeleteExercise(
            self._exercises(),
            WorkoutRepository(self._session),
            ProgramRepository(self._session, self._language),
            self.exercise_image_store(),
            UnitOfWork(self._session),
        )

    def change_planned_sets(self) -> ChangePlannedSets:
        return ChangePlannedSets(
            ProgramRepository(self._session, self._language), UnitOfWork(self._session)
        )

    def save_exercise_settings(self) -> SaveExerciseSettings:
        return SaveExerciseSettings(
            self._exercises(),
            ExerciseSettingsRepository(self._session),
            UnitOfWork(self._session),
        )

    def _exercises(self) -> ExerciseRepository:
        return ExerciseRepository(
            self._session, self._settings.search_similarity_threshold, self._language
        )


class Container:
    def __init__(self, settings: Settings, messenger: IMessenger | None = None) -> None:
        # The API only sends files; the bot passes the client it polls with.
        self.messenger = messenger or TelegramMessenger(settings.bot_token.get_secret_value())
        self._engine = create_async_engine(settings.database_url, pool_pre_ping=True)
        self._sessions = async_sessionmaker(self._engine, expire_on_commit=False)
        self._settings = settings

    @asynccontextmanager
    async def request_scope(self, language: str = "ru") -> AsyncIterator[RequestContainer]:
        async with self._sessions() as session:
            yield RequestContainer(self._settings, session, self.messenger, language)

    async def close(self) -> None:
        await self.messenger.close()
        await self._engine.dispose()
