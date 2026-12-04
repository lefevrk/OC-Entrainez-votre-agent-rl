import pytest
from pydantic import ValidationError

from api.schemas import PlayRequest

VALID = [0.0, 1.4, 0.0, -0.2, 0.0, 0.0, 0.0, 0.0]






def test_non_finite_measures_are_refused():
    with pytest.raises(ValidationError, match="finies"):
        PlayRequest(observation=[float("nan"), *VALID[1:]])


def test_leg_contacts_must_stay_between_zero_and_one():
    with pytest.raises(ValidationError, match="jambes"):
        PlayRequest(observation=[*VALID[:6], 5.0, 0.0])


def test_a_measure_that_overflows_in_float32_is_refused():
    with pytest.raises(ValidationError, match="au plus"):
        PlayRequest(observation=[1e39, *VALID[1:]])
