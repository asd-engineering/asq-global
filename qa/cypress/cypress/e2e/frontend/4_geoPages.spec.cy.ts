import cityFilterSelectors from '@/selectors/cityFilter'
import { clickElement, startFresh } from '@/utils/common'

let selectedRegionName: string
let regionCityName: string

const clickLinkWithTargetBlank = (selector: string): void => {
  cy.waitForAction(() =>
    cy
      .get(selector)
      .should('be.visible')
      .first()
      .invoke('removeAttr', 'target')
      .click(),
  )
}
const verifyMetaTags = () => {
  const tags = [
    'head meta[property="og:title"]',
    'head meta[property="og:description"]',
    'head meta[property="og:image"]',
    'head meta[property="og:type"]',
    'head meta[property="twitter:card"]',
    'head meta[property="og:site_name"]',
    'head meta[property="og:locale"]',
  ]

  tags.forEach((tag) => {
    cy.document()
      .get(tag)
      .should('have.attr', 'content')
      .then((content) => expect(content).to.not.be.empty)
  })
}

describe('Region and city pages', () => {
  before(() => {
    startFresh(true)
  })

  it('verify user can view locations page and use pagination buttons', () => {
    cy.visit('locations')
    cy.get('.regions__list').should('be.visible')
    cy.get('.cities-block .list-container').should('be.visible')
    cy.get('.city-card').should('have.length', 24)
    cy.get('.page-pagination').should('be.visible')
    cy.get('[data-gtm="pagination_next_page_button"]').click()
    cy.url().should('include', 'locations?page=2')
    cy.get('[data-gtm="pagination_prev_page_button"]').click()
    cy.url().should('include', 'locations')
    cy.get('.page-pagination__pages > :nth-child(2)').click()
    cy.url().should('include', 'locations?page=2')
    cy.get('.page-pagination__pages > :nth-child(1)').click()
    cy.get('.regions-accordion__description')
      .should('be.visible')
      .should('not.be.empty')
    cy.document()
      .get('head meta[property="og:url"]')
      .should('have.attr', 'content')
      .then((content) => {
        expect(content).to.contain('/locations')
      })
  })

  it('verify user can select a region and go to the city page', () => {
    cy.visit('locations')
    cy.waitForAction(() => cy.get('.regions__list-item').first().click())
    cy.get('.breadcrumbs__link')
      .eq(2)
      .invoke('text')
      .then((text: string) => {
        selectedRegionName = text.trim()
      })
    cy.get('.city-card__content-name')
      .first()
      .invoke('text')
      .then((text: string) => {
        regionCityName = text.trim()
      })
    verifyMetaTags()
    clickLinkWithTargetBlank('.city-card')
    cy.get('h1').should('be.visible')
    cy.get('.spaces-list').should('be.visible')
    cy.get('.city-page__description')
      .should('be.visible')
      .should('not.be.empty')
    verifyMetaTags()
  })

  it('verify breadcrumbs structure fits the pattern', () => {
    // Home → Locations → <region name> → <city name>
    cy.get('.breadcrumbs')
      .should('be.visible')
      .within(() => {
        cy.get('li').should('have.length', 4)
        cy.get('li.breadcrumbs-list')
          .invoke('text')
          .should('include', selectedRegionName.toLowerCase())
        cy.get('li.breadcrumbs-list')
          .invoke('text')
          .should('include', regionCityName.toLowerCase())
      })
  })

  it('verify user can click sorting button and see sorting options', () => {
    clickElement('button span', 'filter.sorting.button_name')
    cy.get('.filter-popover__more').should('be.visible')
    clickElement('.filter-footer-control button', 'common.close')
  })

  it('verify user can click search button on the city page', () => {
    clickElement('span', 'common.search_with_filters')
    cy.url().should('contain', '/search')
    cy.go('back')
  })

  it('verify user can click map button on the city page', () => {
    clickElement('span', 'common.show_on_map')
    cy.get('.modal-popup.show-on-map-popup').should('be.visible')
    cy.get('.vue-map-container').should('be.visible')
    cy.get('button.close').click()
  })

  it('verify user can see space cards with required content', () => {
    // with prices
    cy.get(`${cityFilterSelectors.spaceCard}-info__price`).should('be.visible')
    // with guests range
    cy.get(`${cityFilterSelectors.spaceCard}-info__guests`)
      .should('be.visible')
      .should('not.be.empty')
  })

  it('verify user can select another region and go to another city page', () => {
    cy.visit('locations')
    cy.get('.regions__list-item').eq(1).click()
    cy.get('.cities-block .list-container').should('be.visible')
    cy.get('.city-card__content-name')
      .first()
      .invoke('text')
      .should('not.contain', regionCityName)
    clickLinkWithTargetBlank('.city-card')
  })

  it('should verify the city page is opened for the correct city', () => {
    cy.get('.breadcrumbs-list')
      .last()
      .invoke('text')
      .then((text) => {
        cy.wrap(text.trim().toLowerCase()).as('cityName')
      })
    cy.get('@cityName').then((cityName: string) => {
      cy.url().should('include', cityName)
    })
    cy.get('.search-filter__option').should('be.visible')
    cy.get('.spaces-list').should('be.visible')
    clickLinkWithTargetBlank('.space-card-images')
    cy.url().should('contain', '/customer/space/')
    cy.go('back', { timeout: 5000 })
    cy.get('.ui-loader').should('not.exist')
    clickElement('button span', 'filter.sorting.button_name')
    cy.get('.filter-popover__more').should('be.visible')
  })
})
