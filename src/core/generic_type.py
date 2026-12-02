from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING, Any

from discord import Attachment, Member, User
from discord.ext.commands import Bot

if TYPE_CHECKING:
    from discord.abc import MessageableChannel

from ..i18n import LANGUAGE


@dataclass
class AuctionGenericParams:
    name: str
    bot: Bot
    author: User | Member
    language: LANGUAGE
    image: Attachment | None = None
    auction_type: str | None = None
    auction_params: dict | None = None
    channel: MessageableChannel | None = None

    def to_dict(
        self, assert_keys_not_none: Iterable[str] | None = None
    ) -> dict[str, Any]:
        result: dict[str, Any] = {
            "name": self.name,
            "bot": self.bot,
            "author": self.author,
            "image": self.image,
            "language": self.language,
            "auction_type": self.auction_type,
            "auction_params": self.auction_params,
            "channel": self.channel,
        }

        if assert_keys_not_none:
            for k, v in result.items():
                if k in assert_keys_not_none and v is None:
                    raise KeyError(k)

        return result


class AuctionState(StrEnum):
    OPEN = "open"
    CLOSED = "closed"
