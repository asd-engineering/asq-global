"""
backend.tests.space_configuration.test_extractors
"""

import enum

import pytest
from aiohttp.test_utils import make_mocked_request, make_mocked_coro
from pydantic import ValidationError

from backend.apps.base.protocols import (
    GraphIntroProtocol,
    IntroProtocol,
)
from backend.apps.space.extractors.protocols import ExtractedSpaceIdProtocol
from backend.apps.space_configuration.extractors.extracted_space_configuration_fields import (
    ExtractedSpaceConfigurationFields,
)
from backend.apps.space_configuration.extractors.protocols import (
    ExtractedSpaceConfigurationFieldsProtocol,
)
from backend.apps.space_configuration.extractors.extracted_space_configuration_fields_ import (
    ExtractedSpaceConfigurationFields_,
)
from backend.tests.conftest import not_raises
from backend.utils.graphql_request_context import GraphQLRequestContext


SPACE_CONFIGURATION_FIELDS = [
    {
        'configuration_id': 1,
        'is_default': True,
        'configuration_price': 20.0,
        'min_guests': 5,
        'max_guests': 30,
    },
    {
        'configuration_id': 2,
        'is_default': False,
        'configuration_price': 20.0,
        'min_guests': 50,
        'max_guests': 300,
    },
]


class DefaultCase(enum.Enum):
    ALL_OK = 0
    NO_DEFAULTS_PROVIDED = 1
    MORE_THAN_ONE_DEFAULT = 2
    ALLOW_NO_DEFAULTS_IF_ALREADY_EXISTS = 3
    LAST_DEFAULT_REMOVED = 4
    LAST_DEFAULT_REMOVED_BUT_ANOTHER_EXISTS = 5


