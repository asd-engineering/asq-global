import { customerProfileData, vendorProfileData } from '@/data/base'
import { loginUser, loginExistingUser } from '@/chains/login'
import homePage from '@/pages/home'
import { clickElement, shouldContain } from '@/utils/common'
import spaceBody from '@/data/spaceBody'
import createVenueWithSpaceAndActivate from '@/utils/steps/createVenueWithSpaceAndActivate'
import search from '@/pages/search'
import spaces from '@/pages/spaces'
import bookingPage from '@/pages/booking'
import addTwoSpaces from '@/utils/createTwoSpacesForSearch'
import { ToDo } from '@/global'

const customer: ToDo = customerProfileData()
const vendor: ToDo = vendorProfileData()

describe('Mobile view', () => {
  before(() => {
    loginUser(customer)
  })

  it('Notifications button must be present', () => {
    cy.viewport('iphone-x')
    homePage.openHomePage()
    cy.get('.burger-button').click()
    shouldContain('.menu-body', 'header.link_label_notifications')
  })
})

describe('Booking flow verification on Mobile view', () => {
  before(() => {
    createVenueWithSpaceAndActivate(vendor, 'default', spaceBody, true, true)
    loginUser(customer)
  })
  beforeEach(() => {
    cy.viewport('iphone-x')
  })

  it('should be able go to search and select space', () => {
    homePage.openHomePage()
    search.openSearchPage()
    search.clickOnSearchResult(0)
  })

  it('verify that graphic calendar is not presented', () => {
    spaces.graphicCalendarNotPresented()
  })

  it('verify disabled days are not available to be selected', () => {
    spaces.previousWeekBtn()
    spaces.previousDaysDisabled()
  })

  it('should be able to change week', () => {
    spaces.nextWeekBtn()
    spaces.nextWeekBtn()
  })

  it('should be able to select booking day', () => {
    spaces.pickerDayOption(2, '12:00', '16:00')
  })

  it('should be able to set amount of attendees', () => {
    bookingPage.addAmountOfAttendees('2')
  })

  it('should be able to go to the booking summary', () => {
    clickElement('.ui-button.primary.small', 'booking_summary.collapse.heading')
    spaces.bookingNowBtn()
  })

  it('should be able to fill booking details', () => {
    bookingPage.enterMeetingInfo()
  })

  it('should be able to finish booking creation', () => {
    bookingPage.clickContinueOnMeetingInfo()
    bookingPage.payBooking(1)
  })
})

describe('Login as vendor and verify booking successfully created', () => {
  it('should be able to view created booking', () => {
    homePage.openHomePage()
    loginExistingUser(vendor.email)
    bookingPage.openBookings()
    cy.i18n('booking_summary.status.type.paid').then((text) => {
      bookingPage.verifyBookingTab(text, '12:00 - 16:00')
    })
  })
})

describe('Verify SEARCH functionality', () => {
  describe('Create two spaces and user', () => {
    it('add two spaces', () => {
      addTwoSpaces(vendor, true, false, 'default')
    })

    it('login user ', () => {
      loginUser(customer)
    })
  })
  describe('Search filters should be visible', () => {
    beforeEach(() => {
      cy.viewport('iphone-x')
    })

    afterEach(() => {
      search.openSearchPage()
      search.resetFilters()
    })

    it('should see the search results', () => {
      search.openSearchPage()
      search.verifySearchResults()
    })
    it('should have all filters available and usable', () => {
      const availableFilterButtons: string[] = [
        'datetime',
        'attendees',
        'price',
        'facilities',
        'moreFilters',
      ]
      availableFilterButtons.forEach((filterButton) =>
        // eslint-disable-next-line cypress/unsafe-to-chain-command
        cy
          .get(`[data-filter="${filterButton}"] button`)
          .scrollIntoView()
          .should('not.be.disabled')
          .should('be.visible'),
      )
      // eslint-disable-next-line cypress/unsafe-to-chain-command
      cy.get(`[data-filter="reset"]`)
        .scrollIntoView()
        .should('not.be.disabled')
        .should('be.visible')
    })
  })
  describe('Verify user is able to use filters', () => {
    beforeEach(() => {
      cy.viewport('iphone-x')
    })

    it('should be able to use date filter', () => {
      search.openFilter('datetime')
      search.selectDateOnFilter()
      search.applyFilter()
      search.verifyFilterResult(1)
      search.resetFilters()
    })

    it('should be able to use seats filter (middle value)', () => {
      search.openFilter('attendees')
      search.applySeatsFilter('middle')
      search.applyFilter()
      search.verifyFilterResult(1)
      search.resetFilters()
    })

    it('should be able to reset seats filter', () => {
      search.openFilter('attendees')
      search.resetIndividualFilter()
      search.verifyFilterResult(2)
      search.resetFilters()
    })
  })
  describe('Check "More filters" functionality', () => {
    beforeEach(() => {
      cy.viewport('iphone-x')
    })

    it('should be able to use more filters', () => {
      search.openMoreFilters()
    })

    it('should be able to use price filter', () => {
      search.selectPriceRange()
      search.applyFilterMobView()
      search.verifyFilterResult(1)
      search.resetFilters()
    })

    it('should be able to use direct booking filter', () => {
      search.openMoreFilters()
      search.selectMoreFilters('filter.direct.title')
      search.applyFilterMobView()
      search.verifyFilterResult(1)
      search.resetFilters()
    })

    it('should be able use features filter', () => {
      search.openMoreFilters()
      search.openFeaturesSearchDropDown('filter.label_features')
      search.selectFilter('filter.feature.catering.title')
      search.applyFilterMobView()
      search.verifyFilterResult(1)
      search.resetFilters()
    })
  })
})
