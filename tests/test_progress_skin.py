"""Progress-screen contracts, checked against the shipped skin XML.

Set MHN_SKIN_SOURCE to an extracted skin directory during development. Without
that override, read the full ZIP selected by the repository's skin addon.xml.
These checks exercise the skin's actual conditions with representative provider
items; they do not claim to replace a Kodi rendering test.
"""

import os
from pathlib import Path
import re
import unittest
import xml.etree.ElementTree as ET
from zipfile import ZipFile


REPOSITORY = Path(__file__).resolve().parents[1]
SKIN_ID = "skin.whitfieldcinema"
EMPTY_LABEL = "[COLOR gray]No results found[/COLOR]"


def skin_documents():
    source = os.environ.get("MHN_SKIN_SOURCE")
    if source:
        root = Path(source)
        return {path.relative_to(root).as_posix(): ET.fromstring(path.read_bytes())
                for path in root.rglob("*.xml")}
    manifest = ET.parse(REPOSITORY / SKIN_ID / "addon.xml").getroot()
    archive = REPOSITORY / SKIN_ID / (SKIN_ID + "-" + manifest.get("version") + ".zip")
    with ZipFile(archive) as package:
        prefix = SKIN_ID + "/"
        return {name[len(prefix):]: ET.fromstring(package.read(name))
                for name in package.namelist()
                if name.startswith(prefix) and name.endswith(".xml")}


def split_top(text, separator):
    """Split the limited Kodi expression syntax used by these contracts."""
    parts, start, parentheses, brackets = [], 0, 0, 0
    for index, char in enumerate(text):
        if char == "(":
            parentheses += 1
        elif char == ")":
            parentheses -= 1
        elif char == "[":
            brackets += 1
        elif char == "]":
            brackets -= 1
        elif char == separator and not parentheses and not brackets:
            parts.append(text[start:index].strip())
            start = index + 1
    parts.append(text[start:].strip())
    return parts


class ScreenState:
    def __init__(self, expressions, next_items=(), continue_items=(), status=""):
        self.expressions = expressions
        self.rows = {5100: next_items, 5200: continue_items}
        self.properties = {"MHN.Progress.CrewEmptyLabel": EMPTY_LABEL,
                           "MHN.Progress.Status": status}

    def info(self, value):
        match = re.fullmatch(r"Container\((\d+)\)\.NumItems", value)
        if match:
            return str(len(self.rows[int(match[1])]))
        match = re.fullmatch(
            r"Container\((\d+)\)\.ListItemAbsolute\((\d+)\)\.(DBTYPE|Label)", value)
        if match:
            items = self.rows[int(match[1])]
            return items[int(match[2])].get(match[3], "") if int(match[2]) < len(items) else ""
        match = re.fullmatch(r"Window\(Home\)\.Property\(([^)]+)\)", value)
        if match:
            return self.properties.get(match[1], "")
        return value

    def expand(self, text):
        return re.sub(r"\$EXP\[([^\]]+)\]",
                      lambda match: "[" + self.expand(self.expressions[match[1]]) + "]", text)

    def evaluate(self, text):
        text = self.expand(text.strip())
        for operator, combine in (("|", any), ("+", all)):
            parts = split_top(text, operator)
            if len(parts) > 1:
                return combine(self.evaluate(part) for part in parts)
        if text.startswith("!"):
            return not self.evaluate(text[1:])
        if text.startswith("[") and text.endswith("]"):
            return self.evaluate(text[1:-1])
        if text.startswith("System.HasAddon("):
            return True
        if text.endswith(".IsUpdating"):
            return False
        match = re.fullmatch(r"(String\.IsEmpty|String\.IsEqual|Integer\.IsEqual|Integer\.IsGreater)\((.*)\)", text)
        if not match:
            raise AssertionError("Unsupported contract expression: " + text)
        args = [self.info(arg) for arg in split_top(match[2], ",")]
        if match[1] == "String.IsEmpty":
            return not args[0]
        if match[1] == "String.IsEqual":
            return args[0].casefold() == args[1].casefold()
        if match[1] == "Integer.IsEqual":
            return int(args[0]) == int(args[1])
        return int(args[0]) > int(args[1])


def item(label, media=""):
    return {"Label": label, "DBTYPE": media}


class ProgressSkinTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.documents = skin_documents()
        cls.home = cls.documents["xml/Home.xml"]
        cls.panel = cls.documents["xml/Custom_1157_Trakt.xml"]
        includes = cls.documents["xml/Includes_Whitfield.xml"]
        cls.expressions = {node.get("name"): node.text for node in includes.findall("expression")}
        cls.variables = {node.get("name"): node for node in includes.findall("variable")}

    def control(self, root, ident):
        return root.find(".//control[@id='" + str(ident) + "']")

    def state(self, next_items=(), continue_items=(), status=""):
        return ScreenState(self.expressions, next_items, continue_items, status)

    def destination(self, ident, direction, state):
        choices = self.control(self.home, ident).findall(direction)
        active = [node.text for node in choices
                  if not node.get("condition") or state.evaluate(node.get("condition"))]
        self.assertEqual(len(active), 1, (ident, direction, active))
        return int(active[0])

    def test_xml_and_numeric_navigation_targets_are_valid(self):
        self.assertIn("addon.xml", self.documents)
        for root in (self.home, self.panel):
            identifiers = [node.get("id") for node in root.iter("control") if node.get("id")]
            self.assertEqual(len(identifiers), len(set(identifiers)))
            for node in root.iter():
                if node.tag in ("onleft", "onright", "onup", "ondown") and (node.text or "").isdigit():
                    self.assertIn(node.text, identifiers)

    def test_photo_placeholders_are_statuses_not_focusable_media(self):
        state = self.state([item("Loading...")], [item(EMPTY_LABEL), item(EMPTY_LABEL)])
        for ident, prefix in ((5100, "MHNNext"), (5200, "MHNContinue")):
            row = self.control(self.home, ident)
            self.assertTrue(state.evaluate(row.findtext("visible")))
            self.assertFalse(state.evaluate(row.findtext("enable")))
            self.assertTrue(state.evaluate("$EXP[" + prefix + "AllPlaceholders]"))
            for layout in ("itemlayout", "focusedlayout"):
                groups = row.findall(layout + "/control")
                self.assertEqual(len(groups), 1)
                self.assertEqual(groups[0].get("type"), "group")
                self.assertFalse(state.evaluate(groups[0].findtext("visible")))
        for ident in range(100, 107):
            self.assertEqual(self.destination(ident, "ondown", state), 201)
        for ident in range(201, 206):
            self.assertEqual(self.destination(ident, "onup", state), 100)

    def test_placeholder_signatures_require_missing_media_type(self):
        for label in ("Loading...", "Loading…", "No results found", EMPTY_LABEL):
            with self.subTest(label=label):
                self.assertFalse(self.state([item(label)]).evaluate("$EXP[MHNNextHasItems]"))
                self.assertFalse(self.state((), [item(label)]).evaluate("$EXP[MHNContinueHasItems]"))
                self.assertTrue(self.state([item(label, "episode")]).evaluate("$EXP[MHNNextHasItems]"))
                self.assertTrue(self.state((), [item(label, "movie")]).evaluate("$EXP[MHNContinueHasItems]"))
        self.assertTrue(self.state([item("Loading a new life")]).evaluate("$EXP[MHNNextHasItems]"))

    def test_mixed_rows_preserve_real_titles_and_navigation(self):
        next_only = self.state([item("Next episode", "episode")], [item(EMPTY_LABEL), item(EMPTY_LABEL)])
        continue_only = self.state([item("Loading...")], [item(EMPTY_LABEL), item("Paused movie", "movie")])
        for state, expected in ((next_only, 5100), (continue_only, 5200)):
            for ident in range(100, 107):
                self.assertEqual(self.destination(ident, "ondown", state), expected)
            for ident in range(201, 206):
                self.assertEqual(self.destination(ident, "onup", state), expected)
        self.assertEqual(self.destination(5100, "ondown", next_only), 201)
        self.assertEqual(self.destination(5200, "onup", continue_only), 100)

    def test_empty_rows_and_unknown_longer_rows_are_conservative(self):
        self.assertFalse(self.state().evaluate("$EXP[MHNNextHasItems]"))
        self.assertFalse(self.state().evaluate("$EXP[MHNContinueHasItems]"))
        unexpected = self.state((), [item(EMPTY_LABEL)] * 3)
        self.assertFalse(unexpected.evaluate("$EXP[MHNContinueAllPlaceholders]"))

    def test_refresh_actions_are_explicit_and_distinct_from_skin_reload(self):
        for root, ident, action in ((self.home, 205, "refresh_progress"),
                                    (self.panel, 507, "refresh_progress"),
                                    (self.panel, 508, "sync_progress")):
            actions = [node.text for node in self.control(root, ident).findall("onclick")]
            self.assertIn("RunScript(service.milehighnights,action=" + action + ")", actions)
        self.assertEqual(self.control(self.home, 106).findtext("label"), "Reload skin")
        self.assertEqual(self.control(self.home, 106).findtext("onclick"), "ReloadSkin()")
        settings = self.documents["xml/Custom_1156_CinemaSettings.xml"]
        for control in settings.iter("control"):
            if control.findtext("onclick") == "ReloadSkin()":
                self.assertEqual(control.findtext("label"), "Reload skin")
        self.assertEqual(self.home.findall("onload")[0].text,
                         "SetProperty(MHN.Progress.CrewEmptyLabel," + EMPTY_LABEL + ",home)")
        self.assertEqual(len(self.home.findall("onload")), 1)

    def test_status_priority_and_provider_update_contract(self):
        for variable in ("MHNNextProgressStatus", "MHNProgressPanelStatus"):
            first = self.variables[variable].find("value")
            self.assertTrue(self.state(status="Refreshing home rows…").evaluate(first.get("condition")))
            self.assertIn("$INFO[Window(Home).Property(MHN.Progress.Status)]", first.text)
        self.assertEqual(self.control(self.home, 5100).findtext("visible"),
                         "System.HasAddon(plugin.video.thecrew)")
        self.assertEqual(self.control(self.home, 5200).findtext("visible"),
                         "System.HasAddon(plugin.video.thecrew)")
        self.assertIn("widgetreload-episodes", ET.tostring(self.variables["WCNextEpisodes"], encoding="unicode"))
        self.assertIn("widgetreload-episodes", ET.tostring(self.variables["WCContinueEpisodes"], encoding="unicode"))
        self.assertIn("widgetreload-movies", ET.tostring(self.variables["WCContinueMovies"], encoding="unicode"))
        for expression in self.expressions.values():
            self.assertNotIn("[COLOR", expression, "Kodi parses literal brackets as boolean operators")


if __name__ == "__main__":
    unittest.main()
