"""
backend.apps.space_service.stores.bulk_created_space_services
"""

from typing import Any, Dict

from asyncpg import ForeignKeyViolationError
from asyncpg import NotNullViolationError
from asyncpg.exceptions import NoDataFoundError
from buildpg import MultipleValues
from buildpg import Values
from buildpg import funcs

from backend.apps.database.resources.query_mixin import SQLReadingMixin
from backend.apps.database.stores.db_connected import DBConnectedProtocol
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.space.stores.protocols import SpaceProtocol
from backend.apps.space_service.models import SpaceServiceModel
from backend.apps.space_service.stores.protocols import SpaceServicesProtocol
from backend.apps.space_service.extractors.protocols import (
    ExtractedSpaceServicesToCreateProtocol,
)
from backend.apps.venue.extractors.protocols import ExtractedVenueIdProtocol
from backend.apps.venue_service.stores.protocols import VenueServicesProtocol
from backend.main import settings
from backend.reflow import Flowable
from backend.utils import exceptions


class BulkCreatedSpaceServices(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    ExtractedSpaceServicesToCreateProtocol |
    ExtractedSpaceIdProtocol |
    ExtractedVenueIdProtocol -> (
        BulkCreatedSpaceServices
    ) -> SpaceServicesProtocol
    """

    SQL_FILE_PATH: str = (
        'apps/space_service/queries/bulk_created_space_services.sql'
    )

    # Inputs
    _db_connected: DBConnectedProtocol
    _extracted_space_services: ExtractedSpaceServicesToCreateProtocol
    _extracted_space_id: ExtractedSpaceIdProtocol
    _extracted_venue_id: ExtractedVenueIdProtocol

    async def output(self) -> SpaceServicesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if not self._extracted_space_services.space_service_fields:
            return SpaceServicesProtocol(space_services=[])

        sql_values = self._prepare_sql_values()

        try:
            space_services = await self.run_query('fetch_b', **sql_values)
        except (ForeignKeyViolationError, NotNullViolationError) as exc:
            raise exceptions.NotFoundError(
                entity=self.__class__.__name__,
                error_meta={
                    'venue_id': self._extracted_venue_id.venue_id,
                    'space_id': self._extracted_space_id.space_id,
                },
                error_text=str(exc),
            ) from exc
        except NoDataFoundError as exc:
            raise exceptions.NotFoundError(
                entity=self.__class__.__name__,
                error_meta={'venue_id': self._extracted_venue_id.venue_id},
            ) from exc
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'fields': self._extracted_space_services.space_service_fields
                },
            ) from exc
        else:
            return SpaceServicesProtocol(
                space_services=[
                    SpaceServiceModel(**service) for service in space_services
                ]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        space_id = funcs.cast(self._extracted_space_id.space_id, 'int')
        venue_id = funcs.cast(self._extracted_venue_id.venue_id, 'int')

        values = [
            Values(
                system_service_id=funcs.cast(service.system_service_id, 'int'),
                price=funcs.cast(service.price or 0.0, 'decimal'),
                vat_rate=funcs.cast(service.vat_rate or 0, 'int'),
                description=funcs.cast(service.description, 'varchar'),
                is_inventory_enabled=funcs.cast(
                    service.is_inventory_enabled, 'boolean'
                ),
                is_on_demand=funcs.cast(service.is_on_demand, 'boolean'),
                max_inventory=funcs.cast(service.max_inventory, 'int'),
                is_present_in_space=funcs.cast(
                    service.is_present_in_space, 'boolean'
                ),
                space_id=funcs.cast(space_id, 'int'),
                label_id=funcs.cast(settings.LABEL_ID, 'int'),
                venue_service_order_type=funcs.cast(
                    service.order_type, 'orderitemtypes'
                ),
            )
            for service in self._extracted_space_services.space_service_fields
        ]
        multiple_values = MultipleValues(*values)

        return {
            'values': multiple_values,
            'venue_id': venue_id,
        }


class VenueServicesToAllSpacesActivator(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    VenueServicesProtocol -> (
        VenueServicesToAllSpacesActivator
    ) -> SpaceServicesProtocol
    """

    SQL_FILE_PATH: str = 'apps/space_service/queries/venue_services_to_many_spaces_activation.sql'

    # Inputs
    _db_connected: DBConnectedProtocol
    _venue_services: VenueServicesProtocol

    async def output(self) -> SpaceServicesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if not self._venue_services.venue_services:
            return SpaceServicesProtocol(space_services=[])

        sql_values = self._prepare_sql_values()

        try:
            space_services = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={
                    'venue_id': self._venue_services.venue_services[0].venue_id
                },
            ) from exc
        else:
            return SpaceServicesProtocol(
                space_services=[
                    SpaceServiceModel(**service) for service in space_services
                ]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        venue_id = funcs.cast(
            self._venue_services.venue_services[0].venue_id, 'int'
        )
        label_id = funcs.cast(settings.LABEL_ID, 'int')

        values = [
            Values(
                venue_service_id=funcs.cast(service.venue_service_id, 'int'),
                is_present_in_space=funcs.cast(False, 'boolean'),
            )
            for service in self._venue_services.venue_services
        ]
        multiple_values = MultipleValues(*values)

        return {
            'label_id': label_id,
            'values': multiple_values,
            'venue_id': venue_id,
        }


class VenueServicesToSingleSpaceActivator(Flowable, SQLReadingMixin):
    """
    DBConnectedProtocol |
    SpaceProtocol -> (
        VenueServicesToSingleSpaceActivator
    ) -> SpaceServicesProtocol
    """

    SQL_FILE_PATH: str = 'apps/space_service/queries/venue_services_to_single_space_activation.sql'

    # Inputs
    _created_space: SpaceProtocol
    _db_connected: DBConnectedProtocol

    async def output(self) -> SpaceServicesProtocol:
        """
        Producing strongly typed output for other step-components
        """

        if not self._created_space.space:
            return SpaceServicesProtocol(space_services=[])

        sql_values = self._prepare_sql_values()

        try:
            space_services = await self.run_query('fetch_b', **sql_values)
        except Exception as exc:
            raise exceptions.RecordCreatingError(
                entity=self.__class__.__name__,
                error_text=str(exc),
                error_meta={'space_id': self._created_space.space.space_id},
            ) from exc
        else:
            return SpaceServicesProtocol(
                space_services=[
                    SpaceServiceModel(**service) for service in space_services
                ]
            )

    def _prepare_sql_values(self) -> Dict[str, Any]:
        """
        Preparing SQL values for query
        """

        space_id = funcs.cast(self._created_space.space.space_id, 'int')
        label_id = funcs.cast(settings.LABEL_ID, 'int')

        return {
            'label_id': label_id,
            'space_id': space_id,
        }
