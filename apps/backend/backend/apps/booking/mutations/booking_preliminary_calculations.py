"""
backend.apps.booking.mutations.booking_preliminary_calculations
"""

from typing import Any, Dict, Optional

from asyncpg.pool import PoolConnectionProxy
from tartiflette import Resolver
from tartiflette.execution.types import ResolveInfo

from backend.apps.booking.extractors.extracted_booking_edit_mode import (
    ExtractedBookingEditMode,
)
from backend.apps.booking.extractors.extracted_calculation_details import (
    ExtractedCalculationDetails,
)
from backend.apps.booking.signals.calculated import Calculated
from backend.apps.booking.stores.booking_calculation import (
    PreliminaryBookingCalculation,
)
from backend.apps.coupon.extractors.extracted_coupon_id import (
    ExtractedCouponId,
)
from backend.apps.database.stores import DBConnector
from backend.apps.database.stores.chain_wrapper import ChainWrapper
from backend.reflow import Reflow
from backend.utils.graphql_request_context import GraphQLRequestContext


def calculations_flow(
    connection: PoolConnectionProxy, request: GraphQLRequestContext
) -> Reflow:
    """
    Constructing sequence of step-components
    """

    return (
        Reflow()
        .with_components(
            {
                'calculated': Calculated(),
                'db_connected': DBConnector(connection),
                'extracted_booking_edit_mode': ExtractedBookingEditMode(),
                'extracted_calculation_details': ExtractedCalculationDetails(),
                'extracted_coupon_id': ExtractedCouponId(),
                'preliminary_booking_calculation': PreliminaryBookingCalculation(
                    request=request
                ),
            }
        )
        .with_relations(
            {
                'calculated': [
                    {
                        'preliminary_booking_calculation': [
                            'db_connected',
                            'extracted_calculation_details',
                            'extracted_coupon_id',
                            'extracted_booking_edit_mode',
                        ],
                    },
                ],
            }
        )
    )


@Resolver('Mutation.get_booking_preliminary_calculation')
@ChainWrapper(read_only=True)
async def get_booking_preliminary_calculation(
    parent: Optional[Any],
    args: Any,
    ctx: GraphQLRequestContext,
    info: ResolveInfo,
    **kwargs: Any,
) -> Dict[str, Any]:
    """
    Mutation in charge of making preliminary calculations of the booking set-up giving the initial details.
    """

    conn = kwargs['conn']
    intro = kwargs['intro']

    outro = await calculations_flow(conn, ctx).resolved(intro)
    return outro.response
