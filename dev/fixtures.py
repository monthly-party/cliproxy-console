"""Datasets for dev/preview.py, shaped like the gateway's own replies.

`demo` looks like an ordinary day. `worst` spreads realistic extremes across the rows:
long and one-letter emails, no email at all, every account state, amounts from 0 to millions,
currencies without decimals. `empty`, `one`, `many` and `offline` cover the counts.
Values are fixed (seeded), so two screenshots of one dataset differ only by the change under test.
"""
import math
import random
import time

HOUR, DAY = 3600, 86400
RANGES = {'24h': (DAY, HOUR), '7d': (7 * DAY, 6 * HOUR), '30d': (30 * DAY, DAY), '90d': (90 * DAY, DAY)}
TOKENS = ('input', 'cache_read', 'cache_write', 'output', 'reasoning', 'total')
DATASETS = ('demo', 'worst', 'empty', 'one', 'many', 'offline')
OFF = {'enabled': False, 'used': None, 'limit': None, 'balance': None, 'currency': 'USD', 'limit_reached': False}


def iso(seconds):
    return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(seconds))


def account(provider, email, **options):
    """One account: `left` maps window kinds to the % remaining, `resets` to hours until reset."""
    return {'provider': provider, 'email': email, 'left': {}, 'resets': 60, 'status': 'active', 'tokens': 0, 'cost': 0.0, **options}


def ticket(kind, hours, left=1, total=1, **options):
    """One reset ticket that expires in `hours`; None for no expiry date."""
    return {'kind': kind, 'hours': hours, 'left': left, 'total': total, 'label': None, 'usable_now': True, 'needs_limit': False, 'paused': False, **options}


def demo():
    return [
        account('claude', 'maya.chen@example.com', left={'weekly': 35, 'fable': 75}, resets=71, tokens=1.1e9, cost=604, sessions=5,
                tickets=[ticket('weekly', 2.9)], priority=True, credits=OFF),
        account('claude', 'ops@example.org', left={'weekly': 89, 'fable': 100}, resets=32, tokens=0, credits=OFF, tickets=[ticket('weekly', 19 * 24, label='Holiday bonus')], routing='quota-eligible'),
        account('claude', 'sam.ortiz@example.com', left={'weekly': 14, 'fable': 95}, resets=-20, status='error', error='sign_in', stale=429,
                checked=6 * DAY, tokens=0, credits=OFF, routing='quota-blocked', reason='known_unavailable'),
        account('claude', 'studio@example.com', left={'weekly': 7, 'fable': 98}, resets=17.3, tokens=9.4e8, cost=431,
                tickets=[ticket('session', 24 * 9.5, needs_limit=True, usable_now=False), ticket('weekly', 2.9, label='Holiday bonus')], routing='quota-candidate',
                credits={'enabled': True, 'used': 12.4, 'limit': 50.0, 'balance': 37.6, 'currency': 'USD', 'limit_reached': False}),
        account('codex', 'maya.chen@example.com', left={'weekly': 95}, resets=159, tokens=1.05e9, cost=591, live=1, plan='pro', routing='quota-candidate',
                credits={'has_credits': False, 'unlimited': False, 'balance': '0'}),
    ]


