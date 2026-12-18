# Types and rules shared by all domain contracts, independent of CAMEL. Tests, local tools, and
# future adapters can use the same models.
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

# Annotated associates a Python type with constraints enforced by Pydantic. Identifier accepts
# readable IDs such as E1, S_UPGRADE, and graph:<run>, without spaces.
Identifier = Annotated[str, Field(min_length=1, pattern=r"^[A-Za-z0-9_.:-]+$")]
# Text requires at least one character; it does not check the sentence's meaning.
Text = Annotated[str, Field(min_length=1)]
# Estimates must be finite and normalized: NaN and infinity would make strategy comparison and
# ordering ambiguous.
UnitScore = Annotated[float, Field(ge=0, le=1, allow_inf_nan=False)]


class Message(BaseModel):
    # extra='forbid' also catches fields invented by the model. validate_assignment rechecks field
    # assignments but does not freeze nested lists; the session isolates them with deep copies.
    model_config = ConfigDict(extra="forbid", validate_assignment=True)


def require_unique(values: list[str], label: str) -> None:
    # A set removes duplicates, so a different length reveals ID collisions. Naming the field in the
    # error also makes it useful to the agent.
    if len(values) != len(set(values)):
        raise ValueError(f"Duplicate {label}")
