import json
import unittest

from management_gateway_owner import sanitize_accounts


def sanitize(record):
    content = json.dumps({'files': [{'provider': 'claude', 'auth_index': 'abc', **record}]})
    return json.loads(sanitize_accounts(content))['files'][0]


class AccountErrorKindTests(unittest.TestCase):
    def test_usage_limit_with_quota_cooldown_is_a_rate_limit(self):
        safe = sanitize({'status': 'error', 'status_message': '{"error":{"type":"rate_limit_error"}}',
                         'cooldowns': [{'scope': 'credential', 'reason': 'credential_quota'}]})
        self.assertEqual(safe['error_kind'], 'rate_limit')

    def test_rate_limit_message_without_cooldown_is_a_rate_limit(self):
        self.assertEqual(sanitize({'status': 'error', 'status_message': 'usage_limit_reached'})['error_kind'], 'rate_limit')

    def test_expired_refresh_token_needs_sign_in(self):
        safe = sanitize({'status': 'error', 'status_message': '400 invalid_grant: Refresh token expired', 'cooldowns': []})
        self.assertEqual(safe['error_kind'], 'sign_in')

    def test_error_without_message_needs_sign_in(self):
        self.assertEqual(sanitize({'status': 'error'})['error_kind'], 'sign_in')

    def test_active_account_has_no_error_kind(self):
        self.assertNotIn('error_kind', sanitize({'status': 'active'}))

    def test_raw_status_message_is_never_passed_on(self):
        self.assertNotIn('status_message', sanitize({'status': 'error', 'status_message': 'secret detail'}))


if __name__ == '__main__':
    unittest.main()
