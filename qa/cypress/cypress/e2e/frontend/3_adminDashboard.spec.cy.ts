import homePage from '@/pages/home'
import adminPage from '@/pages/admin'
import { vendorProfileData } from '@/data/base'
import createVenueWithSpaceAndActivate from '@/utils/steps/createVenueWithSpaceAndActivate'
import spaceBody from '@/data/spaceBody'
import venueBody from '@/data/venueBody'
import { ToDo } from '@/global'
import { logOutUser } from '@/chains/login'
import { clickElement, shouldBeVisible, startFresh } from '@/utils/common'
import profileSelectors from '@/selectors/profile'

const vendor: ToDo = vendorProfileData()

describe('Create vendor account with a space', () => {
  before(() => {
    startFresh()
  })

  it('should create vendor account with a space', () => {
    createVenueWithSpaceAndActivate(vendor, 'default', spaceBody, false, true)
  })
})

describe('Admin logs in as a Vendor', () => {
  before(() => {
    cy.makeAdmin()
  })

  beforeEach(() => {
    cy.clearLocalStorage()
    cy.loginAsAdmin()
    homePage.openHomePage()
  })

  it('should be able to open admin interface', () => {
    adminPage.navigateToAdmin()
    cy.url().should('contain', '/admin')
    shouldBeVisible('.menu-link__notifications span', 'header.link_label_admin')
    cy.get('.tabs').children().should('have.length', 7)
    cy.get('tbody').should('have.length', 1)
  })

  it('should be able to login as any vendor', () => {
    adminPage.navigateToAdmin()
    cy.get('.vendor-table .row-0 .column-0 span')
      .invoke('text')
      .then(($firstName) => {
        adminPage.clickLoginAction()
        cy.url().should('contain', '/bookings/vendor')
        cy.get('.menu-link__notifications .fa-screwdriver-wrench').should(
          'not.exist',
        )
        cy.visit('profile/account')
        cy.get(profileSelectors.firstNameInput).should(($input) => {
          expect($input.val()).to.equal($firstName.trim())
        })
      })
    logOutUser()
  })
})

describe('Admin is able to add location to "Highlights"', () => {
  before(() => {
    cy.clearLocalStorage()
    cy.loginAsAdmin()
    homePage.openHomePage()
  })

  it('should be able to open "Highlighted locations" page', () => {
    adminPage.navigateToAdmin()
    adminPage.navigateToHighlighted()
  })

  it('should be able to add location to "Highlighted"', () => {
    clickElement('.ui-button', 'admin.highlighted.add_new_button_text')
    cy.get('.ui-select__label').click()
    cy.get('.ui-select-option').click()
    clickElement(
      '.ui-button.new-card-modal__add-button.primary',
      'admin.highlighted.add_new_button_text',
    )
    adminPage.saveChanges()
  })

  it('verify that highlighted location is presented on the "Home" page', () => {
    homePage.openHomePage()
    cy.expectedFail(() => {
      const maxLength = 50
      const shortenedLocationName =
        venueBody.venue_name.length > maxLength
          ? `${venueBody.venue_name.substring(0, maxLength)}...`
          : venueBody.venue_name
      cy.get('.highlighted-locations').should('be.visible')
      cy.get('.space-card__venue').contains(shortenedLocationName)
    })
  })
})

describe('Admin is able to remove location from "Highlighted"', () => {
  before(() => {
    cy.clearLocalStorage()
    cy.loginAsAdmin()
    homePage.openHomePage()
  })

  it('should be able to open "Highlighted locations" page', () => {
    adminPage.navigateToHighlighted()
  })

  it('should be able to remove location from "Highlighted"', () => {
    cy.get('.space-card__remove').click()
    adminPage.saveChanges()
  })

  it('verify that highlighted location is not presented on the "Home" page', () => {
    homePage.openHomePage()
    cy.get('.highlighted-locations').should('not.exist')
  })
})
