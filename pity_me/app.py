from __future__ import annotations

from pathlib import Path
import asyncio

from textual import events
from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Footer, Header, ListItem, ListView, Static

from .assets import AssetManager
from .models import BannerType, Tier, TierList
from .renderer import render_tierlist
from .storage import load_tierlist, save_tierlist
from .themes import ThemeManager


class PityMeApp(App):
    CSS = """
    #root {
        height: 1fr;
    }
    #tiers, #items {
        height: 1fr;
        border: round $primary;
    }
    #status {
        height: 3;
        content-align: left middle;
        padding: 0 1;
    }
    """

    BINDINGS = [
        ("a", "add_tier", "Add Tier"),
        ("r", "rename_tier", "Rename Tier"),
        ("d", "delete_tier", "Delete Tier"),
        ("[", "move_tier_up", "Tier Up"),
        ("]", "move_tier_down", "Tier Down"),
        ("i", "add_item", "Add Item"),
        ("x", "remove_item", "Remove Item"),
        ("u", "move_item_up", "Item Up"),
        ("n", "move_item_down", "Item Down"),
        ("c", "edit_caption", "Edit Caption"),
        ("l", "edit_label", "Edit Label"),
        ("t", "cycle_theme", "Theme"),
        ("b", "toggle_banner", "Banner"),
        ("s", "save", "Save"),
        ("e", "export", "Export PNG"),
        ("q", "quit", "Quit"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.tierlist = load_tierlist()
        self.theme_manager = ThemeManager(Path("themes"))
        self.asset_manager = AssetManager(Path("cache") / "portraits")

    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        with Vertical(id="root"):
            with Horizontal():
                self.tier_view = ListView(id="tiers")
                self.item_view = ListView(id="items")
                yield self.tier_view
                yield self.item_view
            self.status = Static(id="status")
            yield self.status
        yield Footer()

    def on_mount(self) -> None:
        self.refresh_tiers()
        self.refresh_items()
        self.update_status()
        self.tier_view.focus()

    def refresh_tiers(self) -> None:
        self.tier_view.clear()
        for tier in self.tierlist.tiers:
            label = tier.label()
            self.tier_view.append(ListItem(Static(label)))
        if self.tier_view.children:
            self.tier_view.index = min(
                self.tier_view.index or 0, len(self.tier_view.children) - 1
            )

    def refresh_items(self) -> None:
        self.item_view.clear()
        tier = self.selected_tier
        if not tier:
            return
        for item in tier.items:
            self.item_view.append(ListItem(Static(item)))
        if self.item_view.children:
            self.item_view.index = min(
                self.item_view.index or 0, len(self.item_view.children) - 1
            )

    @property
    def selected_tier(self) -> Tier | None:
        idx = self.tier_view.index
        if idx is None:
            return None
        if 0 <= idx < len(self.tierlist.tiers):
            return self.tierlist.tiers[idx]
        return None

    @property
    def selected_item_index(self) -> int | None:
        return self.item_view.index

    def update_status(self) -> None:
        tier = self.selected_tier
        tier_name = tier.label() if tier else "None"
        caption = tier.caption if tier and tier.caption else "-"
        status = (
            f"Banner: {self.tierlist.banner_type.value.title()} | "
            f"Theme: {self.tierlist.theme_name} | "
            f"Tier: {tier_name} | Caption: {caption}"
        )
        self.status.update(status)

    async def prompt_text(
        self, prompt: str, value: str = "", allow_empty: bool = False
    ) -> str | None:
        suffix = f" [{value}]" if value else ""
        with self.suspend():
            raw = await asyncio.to_thread(input, f"{prompt}{suffix} ")
        text = raw.strip()
        if allow_empty:
            return text
        if not text and value:
            return value
        return text or None

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        if event.list_view is self.tier_view:
            self.refresh_items()
            self.update_status()

    async def action_add_tier(self) -> None:
        result = await self.prompt_text("New tier name:")
        if result:
            self.tierlist.tiers.append(Tier(result))
            self.refresh_tiers()
            self.update_status()

    async def action_rename_tier(self) -> None:
        tier = self.selected_tier
        if not tier:
            return
        result = await self.prompt_text("Rename tier:", tier.name)
        if result:
            tier.name = result
            self.refresh_tiers()
            self.update_status()

    def action_delete_tier(self) -> None:
        idx = self.tier_view.index
        if idx is None:
            return
        if 0 <= idx < len(self.tierlist.tiers):
            del self.tierlist.tiers[idx]
            self.refresh_tiers()
            self.refresh_items()
            self.update_status()

    def action_move_tier_up(self) -> None:
        idx = self.tier_view.index
        if idx is None or idx <= 0:
            return
        self.tierlist.tiers[idx - 1], self.tierlist.tiers[idx] = (
            self.tierlist.tiers[idx],
            self.tierlist.tiers[idx - 1],
        )
        self.refresh_tiers()
        self.tier_view.index = idx - 1
        self.update_status()

    def action_move_tier_down(self) -> None:
        idx = self.tier_view.index
        if idx is None or idx >= len(self.tierlist.tiers) - 1:
            return
        self.tierlist.tiers[idx + 1], self.tierlist.tiers[idx] = (
            self.tierlist.tiers[idx],
            self.tierlist.tiers[idx + 1],
        )
        self.refresh_tiers()
        self.tier_view.index = idx + 1
        self.update_status()

    async def action_add_item(self) -> None:
        tier = self.selected_tier
        if not tier:
            return
        result = await self.prompt_text("Add item name:")
        if result:
            tier.items.append(result)
            self.refresh_items()
            self.update_status()

    def action_remove_item(self) -> None:
        tier = self.selected_tier
        idx = self.item_view.index
        if not tier or idx is None:
            return
        if 0 <= idx < len(tier.items):
            del tier.items[idx]
            self.refresh_items()
            self.update_status()

    def action_move_item_up(self) -> None:
        tier = self.selected_tier
        idx = self.item_view.index
        if not tier or idx is None or idx <= 0:
            return
        tier.items[idx - 1], tier.items[idx] = tier.items[idx], tier.items[idx - 1]
        self.refresh_items()
        self.item_view.index = idx - 1

    def action_move_item_down(self) -> None:
        tier = self.selected_tier
        idx = self.item_view.index
        if not tier or idx is None or idx >= len(tier.items) - 1:
            return
        tier.items[idx + 1], tier.items[idx] = tier.items[idx], tier.items[idx + 1]
        self.refresh_items()
        self.item_view.index = idx + 1

    async def action_edit_caption(self) -> None:
        tier = self.selected_tier
        if not tier:
            return
        result = await self.prompt_text(
            "Edit caption (empty to clear):", tier.caption or "", True
        )
        if result is not None:
            tier.caption = result or None
            self.update_status()

    async def action_edit_label(self) -> None:
        tier = self.selected_tier
        if not tier:
            return
        result = await self.prompt_text(
            "Display label (empty to clear):", tier.display_label or "", True
        )
        if result is not None:
            tier.display_label = result or None
            self.refresh_tiers()
            self.update_status()

    def action_cycle_theme(self) -> None:
        themes = self.theme_manager.list_themes()
        if not themes:
            return
        current = self.tierlist.theme_name
        if current in themes:
            idx = (themes.index(current) + 1) % len(themes)
        else:
            idx = 0
        self.tierlist.theme_name = themes[idx]
        self.update_status()

    def action_toggle_banner(self) -> None:
        self.tierlist.banner_type = (
            BannerType.WEAPON
            if self.tierlist.banner_type == BannerType.CHARACTER
            else BannerType.CHARACTER
        )
        self.update_status()

    def action_save(self) -> None:
        save_tierlist(self.tierlist)
        self.notify("Saved tierlist.json")

    def action_export(self) -> None:
        theme = self.theme_manager.load(self.tierlist.theme_name)
        output = Path("outputs") / "pity_me.png"
        render_tierlist(self.tierlist, theme, self.asset_manager, output)
        self.notify(f"Exported {output}")

    def on_key(self, event: events.Key) -> None:
        if event.key == "tab":
            if self.tier_view.has_focus:
                self.item_view.focus()
            else:
                self.tier_view.focus()
            event.prevent_default()

    def check_action(self, action: str, parameters: tuple[object, ...]) -> bool:
        if self.screen.is_modal:
            return False
        return super().check_action(action, parameters)
