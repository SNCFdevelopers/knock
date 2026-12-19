"""Generic usage-oracle adapter: run an operator-supplied command, JSON over stdio.

knock stays on its subprocess-or-stdlib grain — no HTTP, no backend SDK in-tree.
"Datadog" is one such command (an example script). Contract:
  stdin  <- {"digest","image_ref","identity":{policy,import,variant},"since"}
  stdout -> {"last_seen": <ISO-8601> | null, "detail"?: str}  (UsageAnswer, published as
            docs/reference/schemas/usage-oracle-answer.schema.json)
  exit 0 = answered; non-zero / timeout / bad stdout => UsageOracleError (fail-closed).
"""

from __future__ import annotations

import json
import shlex
import subprocess
from datetime import datetime
from typing import Annotated, Any

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, ValidationError

from knock.errors import UsageOracleError
from knock.ports.usage_oracle import UsageObservation, UsageQuery


def _timestamp(value: object) -> object:
    """Parse an ISO-8601 string (trailing `Z` included); leave anything else to the type check."""
    if isinstance(value, str):
        return datetime.fromisoformat(value)
    return value


class UsageAnswer(BaseModel):
    """What a usage oracle prints on stdout (published as usage-oracle-answer.schema.json).

    `last_seen` null or absent means genuinely unseen (purgeable). A present but malformed
    timestamp fails validation (fail-closed): a bad value never passes for "unseen".
    """

    model_config = ConfigDict(extra="allow", strict=True)

    last_seen: Annotated[datetime | None, BeforeValidator(_timestamp)] = Field(
        default=None,
        description="Last time the image was seen in production (ISO-8601), or null if never.",
    )
    detail: str = Field(default="", description="Free text kept with the observation.")


def usage_answer_json_schema() -> dict[str, Any]:
    """Published JSON Schema for the usage oracle answer (derived, never hand-written)."""
    return UsageAnswer.model_json_schema(mode="validation")


class CommandUsageAdapter:
    def __init__(self, command: str, timeout: int = 30) -> None:
        self._argv = shlex.split(command)
        if not self._argv:
            raise UsageOracleError("empty usage oracle command (KNOCK_USAGE_ORACLE_CMD)")
        self._timeout = timeout

    def last_prod_usage(self, query: UsageQuery) -> UsageObservation:
        payload = json.dumps(
            {
                "digest": query.digest,
                "image_ref": query.image_ref,
                "identity": {
                    "policy": query.identity.policy,
                    "import": query.identity.import_,
                    "variant": query.identity.variant,
                },
                "since": query.since.isoformat(),
            }
        )
        try:
            r = subprocess.run(  # noqa: S603
                self._argv,
                check=False,
                capture_output=True,
                text=True,
                timeout=self._timeout,
                input=payload,
            )
        except (OSError, subprocess.TimeoutExpired) as e:
            raise UsageOracleError(str(e)) from e
        if r.returncode != 0:
            raise UsageOracleError(f"usage oracle failed: {r.stderr.strip()}")
        try:
            answer = UsageAnswer.model_validate_json(r.stdout)
        except ValidationError as e:
            raise UsageOracleError(f"invalid answer from usage oracle: {_first_error(e)}") from e
        return UsageObservation(last_seen=answer.last_seen, detail=answer.detail)


def _first_error(exc: ValidationError) -> str:
    err = exc.errors(include_url=False)[0]
    where = ".".join(str(part) for part in err["loc"])
    return f"{where}: {err['msg']}" if where else err["msg"]
