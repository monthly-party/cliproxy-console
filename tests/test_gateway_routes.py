import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

from account_preferences import AccountPreferences, PreferenceError
from management_gateway_owner import Gateway, validate_request
from quota_poller import SharedQuotaCollector


class QuotaOverviewTests(unittest.TestCase):
    def overview(self, provider, body):
        with tempfile.TemporaryDirectory() as folder:
            def request(key, path, payload=None):
                if path == '/credentials':
                    return 200, {'files': [{'provider': provider, 'auth_index': 'a', 'disabled': True}]}
                return 200, {'status_code': 200, 'body': body}
            collector = SharedQuotaCollector('key', Path(folder)/'snapshot.json', Path(folder)/'cache.json',
                                             clock=lambda: datetime(2026, 12, 25, tzinfo=timezone.utc),
                                             request=request, initial_grace_seconds=0)
            collector.tick()
            return Gateway.quota_overview(SimpleNamespace(quota_collector=collector))['accounts']

    def test_blocked_claude_account_reports_limits_and_credits(self):
        [account] = self.overview('claude', {
            'seven_day': {'utilization': 30, 'resets_at': '2026-12-28T03:00:00Z'},
            'extra_usage': {'is_enabled': True, 'monthly_limit': 2000, 'used_credits': 500, 'currency': 'USD'}})
        self.assertEqual(account['windows'][0]['used_percent'], 30)
        self.assertEqual(account['extras']['usage_credits'], {
            'enabled': True, 'used': 5.0, 'limit': 20.0, 'balance': None, 'currency': 'USD', 'limit_reached': False})

    def test_blocked_codex_account_reports_limits_and_credits(self):
        [account] = self.overview('codex', {
            'rate_limit': {'allowed': True, 'primary_window': {'used_percent': 6, 'limit_window_seconds': 604800,
                                                               'reset_at': 1798743289}},
            'credits': {'has_credits': True, 'unlimited': False, 'overage_limit_reached': True, 'balance': '1250.5',
                        'approx_local_messages': [1, 2]}})
        self.assertEqual(account['windows'][0]['used_percent'], 6)
        self.assertEqual(account['extras']['credits'], {
            'has_credits': True, 'unlimited': False, 'overage_limit_reached': True, 'balance': '1250.5'})


class AccountStatusTests(unittest.TestCase):
    route = '/v8/management/account-status'

    def setUp(self):
        self.files = [
            {'provider': 'codex', 'name': 'first.json', 'auth_index': 'a', 'priority': 1, 'disabled': False},
            {'provider': 'anthropic', 'name': 'second.json', 'auth_index': 'b', 'disabled': False},
        ]
        self.writes = []
        self.accounts = AccountPreferences(b'', request=self.request)

    def request(self, method, path, payload=None):
        if method == 'GET':
            self.assertEqual(path, '/credentials')
            return json.dumps({'files': self.files}).encode()
        self.assertEqual((method, path), ('PATCH', '/credentials/status'))
        self.writes.append(payload)
        for row in self.files:
            if row['auth_index'] == payload['auth_index'] and row['name'] == payload['name']:
                row['disabled'] = payload['disabled']
        return b'{"status":"ok"}'

    def test_block_and_unblock_only_the_selected_account_without_changing_priority(self):
        for disabled in (True, False):
            body = json.dumps({'provider': 'codex', 'authIndex': 'a', 'disabled': disabled}).encode()
            self.assertEqual(validate_request('POST', self.route, body), self.route)
            reply = self.accounts.set_disabled('codex', 'a', disabled)
            self.assertEqual(self.writes[-1], {'name': 'first.json', 'auth_index': 'a', 'disabled': disabled})
            first, second = json.loads(reply)['files']
            self.assertIs(first['disabled'], disabled)
            self.assertEqual(first['priority'], 1)
            self.assertFalse(second['disabled'])

    def test_repeat_block_and_unblock_are_idempotent_for_claude(self):
        for disabled in (True, True, False, False):
            self.accounts.set_disabled('claude', 'b', disabled)
        self.assertEqual([write['disabled'] for write in self.writes], [True, False])

    def test_unknown_mismatched_and_ambiguous_accounts_cannot_be_blocked(self):
        for provider, index in [('codex', 'missing'), ('claude', 'a')]:
            with self.assertRaises(PreferenceError):
                self.accounts.set_disabled(provider, index, True)
        self.files.append(dict(self.files[0], name='other.json'))
        with self.assertRaises(PreferenceError):
            self.accounts.set_disabled('codex', 'a', True)
        self.assertEqual(self.writes, [])

    def test_block_still_works_with_external_priority(self):
        self.files[0]['priority'] = 5
        self.accounts.set_disabled('codex', 'a', True)
        self.assertTrue(self.files[0]['disabled'])
        self.assertEqual(self.files[0]['priority'], 5)

    def test_does_not_report_success_or_reenable_when_change_is_unconfirmed(self):
        def unchanged(method, path, payload=None):
            if method == 'PATCH':
                self.writes.append(payload)
                return b'{"status":"ok"}'
            return self.request(method, path)

        with self.assertRaises(PreferenceError) as error:
            AccountPreferences(b'', request=unchanged).set_disabled('codex', 'a', True)
        self.assertEqual(error.exception.code, 'account_status_not_confirmed')
        self.assertEqual(len(self.writes), 1)

    def test_requires_exact_provider_account_and_boolean(self):
        fields = {'provider': 'claude', 'authIndex': 'b', 'disabled': True}
        for invalid in [{'provider': 'unmanaged'}, {'authIndex': None}, {'authIndex': '../file'},
                        {'name': 'first.json'}, {'disabled': 1}, {'disabled': 'false'}, {'priority': 1}]:
            with self.assertRaises(ValueError, msg=invalid):
                validate_request('POST', self.route, json.dumps({**fields, **invalid}).encode())
        for method, route in [('GET', self.route), ('POST', self.route + '?all=true'),
                              ('PATCH', '/v8/management/credentials/status')]:
            with self.assertRaises(ValueError):
                validate_request(method, route, json.dumps(fields).encode())


