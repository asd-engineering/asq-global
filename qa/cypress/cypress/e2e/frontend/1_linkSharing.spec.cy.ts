import { vendorProfileData } from '@/data/base'
import createVenueWithSpaceAndActivate from '@/utils/steps/createVenueWithSpaceAndActivate'
import spaceBody from '@/data/spaceBody'
import search from '@/pages/search'
import bookingPage from '@/pages/booking'
import spaces from '@/pages/spaces'
import bookingSelectors from '@/selectors/booking'
import homePage from '@/pages/home'
import { clickElement, startFresh } from '@/utils/common'
import globalActions from '@/pages/global'

let totalPrice: string
let spacePageUrlWithQueryParams: string

describe('Space link sharing', () => {
  before(() => {
    cy.clearLocalStorage()
    startFresh()
    createVenueWithSpaceAndActivate(
      vendorProfileData(),
      'default',
      spaceBody,
      true,
      true,
    )
    homePage.openHomePage()
    search.clickOnSearchButton()
    search.clickOnSearchResult(0)
  })

  beforeEach(() => {
    cy.restoreLocalStorage()
  })

  afterEach(() => {
    cy.saveLocalStorage()
  })

  it('verify user can set the booking parameters', () => {
    Array.from({ length: 3 }).forEach(() => {
      cy.get('.calendar-controls > :nth-child(3)').click()
    })
    spaces.pickerDayOption(2, '12:00', '16:00')
    bookingPage.addAmountOfAttendees('2')
  })

  it('verify user can select all available services', () => {
    cy.get(
      '#service-10 > .content > .content-right > .increment-input > .ui-button',
    ).click()
    Array.from({ length: 3 }).forEach(() => {
      cy.get('.fa-circle-plus').eq(1).click()
    })
    cy.get(
      '#service-19 > .content > .content-right > .increment-input > .ui-button',
    ).click()
    cy.get('.list-item__content > .ui-button').click()
  })

  it('save booking summary price', () => {
    cy.get(bookingSelectors.totalPriceField)
      .invoke('text')
      .then((text) => {
        totalPrice = text.trim()
      })
  })

  it('verify user can use booking sharing', () => {
    clickElement('span', 'space.side_actions.share_booking_button_text')
    globalActions.toastShouldBeVisible()
    cy.url().then((url: string) => {
      spacePageUrlWithQueryParams = url
    })
  })

  it('verify user can open shared booking link and see pre-defined booking settings', () => {
    cy.visit(spacePageUrlWithQueryParams)
    cy.wait(2000) // eslint-disable-line cypress/no-unnecessary-waiting
    cy.get(bookingSelectors.totalPriceField)
      .invoke('text')
      .then((text) => {
        expect(text).to.equal(totalPrice)
      })
  })

  it('verify selected services buttons state', () => {
    cy.i18n('customer.space.additional_facilities.added').then((text) => {
      cy.get(bookingSelectors.buttonSelectedState, { timeout: 5000 })
        .should('have.length', 2)
        .should('to.contain', text)
    })
  })
})
