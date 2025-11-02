"""
backend.tests.test_flows
"""

from dataclasses import dataclass
from typing import Any

import pytest

from backend.apps.database.stores.db_connector import DBConnector
from backend.apps.database.stores.protocols import DBConnectedProtocol
from backend.apps.database.stores.setup_pool import setup_pool
from backend.reflow import Flowable
from backend.reflow import Reflow
from backend.reflowmode.protocol_relations import ProtocolRelations
from backend.tests.conftest import PG_URL_TEST
from backend.utils import exceptions


_request_ = {'_step_id': 10}


@dataclass
class SetupTestStoreProtocol:
    succes: bool


@dataclass
class IntroProtocol:
    request: {}
    nogo: bool = True


@dataclass
class ExtractedStepIdProtocol:
    step_id: Any


@dataclass
class ValidStepIdProtocol:
    test: Any


@dataclass
class StoreStepDataProtocol:
    is_ready: bool
    response: dict


class SetupTestStore(Flowable):
    """
    DBConnectedProtocol -> ( SetupTestStore ) -> SetupTestStoreProtocol
    """

    # Inputs
    _db_connected: DBConnectedProtocol

    async def output(self) -> SetupTestStoreProtocol:
        # setup db
        return SetupTestStoreProtocol(success=True)


class ExtractedStepId(Flowable):
    """
    IntroProtocol -> (
        ExtractedStepId
    ) -> ExtractedStepIdProtocol
    """

    # Inputs
    _intro: IntroProtocol

    async def output(self) -> ExtractedStepIdProtocol:
        """
        Producing strongly typed output for other step-components
        """
        return ExtractedStepIdProtocol(step_id=1000)


class ValidStepId(Flowable):
    """
    ExtractedStepIdProtocol -> ( ValidStepId ) -> ValidStepIdProtocol
    """

    # Inputs
    _extracted_step_id: ExtractedStepIdProtocol

    async def output(self) -> ValidStepIdProtocol:
        return ValidStepIdProtocol(test=self._extracted_step_id.step_id)


class StoreStepData(Flowable):
    """
    SetupTestStoreProtocol |
    ValidStepIdProtocol |
    DBConnectedProtocol -> ( StoreStepData ) -> StoreStepDataProtocol
    """

    # Inputs
    _setup_test_store: SetupTestStoreProtocol
    _valid_step_id: ValidStepIdProtocol
    _db_connected: DBConnectedProtocol

    async def output(self) -> StoreStepDataProtocol:
        return StoreStepDataProtocol(is_ready=True, response=_request_)


class View:
    async def step_kick_off(self, request, flow):
        intro = IntroProtocol(request)
        outro = await self._step_construction(flow).resolved(intro)

        if outro.is_ready and outro.response is not None:
            return outro.response

        # Otherwise
        raise exceptions.ProcessingError(
            error_type=exceptions.ErrorTypes.SYSTEM,
            entity='outro',
            error_text='Outro is not completed',
        )

    def _step_construction(self, flow) -> Reflow:
        """
        Constructing sequence of step-components
        """
        return flow()


class FlowInput(Flowable):
    # Inputs
    _intro: IntroProtocol
    _extracted_step_id: ExtractedStepIdProtocol

    async def output(self):
        return [self._extracted_step_id.step_id, self._intro.request]


@pytest.mark.asyncio
class TestFlowController:
    async def test_flow_input(self):
        request = {'response': [1, 2, 3]}
        step_id = 10

        flow_input = FlowInput()
        intro = IntroProtocol(request)
        extracted_step_id = ExtractedStepIdProtocol(step_id)

        flow_input.input(intro)
        assert not flow_input.is_active()

        flow_input.input(extracted_step_id)
        assert flow_input.is_active()
        result = await flow_input.output()

        assert result[0] == step_id
        assert result[1] == request

    async def _test_simple_flow(self):
        v = View()

        pool = await setup_pool(connection_dns=PG_URL_TEST)

        def _flow():
            return (
                Reflow()
                .with_components(
                    {
                        'db_connected': DBConnector(connection=pool),
                        'extracted_step_id': ExtractedStepId(),
                        'valid_step_id': ValidStepId(),
                        'setup_test_store': SetupTestStore(),
                        'store_step_data': StoreStepData(),
                    }
                )
                .with_relations(
                    {
                        'store_step_data': [
                            {
                                'setup_test_store': 'db_connected',
                                'valid_step_id': 'extracted_step_id',
                            },
                            'db_connected',
                        ]
                    }
                )
            )

        await v.step_kick_off(_request_, _flow)


@pytest.mark.asyncio
class TestProtocolRelations:
    async def test_result_as_tree(self):
        protocol_spec = {
            'Extractor': ['Intro'],
            'Query': [],
            'DBConnected': [],
            'Store': ['DBConnected', 'Query', 'Validator'],
            'Signal': ['Store'],
            'Validator': ['Extractor'],
        }

        result = ProtocolRelations(protocol_spec).as_tree()

        # Expected:
        # {
        #     'Signal': [
        #         {
        #             'Store': [
        #                 'DBConnected',
        #                 'Query',
        #                 {'Validator': ['Extractor']}
        #             ]
        #         }
        #     ]
        # }

        assert isinstance(result, dict)
        assert set(result) == {'Signal'}

        signal_relations = result['Signal']
        assert isinstance(signal_relations, list)
        assert len(signal_relations) == 1
        assert isinstance(signal_relations[0], dict)
        assert set(signal_relations[0]) == {'Store'}

        store_relations = signal_relations[0]['Store']
        assert isinstance(store_relations, list)
        assert len(store_relations) == 3
        assert 'DBConnected' in store_relations
        assert 'Query' in store_relations
        assert {'Validator': ['Extractor']} in store_relations
