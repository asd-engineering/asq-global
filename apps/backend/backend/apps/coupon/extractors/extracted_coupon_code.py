"""
backend.apps.coupon.extractors.extracted_coupon_code
"""

from pydantic import ValidationError

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.coupon.extractors.protocols import (
    ExtractedCouponCodeProtocol,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedCouponCode(Flowable):
    """
    GraphIntroProtocol -> (
        ExtractedCouponCode
    ) -> ExtractedCouponCodeProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedCouponCodeProtocol:
        """
        Producing strongly typed output for other step-components
        """

        request = self._graph_intro.request
        context = self._graph_intro.context
        code = (
            request.get('code', '')
            or context.get('code', '')
            or request.get('input', {}).get('code', '')
        )
        code = code.strip()

        try:
            return ExtractedCouponCodeProtocol(coupon_code=code)
        except ValidationError as exc:
            errors = exc.errors()
            for error in errors:
                if 'code_injection' in error.get('msg'):
                    raise exceptions.JsonBadRequest(
                        error_type=exceptions.ErrorTypes.VALIDATION,
                        entity=self.__class__.__name__,
                        error_key='code_injection',
                    ) from exc
                raise exc
