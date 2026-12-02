"""Registry and contract for pluggable auction types.

This is the first step toward making auction types self-contained.  The
registry deliberately contains no Discord or database implementation details;
those capabilities can be added to the plugin contract incrementally.
"""

from __future__ import annotations

from .auction_types import (
    AuctionType,
    EnglishAuctionType,
    RollAuctionType,
    TieBreakableAuctionType,
)


def _normalize_plugin_id(plugin_id: str) -> str:
    return plugin_id.strip().lower()


class AuctionTypeRegistry:
    """Small explicit registry; duplicate IDs are rejected at startup."""

    def __init__(self) -> None:
        self._plugins: dict[str, AuctionType | TieBreakableAuctionType] = {}

    def register(self, plugin: AuctionType | TieBreakableAuctionType) -> None:
        key = _normalize_plugin_id(plugin.id)
        if not key:
            raise ValueError("Auction type IDs cannot be empty.")
        if key != plugin.id:
            raise ValueError(f"Auction type ID must be normalized: '{plugin.id}'")
        if key in self._plugins:
            raise ValueError(f"Auction type '{key}' is already registered.")
        self._plugins[plugin.id] = plugin

    def get(self, plugin_id: str) -> AuctionType | TieBreakableAuctionType:
        try:
            return self._plugins[_normalize_plugin_id(plugin_id)]
        except KeyError as e:
            raise ValueError(f"Unknown auction type: {plugin_id}") from e

    def all(self) -> tuple[AuctionType | TieBreakableAuctionType, ...]:
        return tuple(self._plugins.values())

    def __contains__(self, plugin_id: object) -> bool:
        return (
            isinstance(plugin_id, str)
            and _normalize_plugin_id(plugin_id) in self._plugins
        )


auction_type_registry = AuctionTypeRegistry()
auction_type_registry.register(RollAuctionType())
auction_type_registry.register(EnglishAuctionType())