@pytest.mark.asyncio
class TestExtractors:
    @staticmethod
    def _get_graph_intro_protocol(test_case, space_default_configuration):
        req = make_mocked_request('POST', '/')
        fields = SPACE_CONFIGURATION_FIELDS.copy()

        # if test_case == DefaultCase:
        #     fields = [{'configuration_id': 1, 'max_guests': 30}]
        req['objects'] = fields
        return GraphIntroProtocol(
            request=req, context=GraphQLRequestContext({'req': req})
        )

    @staticmethod
    def _get_rest_intro_protocol(test_case, space_default_configuration):
        def json_():
            fields = SPACE_CONFIGURATION_FIELDS.copy()
            if test_case in (
                DefaultCase.NO_DEFAULTS_PROVIDED,
                DefaultCase.ALLOW_NO_DEFAULTS_IF_ALREADY_EXISTS,
            ):
                fields[0]['is_default'] = False
                fields[1]['is_default'] = False

            if test_case == DefaultCase.MORE_THAN_ONE_DEFAULT:
                fields[0]['is_default'] = True
                fields[1]['is_default'] = True

            if test_case == DefaultCase.LAST_DEFAULT_REMOVED:
                fields[0]['configuration_id'] = space_default_configuration
                fields[0]['is_default'] = False
                fields[1]['is_default'] = False

            if (
                test_case
                == DefaultCase.LAST_DEFAULT_REMOVED_BUT_ANOTHER_EXISTS
            ):
                fields[0]['configuration_id'] = space_default_configuration
                fields[0]['is_default'] = False
                fields[1]['is_default'] = True

            configurations = {'configurations': fields}
            return configurations

        req = make_mocked_request('POST', '/')
        req.json = make_mocked_coro(json_())

        return IntroProtocol(request=req)

    @staticmethod
    async def _get_extracted_space_id_protocol(
        db_protocol_rollback, test_case
    ):
        conn = db_protocol_rollback.connection

        if test_case in (
            DefaultCase.ALLOW_NO_DEFAULTS_IF_ALREADY_EXISTS,
            DefaultCase.LAST_DEFAULT_REMOVED,
            DefaultCase.LAST_DEFAULT_REMOVED_BUT_ANOTHER_EXISTS,
        ):
            space_id = await conn.fetchval(
                """
                select  s.space_id
                from    "space" s
                join    space_configuration sc on s.space_id = sc.space_id
                where   sc.is_default is true
                and     sc.configuration_id not in (1,2)
                order by random()
                limit   1;
                """
            )
        else:
            space_id = await conn.fetchval(
                """
                with _selected_space as (
                    select space_id from "space" order by random() limit 1
                ),
                _deleted_configurations as (
                    delete from space_configuration
                    where space_id = (
                        select space_id from _selected_space
                    )
                )
                select space_id from _selected_space;
                """
            )
        assert space_id
        return ExtractedSpaceIdProtocol(space_id=space_id)

    @pytest.mark.parametrize(
        'extractor_class,protocol_func,test_case,expected_error',
        [
            # All valid with REST
            (
                ExtractedSpaceConfigurationFields_,
                '_get_rest_intro_protocol',
                DefaultCase.ALL_OK,
                not_raises(ValidationError),
            ),
            # All valid with Graph
            (
                ExtractedSpaceConfigurationFields,
                '_get_graph_intro_protocol',
                DefaultCase.ALL_OK,
                not_raises(ValidationError),
            ),
            # No defaults provided
            (
                ExtractedSpaceConfigurationFields_,
                '_get_rest_intro_protocol',
                DefaultCase.NO_DEFAULTS_PROVIDED,
                pytest.raises(ValidationError),
            ),
            # More than one default is provided
            (
                ExtractedSpaceConfigurationFields_,
                '_get_rest_intro_protocol',
                DefaultCase.MORE_THAN_ONE_DEFAULT,
                pytest.raises(ValidationError),
            ),
            # No defaults are allowed if there is one already stored in the DB
            (
                ExtractedSpaceConfigurationFields_,
                '_get_rest_intro_protocol',
                DefaultCase.ALLOW_NO_DEFAULTS_IF_ALREADY_EXISTS,
                not_raises(ValidationError),
            ),
            # The last default is set to False
            (
                ExtractedSpaceConfigurationFields_,
                '_get_rest_intro_protocol',
                DefaultCase.LAST_DEFAULT_REMOVED,
                pytest.raises(ValidationError),
            ),
            # The last default is set to False but there is another configuration being set to default
            (
                ExtractedSpaceConfigurationFields_,
                '_get_rest_intro_protocol',
                DefaultCase.LAST_DEFAULT_REMOVED_BUT_ANOTHER_EXISTS,
                not_raises(ValidationError),
            ),
        ],
    )
    async def test_extracted_space_configuration_fields(
        self,
        db_protocol_rollback,  # conftest fixture
        extractor_class,
        protocol_func,
        test_case,
        expected_error,
    ):
        extracted = extractor_class()

        extracted.input(db_protocol_rollback)
        assert not extracted.is_active()

        extracted_space_id_protocol = (
            await self._get_extracted_space_id_protocol(
                db_protocol_rollback, test_case
            )
        )
        extracted.input(extracted_space_id_protocol)
        assert not extracted.is_active()

        space_id = extracted_space_id_protocol.space_id
        space_default_configuration = None
        if test_case in (
            DefaultCase.LAST_DEFAULT_REMOVED,
            DefaultCase.LAST_DEFAULT_REMOVED_BUT_ANOTHER_EXISTS,
        ):
            conn = db_protocol_rollback.connection
            space_default_configuration = await conn.fetchval(
                """
                select sc.configuration_id
                from space_configuration sc
                where sc.space_id = $1
                and sc.is_default is true
                """,
                space_id,
            )
            assert space_default_configuration

        intro_protocol = getattr(self, protocol_func)(
            test_case, space_default_configuration
        )
        extracted.input(intro_protocol)
        assert extracted.is_active()

        with expected_error:
            result = await extracted.output()
            assert isinstance(
                result, ExtractedSpaceConfigurationFieldsProtocol
            )
            assert result.space_configuration_fields
