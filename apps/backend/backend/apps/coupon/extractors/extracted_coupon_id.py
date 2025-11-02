"""
backend.apps.coupon.extractors.extracted_coupon_id
"""

from backend.apps.base.protocols import IntroProtocol, GraphIntroProtocol
from backend.apps.coupon.extractors.protocols import ExtractedCouponIdProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedCouponId_(Flowable):
    """
    IntroProtocol -> ( ExtractedCouponId_ ) -> ExtractedCouponIdProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedCouponIdProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            fields = await self._intro.request.json()
            coupon_id = fields.get('input', {}).get('coupon_id') or fields.get(
                'coupon_id'
            )
        except (AttributeError, TypeError) as exc:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc

        return ExtractedCouponIdProtocol(coupon_id=coupon_id)


class ExtractedCouponId(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedCouponId ) -> ExtractedCouponIdProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedCouponIdProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        context = self._graph_intro.context
        coupon_id = (
            request.get('coupon_id')
            or context.get('coupon_id')
            or request.get('input', {}).get('coupon_id')
        )

        return ExtractedCouponIdProtocol(coupon_id=coupon_id)
