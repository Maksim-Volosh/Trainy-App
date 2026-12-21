from dataclasses import dataclass, field
from datetime import date, datetime

from app.domain.entities.preferences import CoachSettingsEntity, ReminderState


@dataclass(frozen=True)
class SurveyWait:
    """The bot has asked for a few words and listens for them until `until`."""

    touch: str
    question: str
    until: datetime


@dataclass(frozen=True)
class SurveyState:
    """What the bot remembers about the survey of one user, apart from the settings."""

    sent: dict[str, date] = field(default_factory=dict)  # slot of a touch -> the local day
    off: bool = False  # "do not ask any more"
    wait: SurveyWait | None = None


@dataclass(frozen=True)
class SurveyTarget:
    user_id: int
    telegram_id: int
    first_name: str
    coach: CoachSettingsEntity
    state: SurveyState
    reminder: ReminderState
    language: str  # of the user's interface
    last_seen_at: datetime | None
    created_at: datetime


@dataclass(frozen=True)
class SurveyButton:
    label: str
    data: str  # callback data of the button


@dataclass(frozen=True)
class SurveyStep:
    """One message of the survey: a text and the buttons under it."""

    text: str
    buttons: tuple[SurveyButton, ...] = ()
    open_app: bool = False  # a button that opens the app is added
    language: str = "ru"


@dataclass(frozen=True)
class SurveyReply:
    """What the bot does after a button or a few words."""

    chosen: str  # the label to write under the question that was answered
    step: SurveyStep
    waits_for: str | None = None  # the question whose words the bot now expects
    off: bool = False  # the person asked for no more questions


@dataclass(frozen=True)
class NewSurveyAnswerEntity:
    user_id: int
    touch: str
    question: str
    choice: str | None
    text: str | None


@dataclass(frozen=True)
class SurveyAnswerEntity:
    id: int
    user_id: int
    user_name: str
    touch: str
    question: str
    choice: str | None
    text: str | None
    created_at: datetime


@dataclass(frozen=True)
class SurveyTotals:
    """Raw numbers for the admin screen; the words come from the script."""

    sent: dict[str, int]  # slot of a touch -> people it was sent to
    answered: dict[str, int]  # touch -> people who answered
    choices: list[tuple[str, str, str, int]]  # touch, question, choice, count
    off: int
    started: int  # people who have trained in the app at least once
    texts: list[SurveyAnswerEntity]  # newest first


@dataclass(frozen=True)
class SurveyChoiceStat:
    label: str
    count: int


@dataclass(frozen=True)
class SurveyQuestionStat:
    touch: str
    touch_label: str
    question: str
    choices: list[SurveyChoiceStat]


@dataclass(frozen=True)
class SurveyTouchStat:
    label: str
    sent: int
    answered: int


@dataclass(frozen=True)
class SurveyProblemStat:
    number: int
    name: str
    count: int


@dataclass(frozen=True)
class SurveyTextRow:
    name: str
    touch_label: str
    question: str
    choice: str | None
    text: str
    created_at: datetime


@dataclass(frozen=True)
class SurveyEllis:
    """The answers to "how would you feel if Trainy disappeared"."""

    very: int
    somewhat: int
    nothing: int
    started: int  # everyone who began training, not only the ones asked on day 21


@dataclass(frozen=True)
class SurveyOverview:
    touches: list[SurveyTouchStat]
    questions: list[SurveyQuestionStat]
    problems: list[SurveyProblemStat]
    ellis: SurveyEllis
    texts: list[SurveyTextRow]
    off: int
