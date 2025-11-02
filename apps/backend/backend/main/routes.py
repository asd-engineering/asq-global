"""
backend.main.routes
"""

from aiohttp import web

from backend.apps.account.views import AccountViewSet
from backend.apps.admin.views import AdminViewSet
from backend.apps.base.resources.healthcheck import HealthCheck
from backend.apps.base.views import GeneralViewSet
from backend.apps.booking.views import BookingViewSet
from backend.apps.calendar.views import CalendarViewSet
from backend.apps.category.views import CategoryViewSet
from backend.apps.cms.views import CMSViewSet
from backend.apps.coc.views import CoCViewSet
from backend.apps.configuration.views import ConfigurationViewSet
from backend.apps.event.views import EventViewSet
from backend.apps.feature.views import FeatureViewSet
from backend.apps.geo.views import GeoViewSet
from backend.apps.image.views import ImageViewSet
from backend.apps.label.views import LabelViewSet
from backend.apps.organisation.views import OrganisationViewSet
from backend.apps.payment.views import PaymentViewSet
from backend.apps.search.views import SearchViewSet
from backend.apps.sitemap.views import SitemapViewSet
from backend.apps.slug.views import SlugViewSet
from backend.apps.space.views import SpaceViewSet
from backend.apps.space_configuration.views import SpaceConfigurationViewSet
from backend.apps.space_feature.views import SpaceFeatureViewSet
from backend.apps.space_service.views import SpaceServiceViewSet
from backend.apps.system_service.views import SystemServiceViewSet
from backend.apps.venue.views import VenueViewSet
from backend.apps.venue_feature.views import VenueFeatureViewSet
from backend.apps.venue_service.views import VenueServiceViewSet
from backend.apps.qc.views import qa_routes
from backend.utils.websocket import WebsocketView

CLASS_BASED_VIEWS = (
    AccountViewSet,
    AdminViewSet,
    CoCViewSet,
    CategoryViewSet,
    ConfigurationViewSet,
    EventViewSet,
    FeatureViewSet,
    GeoViewSet,
    ImageViewSet,
    LabelViewSet,
    OrganisationViewSet,
    PaymentViewSet,
    SpaceViewSet,
    SpaceConfigurationViewSet,
    SystemServiceViewSet,
    VenueViewSet,
    VenueFeatureViewSet,
    VenueServiceViewSet,
    SlugViewSet,
    SpaceFeatureViewSet,
    SpaceServiceViewSet,
    BookingViewSet,
    SitemapViewSet,
    CalendarViewSet,
    SearchViewSet,
    CMSViewSet,
)


def setup_routes(app):
    """
    Setup routes for the application
    """

    websocket = WebsocketView()
    app.add_routes([web.get('/ws/{id}/', websocket.websocket_handler)])

    if app['settings'].TEST_MODE:
        # NOTE: These route(s) should never reach PRODUCTION!!!
        app.router.add_routes(qa_routes)

    app.router.add_route(
        'GET',
        '',
        GeneralViewSet.as_view(HealthCheck.health_check),
    )

    for class_based_view in CLASS_BASED_VIEWS:
        views = [
            cbv_method
            for cbv_classes in class_based_view.__mro__
            for cbv_method in cbv_classes.__dict__.values()
            if hasattr(cbv_method, 'method')
        ]

        for view in views:
            handler = class_based_view.as_view(view)
            app.router.add_route(
                view.method.upper(),
                f'/api/{class_based_view.prefix_api_path}{view.path}',
                handler,
            )

            if view.method.upper() == 'GET':
                # add additional HEAD route
                app.router.add_route(
                    'HEAD',
                    f'/api/{class_based_view.prefix_api_path}{view.path}',
                    handler,
                )
