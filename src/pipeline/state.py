from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class PipelineState:
    input_payload: dict[str, Any]
    draft1: dict[str, Any] | None = None
    review1: dict[str, Any] | None = None
    refined: bool = False
    draft2: dict[str, Any] | None = None
    review2: dict[str, Any] | None = None
    errors: list[str] = field(default_factory=list)
    raw_outputs: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
