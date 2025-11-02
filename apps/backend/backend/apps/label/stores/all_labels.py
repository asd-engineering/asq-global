"""
backend.apps.label.stores.all_labels
"""

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.label.models import LabelModel
from backend.apps.label.stores.protocols import LabelsProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class AllLabels(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol -> ( AllLabels ) -> LabelsProtocol
    """

    SQL_FILE_PATH: str = 'apps/label/queries/all_labels.sql'

    # Inputs
    _db_connected: DBConnectedProtocol

    async def output(self) -> LabelsProtocol:
        """
        Producing strongly typed output for other step-components
        """

        try:
            labels = await self.run_query('fetch_b')
        except Exception as exc:
            raise exceptions.RecordReadingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return LabelsProtocol(
                labels=[LabelModel(**label) for label in labels]
            )
