"""Registry and contract for pluggable auction types.

This is the first step toward making auction types self-contained.  The
registry deliberately contains no Discord or database implementation details;
those capabilities can be added to the plugin contract incrementally.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any


@dataclass(slots=True)
class AuctionTypePlugin:
    """Description and construction hooks for one auction type."""

    id: str
    parameters_class: type
    generic_description: Callable[[Callable[[str], str]], str]
    supports_tie_breaking: bool = False
    configuration_modal_factory: Callable[[Any], Any] | None = None
    embed_title_factory: Callable[[Any], str] | None = None

    def create_parameters(self, **kwargs: Any) -> Any:
        """Build the validated/configuration object for this auction type."""
        return self.parameters_class(**kwargs)

    def get_embed_title(self, parameters: Any) -> str:
        if self.embed_title_factory is not None:
            return self.embed_title_factory(parameters)
        return self.id

    def create_configuration_modal(self, parent_view: Any) -> Any:
        """Create the Discord modal for configuring this type."""
        if self.configuration_modal_factory is None:
            raise RuntimeError(
                f"Auction type '{self.id}' has no configuration modal registered."
            )
        return self.configuration_modal_factory(parent_view)


class AuctionTypeRegistry:
    """Small explicit registry; duplicate IDs are rejected at startup."""

    def __init__(self) -> None:
        self._plugins: dict[str, AuctionTypePlugin] = {}

    def register(self, plugin: AuctionTypePlugin) -> None:
        key = plugin.id.strip().lower()
        if not key:
            raise ValueError("Auction type IDs cannot be empty.")
        if key in self._plugins:
            raise ValueError(f"Auction type '{key}' is already registered.")
        plugin.id = key
        self._plugins[key] = plugin

    def get(self, plugin_id: str) -> AuctionTypePlugin:
        try:
            return self._plugins[plugin_id.strip().lower()]
        except KeyError as e:
            raise ValueError(f"Unknown auction type: {plugin_id}") from e

    def all(self) -> tuple[AuctionTypePlugin, ...]:
        return tuple(self._plugins.values())

    def __contains__(self, plugin_id: object) -> bool:
        return isinstance(plugin_id, str) and plugin_id.lower() in self._plugins


auction_type_registry = AuctionTypeRegistry()
