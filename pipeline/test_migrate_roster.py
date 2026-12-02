import contextlib
import io
import stat
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

from pipeline import build_data
from pipeline.migrate_roster import derive_display, likely_duplicates, plan_rows, respelled


class MigrateRosterTests(unittest.TestCase):
    def test_display_extends_the_surname_only_until_unique(self):
        self.assertEqual(derive_display("Kevin Jones", set()), "Kevin J.")
        self.assertEqual(derive_display("Kevin Jones", {"Kevin J."}), "Kevin Jo.")
        self.assertIsNone(derive_display("Kevin J", {"Kevin J."}))

    def test_rerun_keeps_existing_rows_and_ids(self):
        existing = {
            "Bo Kim": {"id": "p001", "display": "Bo K.", "opt_out": False},
            "Ann Lee": {"id": "p002", "display": "Ann L.", "opt_out": True},
        }
        rows = plan_rows(existing, ["ann  LEE", "Bo Kim", "Ann Long"])
        # Attendance spellings of known names are skipped, and a newcomer
        # continues the numbering with a short name that doesn't collide.
        self.assertEqual(rows, [["p003", "", "Ann Long", "Ann Lo.", False]])
        self.assertEqual(plan_rows({**existing, "Ann Long": {
            "id": "p003", "display": "Ann Lo.", "opt_out": False}}, ["Ann Long"]), [])

    def test_points_names_matching_only_loosely_are_flagged_by_id(self):
        existing = {"Ann Lee": {"id": "p002", "display": "Ann L.", "opt_out": False}}
        self.assertEqual(respelled(existing, ["ann  LEE", "Ann Lee", "Bo Kim"]), ["p002"])

    def test_flags_similar_names_by_id_only(self):
        self.assertEqual(
            likely_duplicates({"Ben Liu": "p004", "Benjamin Liu": "p001", "Ben Wu": "p002"}),
            [("p001", "p004")],
        )

    def test_roster_tab_rejects_a_repeated_id(self):
        grid = {(1, c + 1): h for c, h in enumerate(build_data.ROSTER_COLUMNS)}
        for row, name in ((2, "Ann Lee"), (3, "Bo Kim")):
            grid.update({(row, 1): "p001", (row, 3): name, (row, 4): name[:5], (row, 5): "False"})
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            build_data.roster_from_grid(grid)
        grid[3, 1] = "p002"
        self.assertEqual(build_data.roster_from_grid(grid)["Bo Kim"],
                         {"id": "p002", "display": "Bo Ki", "opt_out": False})


    def test_write_token_is_saved_in_a_private_folder(self):
        # Stand-ins for the Google sign-in libraries, which CI does not install.
        signed_in = mock.Mock(to_json=lambda: "{}")
        flow = mock.Mock(**{"from_client_secrets_file.return_value.run_local_server.return_value": signed_in})
        fakes = {
            "google": types.ModuleType("google"),
            "google.auth": types.ModuleType("google.auth"),
            "google.auth.transport": types.ModuleType("google.auth.transport"),
            "google.auth.transport.requests": types.SimpleNamespace(Request=object),
            "google.oauth2": types.ModuleType("google.oauth2"),
            "google.oauth2.credentials": types.SimpleNamespace(Credentials=mock.Mock()),
            "google_auth_oauthlib": types.ModuleType("google_auth_oauthlib"),
            "google_auth_oauthlib.flow": types.SimpleNamespace(InstalledAppFlow=flow),
        }
        with tempfile.TemporaryDirectory() as home, mock.patch.dict(sys.modules, fakes):
            token = Path(home, "new-folder", "google-token-write.json")
            client = Path(home, "client.json")
            client.write_text("{}")
            with mock.patch.object(build_data, "OAUTH_CLIENT", client):
                self.assertIs(build_data.oauth_credentials(token, ["scope"]), signed_in)
            self.assertEqual(stat.S_IMODE(token.parent.stat().st_mode), 0o700)
            self.assertEqual(stat.S_IMODE(token.stat().st_mode), 0o600)

if __name__ == "__main__":
    unittest.main()
