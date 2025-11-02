"""
backend.apps.coupon.extractors.extracted_coupon_fields
"""

from pydantic import ValidationError

from backend.apps.base.protocols import GraphIntroProtocol
from backend.apps.coupon.extractors.protocols import (
    ExtractedCouponCreationFieldsProtocol,
    ExtractedCouponEditFieldsProtocol,
)
from backend.apps.coupon.validators.models import (
    CouponEditingInputModel,
    CouponCreationInputModel,
)
from backend.reflow import Flowable
from backend.utils import exceptions


class ExtractedCouponCreationFields(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedCouponCreationFields ) -> ExtractedCouponCreationFieldsProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedCouponCreationFieldsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        fields = self._graph_intro.request.get('input', {})

        try:
            return ExtractedCouponCreationFieldsProtocol(
                coupon_fields=CouponCreationInputModel(**fields)
            )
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
            raise exc


class ExtractedCouponEditFields(Flowable):
    """
    GraphIntroProtocol -> ( ExtractedCouponEditFields ) -> ExtractedCouponEditFieldsProtocol
    """

    # Inputs
    _graph_intro: GraphIntroProtocol

    async def output(self) -> ExtractedCouponEditFieldsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        fields = self._graph_intro.request.get('input', {})

        try:
            return ExtractedCouponEditFieldsProtocol(
                coupon_fields=CouponEditingInputModel(**fields)
            )
        except ValidationError as e:
            raise exceptions.JsonBadRequest(
                error_type=exceptions.ErrorTypes.VALIDATION,
                entity=self.__class__.__name__,
                error_key='code_injection',
            ) from e
