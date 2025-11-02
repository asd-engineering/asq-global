import {
  customerProfileData,
  vendorProfileData,
  userData,
  ProfileType,
} from '@/data/base'
import { clickElement } from '@/utils/common'
import Chainable = Cypress.Chainable

let customer: ProfileType = userData()

const checkIsLoggedIn = (): void => {
  cy.get('.burger-button').should('be.visible').click()
  cy.i18n('profile.side_menu.account').then((text) => {
    cy.contains('.list-item-content__title', text).should('be.visible')
  })
  cy.wrap(null).should(() => {
    expect(localStorage.getItem('vuex')).not.to.equal(
      '{"authentication":{"accessToken":"","refreshToken":""}}',
    )
  })
}

export const logOutUser = (): void => {
  clickElement('span', 'burger_menu.button_label_menu', true)
  clickElement('p', 'profile.side_menu.log_out', true)
}

const loginChain = (user: ProfileType): Chainable<void> => {
  cy.clearLocalStorage() // remove unwanted data from other users

  return cy.registerUser(user).then(() => {
    cy.getValidationToken(user.email).then((token) => {
      cy.waitForAction(
        () => cy.visit(`/?verify-email=${token}`),
        /\/api\/account\/verify-email\/?.*/,
        'GET',
      )
      cy.get('button.close').click()
      checkIsLoggedIn()
    })
  })
}

export const login = (userType: string): Chainable<void> => {
  if (userType === 'VENDOR') {
    customer = vendorProfileData()
  } else if (userType === 'BOOKER') {
    customer = customerProfileData()
  }
  return loginChain(customer)
}

export const loginUser = (user: ProfileType = customer): Chainable<void> => {
  return loginChain(user)
}

export const loginExistingUser = (
  email: string,
  clearLocalStorage = true,
): Chainable<void> => {
  if (clearLocalStorage) {
    cy.clearLocalStorage()
  }
  return cy.getLoginTokensByEmail(email).then((body) => {
    cy.waitForAction(
      () => cy.visit(`/?token=${body.token}`),
      /\/api\/account\/access-token\/?.*/,
      'GET',
    )
    cy.get('.header a[href="/?authPopup=login"]').should('not.exist')
    cy.visit('/')
    checkIsLoggedIn()
    cy.get('.fa-solid.fa-xmark.fa-lg').click()
  })
}

export const loginTeamMemberByEmailLink = (
  email = 'test@test.com',
): Chainable<void> => {
  cy.visit('/')
  return cy.getTeamMemberVerificationRequestLinkByEmail(email).then((body) => {
    cy.visit(`${body.email_verification_request}`)
    cy.wait(200) // eslint-disable-line cypress/no-unnecessary-waiting
  })
}
