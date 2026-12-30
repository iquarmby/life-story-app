"""Explicit evaluation adapter. Never registered with the mock application."""

import asyncio
import http.client
import json
from pathlib import Path
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.providers import Prompt, Question
from app.routing import ProviderFailure

ROOT = Path(__file__).resolve().parents[2]
SYSTEM = (
    (ROOT / "docs/prompts/interviewer_v1.md")
    .read_text(encoding="utf-8")
    .split("## Input")[0]
)


class Evidence(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    id: UUID
    text: str = Field(min_length=1, max_length=500)


class Draft(BaseModel):
    model_config = ConfigDict(extra="forbid")
    detail: str = Field(max_length=50)
    question: str = Field(min_length=5, max_length=180)


class LocalInterviewer:
    """Single local inference endpoint. No redirects, proxies, tools or fallback."""

    def __init__(self, port: int, token: str, turns: tuple[Evidence, ...]):
        self.port = port
        self._token = token
        self._turns = {turn.id: turn for turn in turns}

    def payload(self, request: Prompt) -> dict:
        if (
            request.question_index > 2
            or len(request.evidence) > 2
            or any(key not in self._turns for key in request.evidence)
            or bool(request.question_index) != bool(request.evidence)
        ):
            raise ProviderFailure("privacy")
        turns = [self._turns[key].model_dump(mode="json") for key in request.evidence]
        follow = bool(turns)
        schema = Draft.model_json_schema()
        if not follow:
            schema["properties"]["detail"] = {"const": ""}
        context = {"latest_answer": turns[-1]["text"] if follow else ""}
        instruction = (
            "The guest just answered. Select a concrete noun from latest_answer, such as an object, place or smell. "
            "Copy it exactly into detail. Ask ONE short, natural follow-up using that exact word in the question. "
            "Ask about a memory or feeling connected with that detail. Avoid trivia. One open question only."
            if follow
            else "Use empty detail and ask one short opening question about the song."
        )
        return {
            "messages": [
                {"role": "system", "content": SYSTEM + "\n" + instruction},
                *(
                    [
                        {
                            "role": "user",
                            "content": json.dumps(
                                {
                                    "latest_answer": "I danced with friends at the station."
                                }
                            ),
                        },
                        {
                            "role": "assistant",
                            "content": json.dumps(
                                {
                                    "detail": "station",
                                    "question": "What was the atmosphere like at the station?",
                                }
                            ),
                        },
                    ]
                    if follow
                    else []
                ),
                {"role": "user", "content": json.dumps(context)},
            ],
            "temperature": 0,
            "max_tokens": 80,
            "stream": False,
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": "question", "schema": schema},
            },
        }

    def _exchange(self, payload: dict) -> bytes:
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=42)
        try:
            conn.request(
                "POST",
                "/v1/chat/completions",
                body=json.dumps(payload).encode(),
                headers={
                    "Content-Type": "application/json",
                    "Authorization": "Bearer " + self._token,
                },
            )
            response = conn.getresponse()
            if response.status != 200:
                raise ProviderFailure(
                    "auth" if response.status in (401, 403) else "busy"
                )
            return response.read(65537)
        finally:
            conn.close()

    async def generate(self, request: Prompt) -> Question:
        payload = self.payload(request)
        try:
            async with asyncio.timeout(45):
                raw = await asyncio.to_thread(self._exchange, payload)
            if len(raw) > 65536:
                raise ProviderFailure("schema")
            choice = json.loads(raw)["choices"][0]
            if choice["finish_reason"] != "stop":
                raise ProviderFailure("schema")
            draft = Draft.model_validate_json(choice["message"]["content"])
        except TimeoutError:
            raise ProviderFailure("timeout") from None
        except (http.client.HTTPException, OSError):
            raise ProviderFailure("busy") from None
        except (ValidationError, ValueError, TypeError, KeyError, IndexError):
            raise ProviderFailure("schema") from None
        text = draft.question.strip()
        detail = draft.detail.strip().casefold()
        if request.evidence:
            source = self._turns[request.evidence[-1]].text.casefold()
            if len(detail) < 3 or detail not in source or detail not in text.casefold():
                raise ProviderFailure("schema")
        elif detail:
            raise ProviderFailure("schema")
        if (
            text.count("?") != 1
            or not text.endswith("?")
            or not 3 <= len(text.split()) <= 25
            or ", and " in text.casefold()
            or " and how " in text.casefold()
        ):
            raise ProviderFailure("schema")
        return Question(
            action="ask" if detail else "first_question",
            spoken_text=text,
            topic=detail or "song",
            evidence_turn_ids=request.evidence[-1:],
            reason_code="follow_up" if detail else "opener",
        )

