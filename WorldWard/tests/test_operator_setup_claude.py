"""The Claude route and the Windows profile location, without any provider call."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import _engine_tests  # noqa: F401  (Engine test fixtures on the path)
import operator_setup
from operator_setup import credential_available, load_operator_configuration
from solo_provider import LOCAL_OPERATION, RISE_OPERATION, SCHEMA_VERSION, TASK

try:
    from claude_proposals import ADAPTER_VERSION, CHECKED_MODELS, ClaudeProposalTransport
except ImportError:
    ADAPTER_VERSION = None


@unittest.skipIf(ADAPTER_VERSION is None, 'the pinned Engine has no Claude adapter')
class ClaudeOperatorSetupTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='irgs-operator-claude-')
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.private = self.root / 'appdata'
        self.private.mkdir(mode=0o700)
        self.profile = self.private / 'operator.json'
        self.saves = self.root / 'saves'
        self.saves.mkdir()
        self.data = {'schema_version': 1, 'enabled': True, 'model': 'claude-haiku-5-5',
            'adapter_version': ADAPTER_VERSION, 'workload': TASK, 'proposal_schema': SCHEMA_VERSION,
            'classification': 'synthetic-approved', 'policy_ref': 'synthetic-policy',
            'approval_ref': 'synthetic-approval', 'config_version': 'v1', 'price_revision': 'synthetic-price',
            'budget_units': 100, 'reservation_units': 10, 'max_output_tokens': 2048, 'max_inflight': 1,
            'deadline_seconds': 30, 'private_dir': str(self.private / 'technical'),
            'operations': [LOCAL_OPERATION, RISE_OPERATION]}
        self.write(self.data)

    def write(self, value, mode=0o600):
        self.profile.write_text(json.dumps(value)); self.profile.chmod(mode)

    def load(self):
        return load_operator_configuration(self.profile, self.saves)

    @unittest.skipIf(os.name == 'nt', 'POSIX ownership checks')
    def test_each_reviewed_claude_model_loads_as_a_direct_anthropic_route(self):
        for model in CHECKED_MODELS:
            with self.subTest(model=model):
                self.write({**self.data, 'model': model})
                config = self.load()
                route = config.operator_route
                self.assertEqual((route.developer, route.gateway, route.host, route.model, route.model_version),
                                 ('Anthropic', 'direct', 'api.anthropic.com', model, model))
                self.assertEqual(route.adapter_version, ADAPTER_VERSION)
                self.assertIsInstance(config.transport, ClaudeProposalTransport)
        self.assertFalse((self.private / 'technical').exists())  # nothing is created by loading

    @unittest.skipIf(os.name == 'nt', 'POSIX ownership checks')
    def test_unreviewed_model_mixed_provider_or_small_output_room_fails_closed(self):
        for change in ({'model': 'claude-opus-4-8'}, {'model': 'gpt-5.4-mini-2026-03-17'},
                       {'adapter_version': 'openai-responses-local-1'}, {'max_output_tokens': 512},
                       {'api_key': 'PRIVATE-LEAK-ATTEMPT'}):
            with self.subTest(change=change):
                self.write({**self.data, **change})
                with self.assertRaises(ValueError): self.load()

    @unittest.skipIf(os.name == 'nt', 'POSIX ownership checks')
    def test_each_route_checks_only_its_own_key(self):
        route = self.load().operator_route
        with patch.dict(os.environ, {'ANTHROPIC_API_KEY': 'SYNTHETIC', 'OPENAI_API_KEY': ''}):
            self.assertTrue(credential_available(route))
            self.assertFalse(credential_available())
        with patch.dict(os.environ, {'ANTHROPIC_API_KEY': '', 'OPENAI_API_KEY': 'SYNTHETIC'}):
            self.assertFalse(credential_available(route))
            self.assertTrue(credential_available())
        with patch.dict(os.environ, {'ANTHROPIC_API_KEY': 'fake\nheader'}):
            self.assertFalse(credential_available(route))

    def test_windows_accepts_a_profile_only_inside_the_users_own_appdata(self):
        # Simulated: the Windows branch is exercised here, real Windows is not.
        self.write(self.data, mode=0o644)  # POSIX permission bits mean nothing on Windows
        with patch.object(operator_setup, '_is_windows', return_value=True):
            with patch.dict(os.environ, {'LOCALAPPDATA': str(self.private)}):
                self.assertEqual(self.load().operator_route.model, 'claude-haiku-5-5')
                outside = {**self.data, 'private_dir': str(self.root / 'elsewhere')}
                self.write(outside, mode=0o644)
                with self.assertRaises(ValueError): self.load()
            self.write(self.data, mode=0o644)
            with patch.dict(os.environ, {'LOCALAPPDATA': str(self.root / 'other-user')}):
                with self.assertRaises(ValueError): self.load()
            env = {k: v for k, v in os.environ.items() if k != 'LOCALAPPDATA'}
            with patch.dict(os.environ, env, clear=True):
                with self.assertRaises(ValueError): self.load()


if __name__ == '__main__':
    unittest.main()
