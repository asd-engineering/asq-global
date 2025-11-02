"""
backend.tests.coupon
"""

import datetime

COUPON_MOCK = {
    'coupon_id': 1,
    'venue_id': None,
    'space_id': 1,
    'coupon_code': 'code',
    'coupon_description': None,
    'starts_from': datetime.datetime.now(),
    'expires_at': None,
    'discount_percentage': 10,
    'usage_limit': 1,
    'times_applied': 0,
    'times_used': 0,
    'is_active': True,
    'is_multi_use': False,
    'ts_created': datetime.datetime.now(),
}
