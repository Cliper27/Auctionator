"""Registry and contract for pluggable auction types.

This is the first step toward making auction types self-contained.  The
registry deliberately contains no Discord or database implementation details;
those capabilities can be added to the plugin contract incrementally.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from discord import Interaction
from discord.ui import Modal, View


@dataclass(slots=True)
class AuctionTypePlugin[TView: View, TEmbedTitleParams]:
    """Description and construction hooks for one auction type."""

    id: str
    parameters_class: type[Any]
    generic_description: Callable[[Callable[[str], str]], str]
    configuration_modal_factory: Callable[[TView], Modal]
    supports_tie_breaking: bool = False
    embed_title_factory: Callable[[TEmbedTitleParams], str] | None = None

    def create_parameters(self, **kwargs: Any) -> Any:
        return self.parameters_class(**kwargs)

    def get_embed_title(self, parameters: TEmbedTitleParams) -> str:
        if self.embed_title_factory is not None:
            return self.embed_title_factory(parameters)
        return self.id

    def create_configuration_modal(self, parent_view: TView) -> Modal:
        return self.configuration_modal_factory(parent_view)

    async def handle_bid(self, interaction: Interaction, auction_data: dict) -> None:
        raise NotImplementedError


def _normalize_plugin_id(plugin_id: str) -> str:
    return plugin_id.strip().lower()


class AuctionTypeRegistry:
    """Small explicit registry; duplicate IDs are rejected at startup."""

    def __init__(self) -> None:
        self._plugins: dict[str, AuctionTypePlugin[Any, Any]] = {}

    def register(self, plugin: AuctionTypePlugin[Any, Any]) -> None:
        key = _normalize_plugin_id(plugin.id)
        if not key:
            raise ValueError("Auction type IDs cannot be empty.")
        if key in self._plugins:
            raise ValueError(f"Auction type '{key}' is already registered.")
        plugin.id = key
        self._plugins[key] = plugin

    def get(self, plugin_id: str) -> AuctionTypePlugin[Any, Any]:
        try:
            return self._plugins[_normalize_plugin_id(plugin_id)]
        except KeyError as e:
            raise ValueError(f"Unknown auction type: {plugin_id}") from e

    def all(self) -> tuple[AuctionTypePlugin[Any, Any], ...]:
        return tuple(self._plugins.values())

    def __contains__(self, plugin_id: object) -> bool:
        return (
            isinstance(plugin_id, str)
            and _normalize_plugin_id(plugin_id) in self._plugins
        )


auction_type_registry = AuctionTypeRegistry()