class FastModeRouteTests(unittest.TestCase):
    def test_reads_and_switches_with_exactly_one_boolean(self):
        self.assertEqual(validate_request('GET', '/v8/management/codex-fast-mode', b''), '/v8/management/codex-fast-mode')
        for enabled in (True, False):
            body = json.dumps({'enabled': enabled}).encode()
            self.assertEqual(validate_request('POST', '/v8/management/codex-fast-mode', body), '/v8/management/codex-fast-mode')

    def test_refuses_anything_else(self):
        for method, path, body in [
            ('POST', '/v8/management/codex-fast-mode', b'{"enabled": "yes"}'),
            ('POST', '/v8/management/codex-fast-mode', b'{"enabled": 1}'),
            ('POST', '/v8/management/codex-fast-mode', b'{"enabled": true, "rule": {}}'),
            ('POST', '/v8/management/codex-fast-mode?x=1', b'{"enabled": true}'),
            ('GET', '/v8/management/codex-fast-mode', b'{"enabled": true}'),
            ('PATCH', '/v8/management/config/requests/payload', b'{"override": []}'),
            ('GET', '/v8/management/config/requests/payload/override', b''),
        ]:
            with self.assertRaises(ValueError, msg=(method, path, body)):
                validate_request(method, path, body)


class BackgroundCompactionRouteTests(unittest.TestCase):
    route = '/v8/management/codex-background-compaction'

    def test_reads_and_switches_with_exactly_one_boolean(self):
        self.assertEqual(validate_request('GET', self.route, b''), self.route)
        for enabled in (True, False):
            self.assertEqual(validate_request('POST', self.route, json.dumps({'enabled': enabled}).encode()), self.route)

    def test_refuses_anything_else(self):
        for method, path, body in [
            ('POST', self.route, b'{"enabled": "yes"}'),
            ('POST', self.route, b'{"enabled": 1}'),
            ('POST', self.route, b'{}'),
            ('POST', self.route, b'{"enabled": true, "path": "/etc"}'),
            ('POST', self.route + '?x=1', b'{"enabled": true}'),
            ('GET', self.route, b'{"enabled": true}'),
            ('DELETE', self.route, b''),
        ]:
            with self.assertRaises(ValueError, msg=(method, path, body)):
                validate_request(method, path, body)


if __name__ == '__main__':
    unittest.main()