def worst():
    return [
        account('claude', 'bartholomew.fitzgerald@northwind-industries-holdings.example.com', left={'weekly': 3.4, 'five': 0, 'fable': 100}, resets=166.9,
                tokens=1.284e12, cost=1234567.89, live=12, sessions=1284, stale=503, checked=40 * DAY, routing='quota-candidate', plan='max_20x_enterprise_annual',
                tickets=[ticket('fable', 23.99, label='Thank you for being an early member of the extended context preview programme'), ticket(None, 0.02, label='Launch'),
                         ticket('weekly', 24 * 364, left=9, total=12), ticket('full', None, paused=True, usable_now=False), ticket('session', 30, needs_limit=True, usable_now=False)],
                credits={'enabled': True, 'used': 12345.67, 'limit': 20000.0, 'balance': 1284567.5, 'currency': 'USD', 'limit_reached': False}),
        account('claude', 'a@b.test', status='error', error='sign_in', left={}, tokens=0, routing='quota-blocked', reason='known_unavailable'),
        account('claude', 'first.last+billing-notifications@example.com', status='error', error='rate_limit', left={'weekly': 0, 'five': 62, 'fable': 0}, resets=9.5,
                tokens=7.2e9, cost=0.004, routing='quota-blocked', reason='weekly_exhausted',
                credits={'enabled': True, 'used': 50.0, 'limit': 50.0, 'balance': 0.0, 'currency': 'USD', 'limit_reached': True}),
        account('claude', 'ops@sub.department.region.example.test', disabled=True, left={'weekly': 41, 'fable': 12}, resets=0.02, tokens=8.8e6, cost=3.1, tickets=[ticket('weekly', -0.1)], credits=OFF),
        account('claude', None, status='refreshing', left={'weekly': 100}, resets=None, tokens=1, cost=0.0, routing='unknown', reason='quota_reset_unknown',
                credits={'enabled': True, 'used': 0.0, 'limit': None, 'balance': None, 'currency': 'USD', 'limit_reached': False}),
        account('claude', 'nam.đặng.thị.ngọc.hân@example.test', left={'weekly': 15, 'fable': 39.6}, resets=100, tokens=5.5e8, cost=99.995, unavailable=True, priority=True,
                credits={'enabled': True, 'used': 184500.0, 'limit': 200000.0, 'balance': None, 'currency': 'JPY', 'limit_reached': False}),
        account('codex', 'bartholomew.fitzgerald@northwind-industries-holdings.example.com', left={'weekly': 0.4, 'five': 88}, resets=3, tokens=4.4e11, cost=98765.4, live=1, sessions=1,
                plan='enterprise', routing='quota-eligible', unlisted=3, credits={'has_credits': True, 'unlimited': False, 'overage_limit_reached': True, 'balance': '1284567.25'}),
        account('codex', '王秀英@例子.测试', left={'weekly': 55}, resets=40, tokens=3e6, cost=1.2, plan='pro', routing='quota-eligible',
                credits={'has_credits': True, 'unlimited': True, 'balance': None}),
        account('codex', 'j@example.test', disabled=True, left={'weekly': 72, 'five': 100}, resets=90, tokens=0, plan='plus',
                credits={'has_credits': True, 'unlimited': False, 'balance': '0.5'}),
        account('codex', 'نور.الهدى@example.test', left={}, tokens=0, status='active', routing='unknown', reason='quota_missing'),
    ]


def one():
    return [account('claude', 'jo@example.com', left={'weekly': 1}, resets=1, tokens=1, cost=0.01, live=1, sessions=1, tickets=[ticket('weekly', 47)], routing='quota-candidate',
                    credits={'enabled': True, 'used': 1.0, 'limit': 1.0, 'balance': None, 'currency': 'USD', 'limit_reached': False})]


def many():
    # 64 is the most accounts the gateway reports.
    source = random.Random(64)
    return [account('claude' if i < 40 else 'codex', f'pool.member.{i + 1:02d}@example.com', left={'weekly': source.randint(0, 100), 'fable': source.randint(0, 100)},
                    resets=source.uniform(1, 160), tokens=source.uniform(1e6, 9e9), cost=source.uniform(0.1, 900), routing='quota-eligible', credits=OFF if i < 40 else None)
            for i in range(64)]


BUILDERS = {'demo': demo, 'worst': worst, 'empty': list, 'one': one, 'many': many, 'offline': demo}


