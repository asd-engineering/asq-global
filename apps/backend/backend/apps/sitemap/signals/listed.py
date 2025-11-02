"""
backend.apps.sitemap.signals.listed
"""

import http

from aiohttp import web
from lxml import etree  # nosec

from backend.apps.base.protocols import OutroProtocol
from backend.apps.sitemap.stores.protocols import (
    LocationLinksProtocol,
    SeoEntityLinksProtocol,
    StoriesProtocol,
    StaticPagesProtocol,
)
from backend.reflow import Flowable


class Listed(Flowable):
    """
    LocationLinksProtocol |
    SeoEntityLinksProtocol |
    StoriesProtocol |
    StaticPagesProtocol -> ( Listed ) -> OutroProtocol
    """

    STATUS_CODE = http.HTTPStatus.OK

    # Inputs
    _location_links: LocationLinksProtocol
    _seo_entity_links: SeoEntityLinksProtocol
    _static_page_link: StaticPagesProtocol
    _story_link: StoriesProtocol

    async def output(self) -> OutroProtocol:
        """
        Producing strongly typed output for other step-components
        """

        location_records = self._location_links.records
        seo_entity_records = self._seo_entity_links.records
        storyblok_stories = self._story_link.records
        static_pages = self._static_page_link.records

        records = (
            static_pages
            + location_records
            + seo_entity_records
            + storyblok_stories
        )

        nsmap = {
            None: 'https://www.sitemaps.org/schemas/sitemap/0.9',
            'xhtml': 'http://www.w3.org/1999/xhtml',
        }

        etree.register_namespace('xhtml', 'http://www.w3.org/1999/xhtml')
        root = etree.Element(
            'urlset',
            nsmap=nsmap,
        )
        for record in records:
            url_element = etree.SubElement(root, 'url')
            etree.SubElement(url_element, 'loc').text = record.link
            xhtml_sub_element_attributes = {
                'rel': 'alternate',
                'hreflang': record.hreflang,
                'href': record.link,
            }
            etree.SubElement(
                url_element,
                etree.QName('http://www.w3.org/1999/xhtml', 'link'),
                attrib=xhtml_sub_element_attributes,
            )
            etree.SubElement(
                url_element, 'lastmod'
            ).text = f'{record.last_modified:%Y-%m-%d}'
        body = etree.tostring(
            root,
            xml_declaration=True,
            encoding='utf8',
            method='xml',
            pretty_print=True,
        )

        response = web.Response(
            body=body,
            content_type='text/xhtml+xml',
            status=self.STATUS_CODE,
        )

        return OutroProtocol(response=response, is_ready=True)
