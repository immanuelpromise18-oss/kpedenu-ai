"""Offline-safe unit tests for Flatpak and .desktop app discovery."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from engine.desktop.apps import (
    _parse_desktop_file,
    _parse_flatpak_output,
    discover_installed_apps,
    find_matching_app,
)
from engine.safety import RiskLevel, SentinelPolicy


class TestDesktopApps(unittest.TestCase):
    def test_parse_flatpak_and_match(self) -> None:
        raw = (
            "Name\tApplication ID\n"
            "ArtCraft Launcher\tai.storyteller.artcraft-launcher\n"
            "SoundCraft\tai.storyteller.soundcraft\n"
            "OBS Studio\tcom.obsproject.Studio\n"
        )
        apps = _parse_flatpak_output(raw)
        self.assertEqual(len(apps), 3)
        self.assertEqual(apps[0].exec_cmd, ["flatpak", "run", "ai.storyteller.artcraft-launcher"])

        art = find_matching_app("artcraft", apps)
        assert art is not None
        self.assertEqual(art.name, "ArtCraft Launcher")

        snd = find_matching_app("soundcraft", apps)
        assert snd is not None
        self.assertEqual(snd.name, "SoundCraft")

    def test_parse_desktop_file_and_hidden_skip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            fl = d / "fl-studio-2026.desktop"
            fl.write_text(
                "[Desktop Entry]\n"
                "Name=FL Studio 2026\n"
                "Exec=/usr/bin/wine \"C:\\\\FL Studio\\\\FL64.exe\" %U\n"
                "Type=Application\n",
                encoding="utf-8",
            )
            hidden = d / "hidden.desktop"
            hidden.write_text(
                "[Desktop Entry]\nName=Hidden Tool\nExec=/bin/true\nNoDisplay=true\n",
                encoding="utf-8",
            )
            parsed_fl = _parse_desktop_file(fl)
            assert parsed_fl is not None
            self.assertEqual(parsed_fl.name, "FL Studio 2026")
            self.assertNotIn("%U", parsed_fl.exec_cmd)
            self.assertIsNone(_parse_desktop_file(hidden))

            apps = discover_installed_apps(extra_desktop_dirs=[d], include_flatpak=False)
            hit = find_matching_app("fl studio", apps)
            assert hit is not None
            self.assertEqual(hit.name, "FL Studio 2026")

    def test_sentinel_allows_list_and_open_app(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            sentinel = SentinelPolicy(Path(tmp))
            for tool in ("desktop.list_apps", "desktop.open_app"):
                v = sentinel.evaluate(tool, {"app_name": "artcraft"})
                self.assertEqual(v.risk, RiskLevel.LOW)
                self.assertFalse(v.requires_approval)


if __name__ == "__main__":
    unittest.main()
