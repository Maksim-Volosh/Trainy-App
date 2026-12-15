from app.domain.entities.exercise import Muscle
from app.domain.entities.preferences import Experience
from app.domain.services.program_norms import GROUP_MUSCLES, ProgramNorms, group_of


def test_every_muscle_is_in_exactly_one_group() -> None:
    listed = [m for muscles in GROUP_MUSCLES.values() for m in muscles]
    assert sorted(listed) == sorted(Muscle)
    assert all(group_of(m) for m in Muscle)


def test_norms_follow_the_owners_numbers() -> None:
    norms = ProgramNorms()
    assert norms.minimum(Experience.BEGINNER) == 4
    assert norms.minimum(Experience.OVER_THREE) == 6
    assert norms.minimum(None) == 6
    assert norms.maximum(accent=False) == 9
    assert norms.maximum(accent=True) == 12
