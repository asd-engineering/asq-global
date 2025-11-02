import { customerProfileData, vendorProfileData } from '@/data/base'
import search from '@/pages/search'
import spaces from '@/pages/spaces'
import { loginUser, logOutUser } from '@/chains/login'
import settingsPage from '@/pages/Settings'
import spaceBody from '@/data/spaceBody'
import createVenueWithSpaceAndActivate from '@/utils/steps/createVenueWithSpaceAndActivate'
import { clickElement, startFresh } from '@/utils/common'

const customer = customerProfileData()
const vendor = vendorProfileData()
let venueUrl: string

describe('Venue page', () => {
  before(() => {
    startFresh()
    createVenueWithSpaceAndActivate(vendor, 'default', spaceBody, true, true)
    loginUser(customer)
    cy.saveLocalStorage()
  })

  beforeEach(() => {
    cy.restoreLocalStorage()
  })

  it('verify user can open space page and navigate to venue page from there', () => {
    search.openSearchPage()
    search.clickOnSearchResult(0)
    cy.waitForAction(() =>
      clickElement('span', 'customer.space.nearby.venue_page'),
    )
    cy.url()
      .should('include', '/venue/')
      .then((url: string) => {
        venueUrl = url
      })
  })

  it('verify user can see basic page content', () => {
    cy.get('.rules-body').should('be.visible').should('not.be.empty')
    cy.get('.contact-person').should('be.visible')
    cy.get('.show-on-map').should('be.visible')

    spaces.clickShareButton()
    settingsPage.verifyPublicShareModal()
  })
})

describe('Venue tags', () => {
  before(() => {
    cy.clearLocalStorage()
    cy.makeAdmin()
    cy.loginAsAdmin()
    cy.saveLocalStorage()
  })

  beforeEach(() => {
    cy.restoreLocalStorage()
  })

  it('verify venue tags are not seen initially', () => {
    cy.waitForAction(() => cy.visit(venueUrl))
    cy.get('.tags-list').should('not.exist')
    cy.scrollTo('bottom', { duration: 500 })
    cy.get('.tags-list').should('be.visible')
    cy.get('.section-title > .fa-solid').should('be.visible')
  })

  it('verify admin can add venue tags', () => {
    cy.get('.section-title > .fa-solid').click()
    cy.get('.modal__popup').should('be.visible')
    cy.get(
      '.new-venue-tag-form__tag-name-nl > label > .input-group > input',
    ).clear()
    cy.get(
      '.new-venue-tag-form__tag-name-nl > label > .input-group > input',
    ).type('Geweldige Plaats')
    cy.get(
      '.new-venue-tag-form__tag-name-en > label > .input-group > input',
    ).clear()
    cy.get(
      '.new-venue-tag-form__tag-name-en > label > .input-group > input',
    ).type('Amazing Place')
    cy.get(
      '.new-venue-tag-form__tag-importance > label > .input-group > input',
    ).clear()
    cy.get(
      '.new-venue-tag-form__tag-importance > label > .input-group > input',
    ).type('5')
    cy.get('.new-venue-tag-form__inputs > .ui-button').click()
    cy.get('.tag-item__content').should('contain', 'Geweldige Plaats')
    logOutUser()
  })

  it('verify users can see venue tags on the venue page', () => {
    cy.waitForAction(() => cy.visit(venueUrl))
    cy.scrollTo('bottom', { duration: 500 })
    cy.get('.tags-list').should('be.visible')
    cy.get('.tag-item__content').should('contain', 'Geweldige Plaats')
  })

  it('verify admin can remove venue tags', () => {
    cy.loginAsAdmin()
    cy.waitForAction(() => cy.visit(venueUrl))
    cy.scrollTo('bottom', { duration: 500 })
    cy.get('.fa-trash').click()
    cy.get('.tag-item__content').should('not.exist')
  })
})
