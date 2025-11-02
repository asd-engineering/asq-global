"""
backend.apps.venue_tag.stores.added_venue_tags
"""

from typing import Any, Dict

from buildpg import funcs, Values, MultipleValues

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.tag.extractors.protocols import (
    ExtractedTagIdsProtocol,
)
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.apps.venue_tag.models import VenueTagModel
from backend.apps.venue_tag.stores.protocols import VenueTagsProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class AddedVenueTags(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedTagIdsProtocol |
    ExtractedVenueIdProtocol -> (
        AddedVenueTags
    ) -> VenueTagsProtocol
    """

    SQL_FILE_PATH: str = 'apps/venue_tag/queries/add_venue_tags.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_tag_ids: ExtractedTagIdsProtocol
    _extracted_venue_id: ExtractedVenueIdProtocol

    async def output(self) -> VenueTagsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        sql_values = self._prepare_sql_values()

        try:
            added_venue_tags = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'tag_ids': self._extracted_tag_ids.tag_ids,
                    'venue_id': self._extracted_venue_id.venue_id,
                },
            ) from exc
        else:
            return VenueTagsProtocol(
                venue_tags=[VenueTagModel(**tag) for tag in added_venue_tags]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        tag_ids = self._extracted_tag_ids.tag_ids
        if tag_ids:
            values = [
                Values(
                    tag_id=funcs.cast(tag_id, 'int'),
                )
                for tag_id in tag_ids
            ]
            multiple_values = MultipleValues(*values)
        else:
            values = [
                Values(
                    tag_id=funcs.cast(None, 'int'),
                )
            ]
            multiple_values = MultipleValues(*values)

        venue_id = funcs.cast(self._extracted_venue_id.venue_id, 'int')

        return {
            'values': multiple_values,
            'venue_id': venue_id,
        }