class Dataset:
    """In-memory gateway for one dataset; blocking an account sticks until the preview restarts."""

    def __init__(self, name):
        self.name = name
        self.now = time.time()
        self.accounts = BUILDERS[name]()
        self.compaction = name == 'worst'
        for i, item in enumerate(self.accounts):
            item['index'] = f'{item["provider"]}{i:02d}'

    # -------------------------------------------------------------- accounts
    def credentials(self):
        preferred = {a['provider']: a['index'] for a in self.accounts if a.get('priority')}
        files = []
        for a in self.accounts:
            row = {'id': a['index'], 'name': a['index'] + '.json', 'provider': a['provider'], 'email': a['email'], 'auth_index': a['index'],
                   'status': a['status'], 'disabled': a.get('disabled', False), 'unavailable': a.get('unavailable', False),
                   'activity': {'kind': 'recent', 'completed_in_current_window': a.get('sessions', 0) * 3, 'window_minutes': 10, 'success': 640122, 'failed': 37},
                   'routing_preference': {'preferred_auth_index': preferred.get(a['provider']), 'revision': '0' * 64, 'status': 'ok',
                                          'mode': 'preferred' if a['provider'] in preferred else 'automatic'}}
            if a.get('error'):
                row['error_kind'] = a['error']
            if a.get('error') == 'rate_limit':
                row['next_retry_after'] = iso(self.now + a['resets'] * HOUR)
            if a.get('routing'):
                row['quota_priority'] = {'kind': a['routing'], 'reasonCode': a.get('reason', 'fresh_quota_remaining'), 'model': 'claude-opus-5-6'}
            files.append(row)
        return {'files': files}

    def quota(self):
        rows = []
        for a in self.accounts:
            windows = []
            for kind, left in a['left'].items():
                window = {'kind': 'five_hour' if kind == 'five' else 'weekly', 'used_percent': 100 - left, 'bucket': kind}
                if kind == 'fable':
                    window['model_prefix'] = 'claude-fable'
                if a['resets'] is not None:
                    window['reset_at'] = iso(self.now + (min(a['resets'], 4.9) if kind == 'five' else a['resets']) * HOUR)
                windows.append(window)
            extras = {'plan_type': a.get('plan')}
            tickets = [{**{k: v for k, v in t.items() if k != 'hours'}, 'id': f'ticket-{i}', 'expires_at': None if t['hours'] is None else iso(self.now + t['hours'] * HOUR)}
                       for i, t in enumerate(a.get('tickets', [])) if t['left']]
            left = a.get('unlisted') or sum(t['left'] for t in tickets)
            usable = sum(t['usable_now'] for t in tickets)
            listed = {} if a.get('unlisted') else {'tickets': tickets}
            if a['provider'] == 'claude':
                extras['claude_reset_allowance'] = {'remaining_count': left, 'eligible': True, 'at_limit': False, 'usable_now': usable > 0, **listed}
                if a.get('credits'):
                    extras['usage_credits'] = a['credits']
            else:
                extras['reset_credits'] = {'available_count': left, 'applicable_available_count': usable, **listed}
                if a.get('credits'):
                    extras['credits'] = a['credits']
            observed = self.now - a.get('checked', 400) if a['left'] else None
            rows.append({'auth_index': a['index'], 'provider': a['provider'], 'status': 200 if a['left'] else 503, 'extras': extras, 'windows': windows,
                         'cache': {'observed_at': observed and iso(observed), 'next_check_at': iso(self.now + 200), 'stale': bool(a.get('stale')) or not a['left'],
                                   'error_status': a.get('stale'), 'retry_after_seconds': 200}})
        return {'accounts': rows}

    def live(self):
        models = ['claude-opus-5-6', 'gpt-6.3-astra', 'claude-haiku-5-5']
        return {'available': True, 'observed_at': self.now, 'accounts': {
            a['index']: {'in_flight': a.get('live', 0), 'sessions': a.get('sessions', 0), 'last_finished_at': self.now - 90,
                         'requests': [{'model': models[i % 3], 'running_seconds': 40 * i + 5, 'new_binding': i == 0, 'fallback': i == 1} for i in range(min(8, a.get('live', 0)))]}
            for a in self.accounts if a.get('live') or a.get('sessions')}}

    # ----------------------------------------------------------------- usage
    def split(self, tokens, cost):
        parts = {'input': tokens * 0.02, 'cache_read': tokens * 0.93, 'cache_write': tokens * 0.035, 'output': tokens * 0.015, 'reasoning': tokens * 0.004, 'total': tokens}
        return {**{k: round(v) for k, v in parts.items()}, 'cost': cost, 'savings': cost * 8, 'input_cost': cost * 0.1, 'cache_read_cost': cost * 0.45,
                'cache_write_cost': cost * 0.2, 'output_cost': cost * 0.25, 'unpriced_tokens': 0, 'unpriced_requests': 0}

    def usage(self, range_key):
        span, size = RANGES[range_key]
        end = (math.floor(self.now / size) + 1) * size
        slots, days = span // size, span / DAY
        source = random.Random(range_key)
        accounts, series = [], [dict.fromkeys(('requests', 'failed', 'cost', *TOKENS), 0) for _ in range(slots)]
        for a in self.accounts:
            if not a['tokens']:
                continue
            shape = [max(0.0, source.gauss(0.5, 0.5)) for _ in range(slots)]
            shape[-1] = shape[-1] or 0.1
            requests = max(1, round(a['tokens'] * days / 180000))
            points = []
            for share, total in zip((s / sum(shape) for s in shape), series):
                point = {**self.split(a['tokens'] * days * share, a['cost'] * days * share), 'requests': round(requests * share), 'failed': 0}
                points.append(point)
                for key in total:
                    total[key] += point[key]
            accounts.append({'auth_index': a['index'], 'provider': a['provider'], 'requests': requests, 'failed': requests // 440, 'last_used': self.now - 700, 'sessions': max(1, requests // 90),
                             **self.split(a['tokens'] * days, a['cost'] * days), 'series': points, 'latency_p50_ms': 8400, 'latency_p95_ms': 61000, 'ttft_p50_ms': 1900, 'tps_p50': 64.2, 'tps_p90': 120.0})
        accounts.sort(key=lambda row: -row['total'])
        tokens, cost = sum(a['total'] for a in accounts), sum(a['cost'] for a in accounts)
        count = sum(a['requests'] for a in accounts)
        totals = {**self.split(tokens, cost), 'requests': count, 'failed': sum(a['failed'] for a in accounts), 'sessions': sum(a['sessions'] for a in accounts)}
        previous = {**self.split(tokens * 1.8, cost * 1.7), 'requests': round(count * 1.2), 'failed': 0, 'sessions': 1}
        models = [('claude-opus-5-6', 'claude'), ('gpt-6.3-astra', 'codex'), ('gpt-6.2-sol', 'codex'), ('claude-haiku-5-5', 'claude')]
        clients = ['Claude Code', 'ai-sdk-openai', 'T3 Code', 'Codex']
        if self.name == 'worst':
            models.insert(0, ('claude-opus-5-6-20261201-extended-context-1m-preview', 'claude'))
            clients.insert(0, 'internal-regression-harness-with-a-long-user-agent/12.4.1284')
            totals.update(failed=count // 2, unpriced_tokens=round(tokens * 0.004), unpriced_requests=3)
        shares = [0.55, 0.25, 0.12, 0.06, 0.02]
        breakdown = lambda share: {**self.split(tokens * share, cost * share), 'requests': round(count * share), 'sessions': max(1, round(count * share / 90))}
        return {'range': range_key, 'start': end - span, 'end': end, 'bucket_seconds': size, 'totals': totals, 'previous': previous if tokens else {**previous, 'total': 0, 'cost': 0},
                'accounts': accounts, 'series': series, 'tps_p50': 58.3 if tokens else None, 'tps_samples': count,
                'models': [{'model': m, 'provider': p, 'tps_p50': 61.0, **breakdown(s)} for (m, p), s in zip(models, shares)] if tokens else [],
                'clients': [{'client': c, **breakdown(s)} for c, s in zip(clients, shares)] if tokens else [],
                'failures': [{'status': 429, 'requests': 30}, {'status': 529, 'requests': 7}] if totals['failed'] else [],
                'pricing': {'status': 'fresh', 'fetched_at': self.now - 9000}, 'unpriced_models': ['gpt-image-2'] if totals['unpriced_tokens'] else [], 'labels': self.labels()}

    def labels(self):
        rows = {a['index']: {'auth_index': a['index'], 'provider': a['provider'], 'email': a['email'], 'first_seen': i, 'removed_at': None} for i, a in enumerate(self.accounts)}
        if self.name == 'worst':
            rows['gone'] = {'auth_index': 'gone', 'provider': 'claude', 'email': 'left.the.company.last.year@example.com', 'first_seen': 99, 'removed_at': self.now - 9 * DAY}
        return rows

    def requests(self, params):
        used = [a for a in self.accounts if a['tokens'] and params.get('account') in (None, a['index'])]
        rows = []
        for i in range(60 if used else 0):
            a = used[i % len(used)]
            model = 'gpt-6.3-astra' if a['provider'] == 'codex' else 'claude-opus-5-6'
            failed = i % 9 == 4
            if params.get('failed') == '1' and not failed:
                continue
            rows.append({'id': i, 'ts': self.now - i * 47, 'auth_index': a['index'], 'model': model, 'response_model': 'claude-opus-5-6-20261201-extended-context-1m-preview' if self.name == 'worst' and i % 4 == 0 else model,
                         'client': 'T3 Code' if i % 3 else 'Claude Code', 'reasoning_effort': 'xhigh' if i % 2 else None, 'input': 1200, 'cache_read': 184000 + i, 'cache_write': 2100, 'output': 940, 'reasoning': 300,
                         'total': 188240 + i, 'latency_ms': 8400 + i * 311, 'ttft_ms': 1900, 'tps': None if failed else 61.2, 'cost': None if i % 11 == 0 else 0.42, 'failed': int(failed), 'status': 529 if failed else 200})
        return {'requests': rows, 'next_before': '1_1' if rows else None, 'labels': self.labels()}

    def history(self, range_key):
        span, _ = RANGES[range_key]
        windows = []
        for i, a in enumerate(self.accounts):
            if 'weekly' not in a['left']:
                continue
            points = [[self.now - span + span * j / 80, ((j + i * 9) * 2.4) % 100, None] for j in range(81)]
            windows.append({'auth_index': a['index'], 'bucket': 'seven_day', 'kind': 'weekly', 'model': None, 'points': points})
        return {'range': range_key, 'start': self.now - span, 'windows': windows, 'labels': self.labels()}

    def versions(self):
        client = lambda installed, latest: {'installed': {'version': installed, 'binary': '/usr/local/bin/client'}, 'latest': {'version': latest}, 'update_available': installed != latest,
                                            'builtin': '2.1.280', 'pinned_agent': None, 'update': {'phase': 'idle'}}
        return {'proxy': {'running': {'version': '8.1.28', 'commit': 'd5c7cba21', 'built_at': iso(self.now - 9 * DAY), 'source_build': False}, 'can_update': True, 'update_available': True,
                          'latest': {'version': '8.1.31', 'checked_at': self.now - 700, 'published_at': iso(self.now - DAY), 'url': 'https://example.com/releases'}},
                'update': {'phase': 'idle'}, 'claude': {**client('2.1.348', '2.1.350'), 't3_recognized': True, 'stabilized': False}, 'codex': client('0.178.0', '0.178.0')}

    # --------------------------------------------------------------- routing
    def reply(self, method, route, params, body):
        """(status, document) for one API route, or None for routes the preview does not fake."""
        if self.name == 'offline':
            return 502, {'error': 'Management service unavailable'}
        if method == 'POST' and route == '/account-status':
            for a in self.accounts:
                if a['index'] == body['authIndex']:
                    a['disabled'] = body['disabled']
            return 200, self.credentials()
        if method == 'POST' and route == '/reset-ticket':
            for a in self.accounts:
                if a['index'] == body['authIndex'] and body['ticketId']:
                    a['tickets'][int(body['ticketId'].split('-')[1])]['left'] -= 1
            return 200, {'provider': body['provider'], 'result': 'reset', 'spent': True, 'resets_left': 0}
        if method == 'POST' and route == '/codex-background-compaction':
            self.compaction = body['enabled']
            return 200, {'enabled': self.compaction}
        if method != 'GET':
            return 503, {'error': 'preview_only'}
        reads = {'/credentials': self.credentials, '/dashboard/quota': self.quota, '/dashboard/live': self.live, '/proxy-versions': self.versions,
                 '/codex-fast-mode': lambda: {'enabled': self.name == 'worst'},
                 '/codex-background-compaction': lambda: {'enabled': self.compaction},
                 '/dashboard/usage': lambda: self.usage(params.get('range', '24h')), '/dashboard/quota-history': lambda: self.history(params.get('range', '7d')),
                 '/dashboard/requests': lambda: self.requests(params),
                 '/dashboard/status': lambda: {'tracking_since': self.now - 75 * DAY, 'stored_requests': 644012, 'last_poll_at': time.time(), 'last_error': None, 'pending': 0}}
        return (200, reads[route]()) if route in reads else None
