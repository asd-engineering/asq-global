import mainPageSelectors from '@/selectors/mainPage'
import loginSelectors from '@/selectors/logIn'
import { shouldBeVisible, clickElement } from '@/utils/common'
import homePage from '@/pages/home'

export default {
  clickLoginButton: () => {
    clickElement('button', 'header.button_label_login', true)
  },
  enterVerificationCode: (phone: string) => {
    // need to cut '+' before the phone number
    cy.getValidationTokens('phone', phone.substring(1)).then((body) => {
      cy.get('.modal__popup .code-verification-input input')
        .fill(body.phone_request_for_auth_token)
        .should('have.value', body.phone_request_for_auth_token)
    })
    cy.get('.verification--code-form button').click()
  },
  loginWithEmailOrPhoneNumber(
    method: string,
    credentials: string,
    isInvalid = false,
  ) {
    if (method === 'email') {
      cy.get(loginSelectors.emailField).clear()
      cy.get(loginSelectors.emailField).type(credentials)
      cy.get(loginSelectors.emailField).should('have.value', credentials)
    } else if (method === 'phone') {
      cy.get(loginSelectors.phoneInput).clear()
      cy.get(loginSelectors.phoneInput).type(credentials)
      cy.get(loginSelectors.phoneInput).should(
        'have.value',
        isInvalid ? `+31${credentials}` : credentials,
      )
    }
    clickElement('.login--form button', 'login.button_label_login')
  },
  openLoginLink: (email: string) => {
    cy.getValidationTokens('email', email).then((body) => {
      const url = new URL(body.email_verification_request)
      cy.visit(url.search)
    })
  },
  verifyLoggedIn: () => {
    homePage.openMenu()
    cy.i18n('profile.side_menu.account').then((text) => {
      cy.get(mainPageSelectors.menuContent).contains(text).should('be.visible')
    })
    cy.i18n('profile.side_menu.log_out').then((text) => {
      cy.get(mainPageSelectors.menuContent).contains(text).should('be.visible')
    })
    cy.wrap(null).should(() => {
      expect(localStorage.getItem('vuex')).not.to.equal(
        '{"authentication":{"accessToken":"","refreshToken":""}}',
      )
    })
  },
  verifyVerificationModal: (email: string) => {
    shouldBeVisible('h1', 'code_verify.label_header')
    cy.get('.verification--phone-or-email').should('contain', email)
  },
}
