from __future__ import annotations

from pathlib import Path
import os

from .assets import AssetManager
from .models import BannerType, Tier, TierList
from .renderer import render_tierlist
from .storage import load_tierlist, save_tierlist
from .themes import ThemeManager


def main() -> None:
    tierlist = load_tierlist()
    theme_manager = ThemeManager(Path("themes"))
    asset_manager = AssetManager(Path("cache") / "portraits")
    selected_index = 0 if tierlist.tiers else None

    print("pity me CLI")
    print("Type 'help' for commands. Use 'quit' to exit.")

    while True:
        status = _status_line(tierlist, selected_index)
        cmd = input(f"{status}> ").strip()
        if not cmd:
            continue
        parts = cmd.split()
        verb = parts[0].lower()
        args = parts[1:]

        _clear_screen()

        if verb in {"quit", "exit", "q"}:
            break

        did_list = False

        if verb in {"help", "h", "?"}:
            _print_help()
        elif verb in {"list", "ls"}:
            _print_tiers(tierlist, selected_index, show_items=True)
            did_list = True
        elif verb == "save":
            save_tierlist(tierlist)
            print("Saved tierlist.json")
        elif verb == "export":
            theme = theme_manager.load(tierlist.theme_name)
            output = Path("outputs") / "pity_me.png"
            render_tierlist(tierlist, theme, asset_manager, tierlist.banner_type, output)
            print(f"Exported {output}")
        elif verb == "tier":
            if not args:
                _print_tiers(tierlist, selected_index, show_items=True)
                did_list = True
            else:
                sub = args[0].lower()
                if sub == "add":
                    name = _join_args(args[1:]) or input("Tier name: ").strip()
                    if name:
                        tierlist.tiers.append(Tier(name))
                        selected_index = len(tierlist.tiers) - 1
                elif sub in {"rename", "name"}:
                    tier = _selected_tier(tierlist, selected_index)
                    if tier:
                        name = _join_args(args[1:]) or input("New tier name: ").strip()
                        if name:
                            tier.name = name
                elif sub == "delete":
                    delete_index = None
                    if len(args) > 1:
                        delete_index = _parse_index(args[1:2], len(tierlist.tiers))
                    elif selected_index is not None:
                        delete_index = selected_index
                    if delete_index is None:
                        print("Select a tier or provide an index to delete.")
                    else:
                        del tierlist.tiers[delete_index]
                        if not tierlist.tiers:
                            selected_index = None
                        elif selected_index is None:
                            selected_index = min(delete_index, len(tierlist.tiers) - 1)
                        elif selected_index > delete_index:
                            selected_index -= 1
                        elif selected_index == delete_index:
                            selected_index = min(delete_index, len(tierlist.tiers) - 1)
                elif sub == "select":
                    idx = _parse_index(args[1:2], len(tierlist.tiers))
                    if idx is not None:
                        selected_index = idx
                elif sub == "up":
                    selected_index = _move_tier(tierlist, selected_index, -1)
                elif sub == "down":
                    selected_index = _move_tier(tierlist, selected_index, 1)
                elif sub == "label":
                    tier = _selected_tier(tierlist, selected_index)
                    if tier:
                        label = _join_args(args[1:]) or input("Display label (blank to clear): ").strip()
                        tier.display_label = label or None
                elif sub == "caption":
                    tier = _selected_tier(tierlist, selected_index)
                    if tier:
                        caption = _join_args(args[1:]) or input("Caption (blank to clear): ").strip()
                        tier.caption = caption or None
                else:
                    print("Unknown tier command. Try: tier add|rename|delete|select|up|down|label|caption")
        elif verb == "item":
            tier = _selected_tier(tierlist, selected_index)
            if not tier:
                print("Select a tier first.")
            elif not args:
                _print_items(tier)
            else:
                sub = args[0].lower()
                if sub == "add":
                    name = _join_args(args[1:]) or input("Item name: ").strip()
                    if name:
                        tier.items.append(name)
                elif sub == "remove":
                    idx = _parse_index(args[1:2], len(tier.items))
                    if idx is not None:
                        del tier.items[idx]
                elif sub == "up":
                    _move_item(tier, args[1:2], -1)
                elif sub == "down":
                    _move_item(tier, args[1:2], 1)
                else:
                    print("Unknown item command. Try: item add|remove|up|down")
        elif verb == "theme":
            if not args:
                _cycle_theme(tierlist, theme_manager)
            else:
                name = _join_args(args)
                if name in theme_manager.list_themes():
                    tierlist.theme_name = name
                else:
                    print("Theme not found. Available:", ", ".join(theme_manager.list_themes()))
        elif verb == "banner":
            if not args:
                tierlist.banner_type = (
                    BannerType.WEAPON if tierlist.banner_type == BannerType.CHARACTER else BannerType.CHARACTER
                )
            else:
                value = args[0].lower()
                if value in {"character", "characters"}:
                    tierlist.banner_type = BannerType.CHARACTER
                elif value in {"weapon", "weapons"}:
                    tierlist.banner_type = BannerType.WEAPON
                else:
                    print("Banner must be 'character' or 'weapon'.")
        else:
            print("Unknown command. Type 'help' for options.")

        if not did_list:
            _print_tiers(tierlist, selected_index, show_items=True)


