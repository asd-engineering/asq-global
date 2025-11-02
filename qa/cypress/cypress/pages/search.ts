import { getElement } from '@/utils/common'
import { baseAsqDetails } from '@/data/settings'
import searchSelectors from '@/selectors/search'
import { mock } from '@/utils/mockExternalRequest'

function getRandomDayNumber() {
  return Math.floor(Math.random() * (28 - 1) + 1)
}

export default {
  clickOnSearchResult: (spaceCardNumber = 0) => {
    cy.waitForAction(() =>
      // click on the second space card, card number is defined in spaceCardNumber variable
      cy
        .get('.search-result-left .space-card')
        .eq(spaceCardNumber)
        .invoke('removeAttr', 'target')
        .click(),
    )
    cy.url().should('include', '/customer/space/')
  },
  resetFilters: () => {
    cy.get('[data-filter="reset"]').click()
    return cy.get('.space-card-info').first().should('be.visible')
  },
  openSearchPage: (
    lat: number = baseAsqDetails.cityBaseLatitude,
    lng: number = baseAsqDetails.cityBaseLongitude,
  ) => {
    mock.sentryRequest()
    cy.waitForAction(() => cy.visit(`/search?lat=${lat}&lng=${lng}`))
  },
  clickContinueSearch: () => {
    cy.get(
      '.section-nearby .section-header .section-header__continue-btn',
    ).click()
  },
  verifySearchPage: () => {
    cy.url().should('to.contain', '/search')
    cy.get('.search-page .search-filter').should('be.visible')
    cy.get('.search-result .space-card').first().should('be.visible')
  },
  verifyFilterResult: (expectedSpaceCardsCount = 1) => {
    cy.get('.search-result-left .result-count')
      .invoke('text')
      .should(
        'to.contain',
        `${expectedSpaceCardsCount} ${
          expectedSpaceCardsCount === 1 ? 'ruimte' : 'ruimtes'
        }`,
      )
    cy.get('.space-card').its('length').should('be.eq', expectedSpaceCardsCount)
  },
  openFilter: (filter: string) => {
    cy.get(`[data-filter="${filter}"]`).click()
  },
  applySeatsFilter: (amount: string) => {
    if (amount === 'min') {
      cy.get('.vue-slider.vue-slider-ltr')
        .invoke('outerWidth')
        .then((width) => {
          const minPosition = (width as number) / 10
          // eslint-disable-next-line cypress/no-force
          cy.get('.vue-slider.vue-slider-ltr').first().click(minPosition, 0, {
            force: true,
          })
        })
    } else if (amount === 'middle') {
      cy.get('.vue-slider.vue-slider-ltr')
        .invoke('outerWidth')
        .then((width) => {
          const middlePosition = (width as number) / 1.5
          // eslint-disable-next-line cypress/no-force
          cy.get('.vue-slider.vue-slider-ltr')
            .first()
            .click(middlePosition, 0, {
              force: true,
            })
        })
    }
  },
  applyFilter: () => {
    // eslint-disable-next-line cypress/no-force
    cy.get('.filter-form button.primary').click({ force: true })
  },
  selectDateOnFilter: () => {
    // Select next month
    cy.get('.in-month .vc-highlights').should('to.exist')
    // eslint-disable-next-line cypress/no-force
    cy.get('.is-right .fa-arrow-right').click({ force: true })
    cy.get('.in-month .vc-highlights').should('not.to.exist')

    // Select random day in the calendar
    // eslint-disable-next-line cypress/no-force
    cy.contains('.vc-weeks .in-month span', getRandomDayNumber()).click({
      force: true,
    })
    // eslint-disable-next-line cypress/no-force
    cy.get('.time-filter-radio__description p').first().click({ force: true })
  },
  selectPriceRange: () => {
    cy.get('.vue-slider-dot').as('slider')
    // Move left slider to the right
    cy.get('@slider')
      .first()
      .within(() => {
        // eslint-disable-next-line cypress/no-force
        cy.get('.custom-dot').trigger('mousedown', { force: true })
        // eslint-disable-next-line cypress/no-force
        cy.get('.custom-dot').trigger('mousemove', {
          which: 1,
          pageX: 150,
          pageY: 0,
          force: true,
        })
        // eslint-disable-next-line cypress/no-force
        cy.get('.custom-dot').trigger('mouseup', { force: true })
      })
  },
  selectFilter: (filterKey: string) => {
    getElement('.demand-list-checkbox__title', filterKey).click({ force: true })
  },
  verifySearchResults: () => {
    cy.get(searchSelectors.spaceCard).should('have.length', 2)
    cy.get(searchSelectors.spaceCardImage).eq(0).should('be.visible')
    cy.get(searchSelectors.spaceCardImage).eq(1).should('be.visible')
    cy.contains(searchSelectors.spaceCardPrice, '26.62').should('be.visible')
    cy.contains(searchSelectors.spaceCardPrice, '33.28').should('be.visible')
    cy.get(searchSelectors.spaceCard).first().should('be.visible')
    cy.get(searchSelectors.spaceCard).last().should('be.visible')
    cy.get(searchSelectors.spaceCardActivities).eq(0).should('be.visible')
    cy.get(searchSelectors.spaceCardActivities).eq(1).should('be.visible')
  },
  clickOnSearchButton: () => {
    cy.get('#searchBtn').click()
  },
  attendeesCounter: (value: string) => {
    cy.get(searchSelectors.attendeesCounter).should('have.text', value)
  },
  guestsPerSpace: (amount: number) => {
    cy.get(searchSelectors.guestsPerSpace)
      .first()
      .invoke('text')
      .then((text) => {
        const match = text.match(/(\d+) - (\d+)/)
        if (match) {
          const [, min, max] = match.map(Number)
          expect(amount).to.be.within(min, max)
        } else {
          throw new Error(`Invalid format: ${text}`)
        }
      })

    cy.get(searchSelectors.guestsPerSpace)
      .last()
      .invoke('text')
      .then((text: string) => {
        const match = text.match(/(\d+) - (\d+)/)
        if (match) {
          const [, min, max] = match.map(Number)
          expect(amount).to.be.within(min, max)
        } else {
          throw new Error(`Invalid format: ${text}`)
        }
      })
  },
  verifyEmptySearch: () => {
    cy.get(searchSelectors.emptySearch).should('be.visible')
  },
  resetIndividualFilter: () => {
    // eslint-disable-next-line cypress/no-force
    cy.get(searchSelectors.resetFilterButton).click({ force: true })
  },
  multipleFiltersIsSelected: (count: number) => {
    cy.get(searchSelectors.filterSelection).should('have.length', count)
  },
  resetAllFilters: () => {
    cy.get(searchSelectors.resetAllFiltersButton).click()
  },
  openMoreFilters: () => {
    cy.get(searchSelectors.moreFiltersBtn).click()
  },
  applyFilterMobView: () => {
    cy.get('.filter-form button.primary').first().click()
  },
  selectMoreFilters: (filterKey: string) => {
    getElement('.search-filter-only-bookings__label', filterKey).click({
      force: true,
    })
  },
  openFeaturesSearchDropDown: (filter: string) => {
    getElement('.filter-accordion__header', filter).click({
      force: true,
    })
  },
  verify2ColumnsFilterList: () => {
    cy.get(searchSelectors.listSearchItems).should('have.length.greaterThan', 0)
    cy.get(searchSelectors.filtersColumnPresentation).should('exist')
  },
  postPayFilterAvailability: () => {
    cy.get(searchSelectors.postPayFilter)
      .should('not.be.disabled')
      .should('be.visible')
  },
}
