"""入口。招いた人の合言葉を確かめ、一度入った人をブラウザに覚えてもらう。"""

import hmac
from collections.abc import Iterable
from hashlib import sha256
from typing import Annotated

from fastapi import APIRouter, Cookie, HTTPException, Response
from pydantic import BaseModel, Field

COOKIE = "guest"
SECONDS_TO_REMEMBER = 60 * 60 * 24 * 365
SHORTEST_PHRASE = 16


class PhraseIn(BaseModel):
    phrase: str = Field(max_length=200)


class Entrance:
    """合言葉は1人に1つ。クッキーには合言葉そのものではなくハッシュを入れる。"""

    def __init__(self, phrases: Iterable[str]):
        phrases = [phrase.strip() for phrase in phrases]
        if not phrases or min(map(len, phrases)) < SHORTEST_PHRASE:
            raise ValueError(f"{SHORTEST_PHRASE}文字以上の合言葉が1つ以上要ります")
        self._tokens = [_token(phrase) for phrase in phrases]

    def check(self, guest: Annotated[str | None, Cookie()] = None) -> None:
        if guest is None or not self._knows(guest):
            raise HTTPException(401, "合言葉が要ります")

    def router(self) -> APIRouter:
        router = APIRouter()

        @router.post("/api/entrance", status_code=204)
        def enter(body: PhraseIn, response: Response) -> None:
            token = _token(body.phrase.strip())
            if not self._knows(token):
                raise HTTPException(401, "合言葉が違います")
            response.set_cookie(
                COOKIE,
                token,
                max_age=SECONDS_TO_REMEMBER,
                httponly=True,
                secure=True,
                samesite="lax",
            )

        return router

    def _knows(self, token: str) -> bool:
        return any(
            hmac.compare_digest(token.encode(), known.encode())
            for known in self._tokens
        )


def _token(phrase: str) -> str:
    return sha256(phrase.encode()).hexdigest()