def _status_line(tierlist: TierList, selected_index: int | None) -> str:
    tier_name = "-"
    if selected_index is not None and 0 <= selected_index < len(tierlist.tiers):
        tier_name = tierlist.tiers[selected_index].label()
    return f"{tierlist.banner_type.value}/{tierlist.theme_name}/{tier_name}"


def _print_help() -> None:
    print("Commands:")
    print("  list")
    print("  tier add|rename|delete|select|up|down|label|caption")
    print("  item add|remove|up|down")
    print("  theme [name]")
    print("  banner [character|weapon]")
    print("  save")
    print("  export")
    print("  quit")


def _print_tiers(tierlist: TierList, selected_index: int | None, show_items: bool = False) -> None:
    if not tierlist.tiers:
        print("No tiers.")
        return
    for idx, tier in enumerate(tierlist.tiers, start=1):
        marker = "*" if selected_index == idx - 1 else " "
        caption = f" — {tier.caption}" if tier.caption else ""
        label = tier.label()
        print(f"{marker} {idx}. {label} [{len(tier.items)} items]{caption}")
        if show_items and tier.items:
            for item_idx, item in enumerate(tier.items, start=1):
                print(f"    {item_idx}. {item}")


def _print_items(tier: Tier) -> None:
    if not tier.items:
        print("No items in tier.")
        return
    for idx, item in enumerate(tier.items, start=1):
        print(f"  {idx}. {item}")


def _join_args(args: list[str]) -> str:
    return " ".join(args).strip()


def _parse_index(args: list[str], length: int) -> int | None:
    if not args:
        print("Provide a 1-based index.")
        return None
    try:
        value = int(args[0])
    except ValueError:
        print("Index must be a number.")
        return None
    if not (1 <= value <= length):
        print("Index out of range.")
        return None
    return value - 1


def _selected_tier(tierlist: TierList, selected_index: int | None) -> Tier | None:
    if selected_index is None:
        return None
    if 0 <= selected_index < len(tierlist.tiers):
        return tierlist.tiers[selected_index]
    return None


def _move_tier(tierlist: TierList, selected_index: int | None, offset: int) -> int | None:
    if selected_index is None:
        return None
    new_index = selected_index + offset
    if not (0 <= new_index < len(tierlist.tiers)):
        return selected_index
    tierlist.tiers[selected_index], tierlist.tiers[new_index] = (
        tierlist.tiers[new_index],
        tierlist.tiers[selected_index],
    )
    return new_index


def _move_item(tier: Tier, args: list[str], offset: int) -> None:
    idx = _parse_index(args, len(tier.items))
    if idx is None:
        return
    new_index = idx + offset
    if not (0 <= new_index < len(tier.items)):
        return
    tier.items[idx], tier.items[new_index] = tier.items[new_index], tier.items[idx]


def _cycle_theme(tierlist: TierList, manager: ThemeManager) -> None:
    themes = manager.list_themes()
    if not themes:
        print("No themes available.")
        return
    current = tierlist.theme_name
    if current in themes:
        idx = (themes.index(current) + 1) % len(themes)
    else:
        idx = 0
    tierlist.theme_name = themes[idx]
    print(f"Theme set to {tierlist.theme_name}")


def _clear_screen() -> None:
    os.system("cls" if os.name == "nt" else "clear")


if __name__ == "__main__":
    main()
