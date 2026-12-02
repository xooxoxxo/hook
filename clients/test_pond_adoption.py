import argparse
import copy
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import pond_adoption as adopt
import pond_host as host
import pond_install as install


class TopologyTests(unittest.TestCase):
    def setUp(self):
        self.folder = Path("/home/operator/service")
        self.spec = {
            "name": "sample",
            "volumes": {"legacy": {"name": "sample_legacy"}},
            "networks": {"default": {"name": "sample_default"}},
            "services": {
                "mailbox": {
                    "image": "example:local",
                    "build": {"context": str(self.folder)},
                    "env_file": [{"path": str(self.folder / ".env")}],
                    "environment": {"TZ": "UTC"},
                    "extra_hosts": ["example.internal=host-gateway"],
                    "networks": {"default": None},
                    "ports": [{"target": 8790, "published": "9020", "host_ip": "127.0.0.1"}],
                    "volumes": [
                        {"type": "volume", "source": "legacy", "target": "/data"},
                        {"type": "bind", "source": str(self.folder / "backups"), "target": "/backups"},
                    ],
                }
            },
        }

    def template(self):
        return adopt.topology(self.spec, self.folder, "sample", "sample_legacy")

    def test_existing_project_route_aliases_and_explicit_volume_survive_rendering(self):
        template = self.template()
        state = {"installation": "a" * 32, "adoptedCompose": template, "url": "https://pond.example"}
        current = {"version": "1.17.0", "digest": "sha256:" + "1" * 64, "volume": "verified-copy"}
        before = copy.deepcopy(template)
        for fenced in (True, False):
            cfg = host.compose(state, current, fenced)
            self.assertEqual(cfg["name"], "sample")
            self.assertEqual(cfg["volumes"]["data"]["name"], current["volume"])
            service = cfg["services"]["mailbox"]
            for key in ("networks", "ports", "extra_hosts"):
                self.assertEqual(service[key], self.spec["services"]["mailbox"][key])
            self.assertEqual(service["environment"]["POND_MAINTENANCE"], str(int(fenced)))
            self.assertNotIn("build", service)
        self.assertEqual(template, before)
        self.assertEqual(host.Docker(self.folder, state).project, "sample")

    def test_wrong_volume_folder_custom_mounts_or_entrypoint_refused(self):
        for key, value in (
            ("volumes", []),
            ("entrypoint", ["custom"]),
            ("privileged", True),
            ("env_file", [{"path": "/other/.env"}]),
            ("environment", {"TOKEN": "hidden"}),
        ):
            with self.subTest(key=key):
                service = self.spec["services"]["mailbox"]
                with patch.dict(service, {key: value}), self.assertRaises(ValueError):
                    self.template()
        with self.assertRaises(ValueError):
            adopt.topology(self.spec, self.folder, "sample", "unrelated")
        with self.assertRaises(ValueError):
            adopt.topology(self.spec, self.folder.parent, "sample", "sample_legacy")


class AttachTests(unittest.TestCase):
    def test_existing_implicit_mailbox_profile_retains_credential_and_binds_expected_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.json"
            origin = "https://pond.example"
            old = {"mailboxURL": origin + "/", "tokenFile": "/private/example-token"}
            host.save(path, old)
            args = argparse.Namespace(
                operation="attach",
                host="operator",
                folder="~/queue",
                url=origin,
                project="sample",
                volume="sample_data",
                source_image="sha256:" + "a" * 64,
            )
            adoption = {
                "phase": "open",
                "installation": "1" * 32,
                "volume": "restored",
                "digest": "sha256:" + "2" * 64,
            }
            descriptor = dict(
                adoption, version="1.17.0", features=["managedInstall", "admission"], adoptedLegacy=True
            )
            version = {"version": "1.17.0", "service": "pond", "features": ["managedInstall"]}
            report = {
                "installation": adoption["installation"],
                "admission": "legacy",
                "health": {"ok": True},
                "version": version,
            }
            with (
                patch.object(
                    install.pond_ssh,
                    "request",
                    side_effect=[adoption, {"current": descriptor, "report": report}],
                ),
                patch.object(host, "routed_health"),
                patch.object(install.relay_client.Client, "_call", return_value=version) as auth,
            ):
                install.adoption(args, path, io.StringIO())
            auth.assert_called_once_with("GET", "/version")
            attached = host.read(path)
            self.assertEqual(attached["tokenFile"], old["tokenFile"])
            self.assertEqual((attached["mailboxURL"], attached["pondFolder"]), (origin, "~/queue"))
            self.assertEqual(
                host.read(install.receipt(path, args.host, args.folder))["installation"],
                adoption["installation"],
            )


class RunningConfigTests(unittest.TestCase):
    def test_healthcheck_matches_compound_durations_and_rejects_drift(self):
        declared = {"test": ["CMD", "probe"], "start_period": "1m30s"}
        actual = {"Test": ["CMD", "probe"], "StartPeriod": 90000000000}
        adopt.match_health(declared, {}, actual)
        with self.assertRaisesRegex(ValueError, "health check"):
            adopt.match_health(declared, {}, dict(actual, StartPeriod=1000000000))

    def test_network_alias_drift_and_static_address_refused(self):
        definition = {"default": {"name": "existing_default"}}
        running = {
            "existing_default": {"Aliases": ["sample-mailbox-1", "mailbox", "old"], "IPAMConfig": None}
        }
        with self.assertRaisesRegex(ValueError, "aliases"):
            adopt.match_networks(
                {"networks": {"default": None}}, definition, running, "sample-mailbox-1", "1234"
            )
        with self.assertRaisesRegex(ValueError, "endpoint"):
            adopt.match_networks(
                {"networks": {"default": {"ipv4_address": "192.0.2.2"}}},
                definition,
                running,
                "sample-mailbox-1",
                "1234",
            )


class JournalTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.directory = self.folder / ".pond-adoption"
        self.directory.mkdir(mode=0o700)
        for file in (self.folder / ".env", self.folder / "pond.env", self.directory / "legacy.env"):
            file.write_bytes(b"TZ=UTC")
        (self.folder / "compose.yaml").write_bytes(b"legacy")
        (self.directory / "legacy-compose").write_bytes(b"legacy")
        self.request = dict(
            project="sample",
            volume="sample_data",
            url="https://pond.example",
            sourceImage="sha256:" + "1" * 64,
        )
        self.target = dict(
            version="1.17.0",
            volume="candidate",
            digest="sha256:" + "2" * 64,
            imageID="sha256:" + "3" * 64,
            features=["managedInstall", "admission"],
            adoptedLegacy=True,
        )
        self.state = dict(
            installation="a" * 32,
            url=self.request["url"],
            current=self.target,
            sourceVolume=self.request["volume"],
            adoptedCompose={
                "name": "sample",
                "services": {"mailbox": {"environment": {}}},
                "volumes": {"data": {"external": True}},
            },
        )
        self.record = dict(
            phase="prepared",
            state=self.state,
            sourceImage=self.request["sourceImage"],
            envKeys=[],
            sourceHealth={},
            configuredEnv=adopt.environment_proof({}),
            envHash=adopt.digest(self.folder / ".env"),
            composeHash=adopt.digest(self.folder / "compose.yaml"),
        )
        host.save(self.directory / "record.json", self.record)
        self.runtime = MagicMock()
        snapshot = {"schema": 5, "protected": {"mailbox-token": "proof"}}
        self.record["snapshot"] = snapshot
        host.save(self.directory / "record.json", self.record)
        original = patch.object(adopt, "current_original", return_value=snapshot)
        self.original = original.start()
        self.addCleanup(original.stop)
        self.runtime.admin.return_value = (
            '{"installation":"' + self.state["installation"] + '","health":{"ok":true,"fenced":true}}'
        )
        self.runtime.helper.return_value = snapshot
        self.runtime.verify.return_value = dict(snapshot, schema=7)
        self.runtime.docker.return_value = "[]"
        self.runtime.serve.side_effect = lambda desc, fence: host.save(
            self.folder / "compose.yaml", host.compose(self.state, desc, fence)
        )
        mock = patch.object(host, "Docker", return_value=self.runtime)
        mock.start()
        self.addCleanup(mock.stop)

    def act(self, command, **kw):
        return adopt.dispatch(host, self.folder, dict(self.request, action="adopt-" + command, **kw))

    def test_disconnect_before_open_can_resume_but_cannot_restore_old_writers(self):
        self.assertEqual(self.act("fence")["phase"], "fenced")
        serve = self.runtime.serve.side_effect
        self.runtime.serve.side_effect = OSError("disconnect")
        with self.assertRaises(OSError):
            self.act("open")
        self.assertEqual(self.act("inspect")["phase"], "opening")
        with self.assertRaisesRegex(ValueError, "admitted writes"):
            self.act("abort")
        self.runtime.serve.side_effect = serve
        self.assertEqual(self.act("open")["phase"], "open")
        self.assertEqual(host.read(self.folder / "state.json"), self.state)

    def test_disconnected_open_must_recheck_source_before_serving(self):
        self.act("fence")
        self.runtime.serve.side_effect = OSError("disconnect")
        with self.assertRaises(OSError):
            self.act("open")
        self.runtime.serve.reset_mock()
        self.original.return_value = {"schema": 5, "contents": "drift"}
        with self.assertRaisesRegex(ValueError, "Original volume changed"):
            self.act("open")
        self.runtime.serve.assert_not_called()

    def test_changed_route_or_folder_state_cannot_open(self):
        self.act("fence")
        host.save(self.folder / "compose.yaml", {"services": {}})
        with self.assertRaisesRegex(ValueError, "Compose file differs"):
            self.act("open")
        self.assertFalse((self.folder / "state.json").exists())

    def test_changed_original_source_prevents_open(self):
        self.act("fence")
        self.original.return_value = {"schema": 5, "contents": "drift"}
        with self.assertRaisesRegex(ValueError, "Original volume changed"):
            self.act("open")
        self.assertEqual(self.act("inspect")["phase"], "fenced")

    def test_changed_candidate_credential_prevents_open(self):
        self.act("fence")
        self.runtime.verify.return_value = {"schema": 7, "protected": {"mailbox-token": "different"}}
        with self.assertRaisesRegex(ValueError, "Candidate identity"):
            self.act("open")
        self.assertEqual(self.act("inspect")["phase"], "fenced")

    def test_only_legacy_adoption_can_omit_native_admission_feature(self):
        self.assertEqual(host.effective_features(self.target, {"admission": "legacy"}), {"managedInstall"})
        for report in ("migrating", "native"):
            self.assertIn("admission", host.effective_features(self.target, {"admission": report}))
        stock = dict(self.target, adoptedLegacy=False)
        self.assertIn("admission", host.effective_features(stock, {"admission": "legacy"}))


if __name__ == "__main__":
    unittest.main()
