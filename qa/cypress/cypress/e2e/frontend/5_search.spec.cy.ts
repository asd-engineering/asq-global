import searchPage from '@/pages/search'
import venueBody from '@/data/venueBody'
import { vendorProfileData, ProfileType } from '@/data/base'
import { mock } from '@/utils/mockExternalRequest'
import addTwoSpaces from '@/utils/createTwoSpacesForSearch'
import { startFresh } from '@/utils/common'

const vendor: ProfileType = vendorProfileData()

describe('Search page', () => {
  before(() => {
    // We stub this response so our IP does not get blacklisted at geoplugin.net
    mock.searchResponse()
    mock.searchResponse('graphqlAmsterdam', '52.3672', '4.918')
    mock.searchResponseAmsterdamCentraal()

    startFresh()
    addTwoSpaces(vendor, false, true)
    cy.clearLocalStorage()
  })

  beforeEach(() => {
    searchPage.openSearchPage()
    searchPage.resetFilters()
  })

  it('verify user can open a search page and see space cards and pagination', () => {
    searchPage.verifySearchResults()
  })

  it('verify user can see search filters', () => {
    const availableFilterButtons = [
      'datetime',
      'attendees',
      'price',
      'facilities',
      'features',
      'directBooking',
      'socialVenue',
      'moreFilters',
    ]
    const disabledFilterButtons = ['postPaymentBooking', 'favoriteLocations']

    availableFilterButtons.forEach((filterButton) =>
      cy
        .get(`[data-filter="${filterButton}"] button`)
        .should('not.be.disabled')
        .should('exist'),
    )
    disabledFilterButtons.forEach((filterButton) =>
      cy
        .get(`[data-filter="${filterButton}"] button`)
        .should('be.disabled')
        .should('exist'),
    )
    cy.get(`[data-filter="reset"]`).should('not.be.disabled').should('exist')
  })

  it('verify user can filter by date', () => {
    searchPage.openFilter('datetime')
    searchPage.selectDateOnFilter()
    searchPage.applyFilter()
    searchPage.verifyFilterResult(1)
  })

  it('verify user can filter by attendees number', () => {
    searchPage.openFilter('attendees')
    searchPage.applySeatsFilter('middle')
    searchPage.applyFilter()
    searchPage.verifyFilterResult(1)
  })

  it('verify user can reset filter by attendees number', () => {
    searchPage.openFilter('attendees')
    searchPage.resetIndividualFilter()
    searchPage.verifyFilterResult(2)
  })

  it('verify user can filter by attendees number (2 seats filter)', () => {
    searchPage.openFilter('attendees')
    searchPage.applySeatsFilter('min')
    searchPage.applyFilter()
    searchPage.verifyFilterResult(1)
  })

  it('verify user can filter by price', () => {
    searchPage.openFilter('price')
    searchPage.selectPriceRange()
    searchPage.applyFilter()
    searchPage.verifyFilterResult(1)
  })

  it('verify user can reset filter by price', () => {
    searchPage.openFilter('price')
    searchPage.resetIndividualFilter()
    searchPage.verifyFilterResult(2)
  })

  it('verify user can filter by services', () => {
    searchPage.openFilter('facilities')
    searchPage.selectFilter('filter.facility.lunch.title')
    searchPage.verify2ColumnsFilterList()
    searchPage.applyFilter()
    searchPage.verifyFilterResult(1)
  })

  it('verify user can filter by features', () => {
    searchPage.openFilter('features')
    searchPage.selectFilter('filter.feature.bar_cafe.title')
    searchPage.verify2ColumnsFilterList()
    searchPage.applyFilter()
    searchPage.verifyFilterResult(1)
  })

  it('verify user can filter by direct booking', () => {
    searchPage.openFilter('directBooking')
    searchPage.verifyFilterResult(1)
  })

  it('verify user can filter by social venue', () => {
    searchPage.openFilter('socialVenue')
    searchPage.verifyFilterResult(1)
  })

  it('verify user can filter by configuration', () => {
    searchPage.openFilter('moreFilters')
    searchPage.selectFilter('filter.configurations.block.title')
    searchPage.applyFilter()
    searchPage.verifyFilterResult(1)
  })

  it('verify user can filter by multiple parameters', () => {
    searchPage.openFilter('price')
    searchPage.selectPriceRange()
    searchPage.applyFilter()
    searchPage.openFilter('facilities')
    searchPage.selectFilter('filter.facility.lunch.title')
    searchPage.applyFilter()
    searchPage.openFilter('moreFilters')
    searchPage.selectFilter('filter.configurations.circle.title')
    searchPage.applyFilter()
    searchPage.multipleFiltersIsSelected(3)
  })

  it('verify user can reset all selected filters', () => {
    searchPage.resetAllFilters()
    searchPage.multipleFiltersIsSelected(0)
    searchPage.verifyFilterResult(2)
  })

  it('verify user can search by venue name', () => {
    const shortVenueName = venueBody.venue_name.split(' ').slice(0, 2).join(' ')

    cy.get('.search-input input').clear()
    cy.get('.search-input input').type(shortVenueName)
    cy.get('.search-input input').type('{enter}')
    searchPage.verifyFilterResult(2)
  })

  it('verify user can search by space name', () => {
    cy.get('.search-input input').clear()
    cy.get('.search-input input').type('manual')
    cy.get('.search-input input').type('{enter}')
    searchPage.verifyFilterResult(1)
    cy.url().should('contain', 'manual')
  })

  it('verify user can search by city name', () => {
    cy.get('.search-input input').clear()
    cy.get('.search-input input').type('Amsterdam')
    cy.get('.search-input input').type('{enter}')
    searchPage.verifyFilterResult(2)
    cy.url().should('contain', 'Amsterdam')
  })

  it('verify user can search by region name', () => {
    cy.get('.search-input input').clear()
    cy.get('.search-input input').type('Noord-Holland')
    cy.get('.search-input input').type('{enter}')
    searchPage.verifyFilterResult(2)
    cy.url().should('contain', 'Noord-Holland')
  })

  it('verify user can continue search from a space page', () => {
    searchPage.clickOnSearchResult(0)
    searchPage.clickContinueSearch()
    searchPage.verifySearchPage()
  })
})
