import {
  customerProfileData,
  ProfileType,
  vendorProfileData,
} from '@/data/base'
import search from '@/pages/search'
import createVenueWithSpaceAndActivate from '@/utils/steps/createVenueWithSpaceAndActivate'
import spaceBody from '@/data/spaceBody'
import spaces from '@/pages/spaces'
import { loginExistingUser, loginUser, logOutUser } from '@/chains/login'
import settingsPage from '@/pages/Settings'
import booking from '@/pages/booking'
import venueDetails from '@/pages/venueDetails'
import homePage from '@/pages/home'
import {
  clickElement,
  shouldBeVisible,
  shouldContain,
  startFresh,
} from '@/utils/common'
import mainPageSelectors from '@/selectors/mainPage'
import bookingSelectors from '@/selectors/booking'

const customer: ProfileType = customerProfileData()
const vendor: ProfileType = vendorProfileData()
let spaceUrl: string

describe('Space page', () => {
  before(() => {
    cy.clearLocalStorage()
    startFresh()
    createVenueWithSpaceAndActivate(vendor, 'default', spaceBody, true, true)
    logOutUser()
  })

  beforeEach(() => {
    cy.restoreLocalStorage()
  })

  afterEach(() => {
    cy.saveLocalStorage()
  })

  it('verify users can open space page and see main functionality', () => {
    search.openSearchPage()
    search.clickOnSearchResult(0)
    cy.url().then((url: string) => {
      spaceUrl = url
    })

    cy.get('.section-hero').should('be.visible')
    cy.get('.ui-calendar').should('be.visible')
    cy.get('.coupon').should('be.visible')
    cy.get('.booking-preview-wrapper').should('be.visible')
    shouldBeVisible('span', 'customer.venue.details.contact_person')
    shouldBeVisible('span', 'space.visit_request.button_label')
    shouldBeVisible('span', 'customer.space.nearby.continue_search')
    shouldBeVisible('span', 'common.show_on_map')
    cy.get('.rules-body').should('be.visible').should('not.be.empty')
    cy.get('.title-block')
      .should('be.visible')
      .within(() => {
        cy.get('h2').should('exist')
        cy.get('p').should('exist')
      })
    cy.get('.page_faq').should('be.visible')
  })

  it('verify user can share space page', () => {
    spaces.clickShareButton()
    settingsPage.verifyPublicShareModal()
  })

  it('Verify vendors can not click book now button but guests can', () => {
    loginUser(customer)
    search.openSearchPage()
    search.clickOnSearchResult(0)
    booking.checkHasBookNowButtonDisabled(false)

    // Switch role
    homePage.openMenu()
    clickElement(mainPageSelectors.menuContent, 'profile.side_menu.account')
    shouldContain('.account-modal__toggle', 'common.vendor')
    clickElement('.ui-toggle-option', 'common.vendor')
    cy.get('.toast-message').should('be.visible')
    search.openSearchPage()
    search.clickOnSearchResult(0)
    booking.checkHasBookNowButtonDisabled(true)
  })
})

describe('Inactive space page', () => {
  before(() => {
    loginExistingUser(vendor.email)
    spaces.selectSpacesTab()
    cy.get('.space-list-item').click()
    settingsPage.clickAction('deactivate')
    settingsPage.confirmAction()
    settingsPage.verifyDeactivated()
    logOutUser()
  })

  it('verify users can visit inactive spaces by direct link', () => {
    cy.waitForAction(() => cy.visit(spaceUrl))
    shouldBeVisible('p', 'space.space_page.not_active')
    cy.get(bookingSelectors.bookNowBtn).should('be.disabled') // Book now button
    cy.get('.section-hero__btn-button').should('be.disabled') // Add to favorite button
    clickElement('span', 'customer.space.nearby.venue_page')
    venueDetails.verifyVenueDisabledText()
    cy.get('.section-hero__btn-button').should('be.disabled') // Share venue page button
  })
})
