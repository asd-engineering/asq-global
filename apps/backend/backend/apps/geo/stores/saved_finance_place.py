"""
backend.apps.geo.stores.saved_finance_place
"""

from typing import Any, Dict

from buildpg import Values, funcs

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.geo.models import GeoModel
from backend.apps.geo.stores.protocols import FetchedPlacesInfoProtocol
from backend.apps.geo.stores.protocols import SavedFinancePlaceProtocol
from backend.reflow import Flowable
from backend.utils import exceptions


class SavedFinancePlace(Flowable, SQLReadingMixin):
    """
    FetchedPlacesInfoProtocol |
    DBConnectedProtocol -> ( SavedFinancePlace ) -> SavedFinancePlaceProtocol
    """

    SQL_FILE_PATH: str = 'apps/geo/queries/saved_place.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _fetched_places_info: FetchedPlacesInfoProtocol

    async def output(self) -> SavedFinancePlaceProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if not self._fetched_places_info.place_info:
            return SavedFinancePlaceProtocol(
                finance_place_geo=None, is_saved=False, raw_data={}
            )

        sql_values = self._prepare_sql_values()

        try:
            record = await self.run_query('fetchrow_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
            ) from exc
        else:
            return SavedFinancePlaceProtocol(
                finance_place_geo=GeoModel(**record) if record else None,
                is_saved=True,
                raw_data=self._fetched_places_info.finance_place_info.get(
                    'raw', {}
                ),
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        raw_data = self._fetched_places_info.finance_place_info.get('raw', {})
        raw_data_result = raw_data.get('result', {})
        raw_data_result_address_components = raw_data_result.get(
            'address_components', []
        )

        address_components = {}
        for components in raw_data_result_address_components:
            _comp = components.get('types', [])
            for _type in _comp:
                if _type != 'political':
                    address_components[_type] = components['short_name']
        raw = funcs.cast(raw_data, 'json')
        place_info = self._fetched_places_info.finance_place_info.get(
            'place_info', {}
        )
        fields_data = {
            'place_id': funcs.cast(place_info.get('place_id'), 'varchar'),
            'longitude': funcs.cast(place_info.get('longitude'), 'float'),
            'latitude': funcs.cast(place_info.get('latitude'), 'float'),
            'city': funcs.cast(place_info.get('city'), 'varchar'),
            'street': funcs.cast(place_info.get('street'), 'varchar'),
            'street_number': funcs.cast(
                place_info.get('street_number'), 'varchar'
            ),
            'region': funcs.cast(place_info.get('region'), 'varchar'),
            'address': funcs.cast(place_info.get('address'), 'varchar'),
            'postal_code': funcs.cast(
                place_info.get('postal_code'), 'varchar'
            ),
            'country_code': funcs.cast(
                address_components.get('country'), 'varchar'
            ),
        }
        values = Values(**fields_data)

        return {
            'raw': raw,
            'values': values,
        }
