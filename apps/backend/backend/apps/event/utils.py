"""
backend.apps.event.utils
"""

from buildpg import SqlBlock, Empty, RawDangerous, clauses, V


def get_all_vendor_accounts_query(organisation_id: int) -> SqlBlock:
    """
    Select all account_ids from organisation
    """

    return SqlBlock(
        v1=Empty(),
        op=RawDangerous(' '),
        v2=(
            clauses.Select(V('aor.account_id'))
            + clauses.From(V('account_organisation_role').as_('aor'))
            + clauses.Where(V('aor.organisation_id') == organisation_id)
        ),
    )
