import loginModal from '@/pages/login'
import signUpPane from '@/pages/signUp'
import organisationDetailsPage from '@/pages/organisationDetails'
import { loginUser } from '@/chains/login'
import {
  vendorProfileData,
  ProfileType,
  customerProfileData,
} from '@/data/base'
import verifyEmailPopup from '@/pages/verifyEmail'
import {
  clickElement,
  shouldBeVisible,
  shouldContain,
  shouldHave,
} from '@/utils/common'
import search from '@/pages/search'
import loginSelectors from '@/selectors/logIn'

const user: ProfileType = vendorProfileData()
const anotherUser: ProfileType = customerProfileData()

describe('User login', () => {
  before(() => {
    loginUser(user)
    loginUser(anotherUser)
    cy.clearLocalStorage()
  })

  beforeEach(() => {
    cy.visit('/')
    loginModal.clickLoginButton()
  })

  it('verify user can open a login modal and switch to sign up view and back', () => {
    cy.get(loginSelectors.formCSSClass)
      .should('be.visible')
      .within(() => {
        shouldBeVisible('.login--header', 'login.label_header')
        shouldBeVisible('button', 'social.facebook')
        shouldBeVisible('button', 'social.google')
        shouldBeVisible('button', 'social.linkedin')
        shouldBeVisible('button', 'login.button_label_continue_with_email')
        shouldBeVisible('button', 'login.button_label_continue_with_phone')
        shouldBeVisible('.login--sign-up', 'login.link_label')
        shouldHave(
          '.router-link-active',
          'login.link_url_label',
          'have.attr',
          'href',
          '/?authPopup=sign-up',
        )
      })

    clickElement(`${loginSelectors.formCSSClass} a`, 'login.link_url_label')
    signUpPane.verifySignUpModalContent()
  })

  it('verify user can switch login method between email and phone', () => {
    clickElement(
      '.modal__popup button',
      'login.button_label_continue_with_email',
    )
    clickElement(
      `${loginSelectors.formCSSClass} span`,
      'login.change_login_method',
    )
    clickElement(
      '.modal__popup button',
      'login.button_label_continue_with_phone',
    )
    clickElement(
      `${loginSelectors.formCSSClass} span`,
      'login.change_login_method',
    )
  })

  it('verify user can see phone number validation errors', () => {
    clickElement('.login button', 'login.button_label_continue_with_phone')

    // wrong format
    loginModal.loginWithEmailOrPhoneNumber('phone', '134', true)
    cy.get(loginSelectors.phoneForm).should('have.class', 'error')
    shouldContain(loginSelectors.errorMessage, 'common.errors.phone.not_valid')

    // not registered number
    loginModal.loginWithEmailOrPhoneNumber('phone', '+31657777777')
    cy.get(loginSelectors.phoneForm).should('have.class', 'error')
    shouldContain(loginSelectors.errorMessage, 'common.errors.phone.not_found')
  })

  it('verify user can see email address validation errors', () => {
    clickElement('.login button', 'login.button_label_continue_with_email')

    // wrong format
    loginModal.loginWithEmailOrPhoneNumber('email', user.first_name)
    cy.get(loginSelectors.emailField).should('have.class', 'error')
    shouldContain(loginSelectors.errorMessage, 'common.errors.email_invalid')

    // not registered email
    loginModal.loginWithEmailOrPhoneNumber('email', `test${user.email}`)
    cy.get(loginSelectors.emailField).should('have.class', 'error')
    shouldContain(loginSelectors.errorMessage, 'common.errors.email.not_found')
  })

  it('verify user can close the modal', () => {
    cy.get('.close').click()
    cy.get('.login').should('not.exist')
  })

  it('verify user can see an error if tries to login too frequently', () => {
    clickElement('.login button', 'login.button_label_continue_with_email')
    loginModal.loginWithEmailOrPhoneNumber('email', user.email)
    cy.get('.close').click()
    cy.get('.login').should('not.exist')

    // ask for login email again, the error must be shown that you need to try later (i.e., in 1 minute)
    loginModal.clickLoginButton()
    clickElement('.login button', 'login.button_label_continue_with_email')
    loginModal.loginWithEmailOrPhoneNumber('email', user.email)
    shouldContain('.login-error', 'common.errors.rate_limit')

    // flush Redis data to avoid rate limit error in the next steps
    cy.redisDB('flush_all')
  })

  it('verify user can login with email address and be redirected to the dashboard', () => {
    clickElement('.login button', 'login.button_label_continue_with_email')
    loginModal.loginWithEmailOrPhoneNumber('email', user.email)
    loginModal.verifyVerificationModal(user.email)
    loginModal.openLoginLink(user.email)
    organisationDetailsPage.verifyOnboardingIsOpened()
    cy.clearLocalStorage()
  })

  it('verify user can login with phone number', () => {
    clickElement('.login button', 'login.button_label_continue_with_phone')
    loginModal.loginWithEmailOrPhoneNumber('phone', user.phone)
    loginModal.verifyVerificationModal(user.phone)
    loginModal.enterVerificationCode(user.phone)
    organisationDetailsPage.verifyOnboardingIsOpened()
    cy.clearLocalStorage()
  })

  it('verify user can update email address during login process', () => {
    clickElement('.login button', 'login.button_label_continue_with_email')
    loginModal.loginWithEmailOrPhoneNumber('email', user.email)
    verifyEmailPopup.clickChangeEmailAddress()
    verifyEmailPopup.typeNewEmail(user.email)
    verifyEmailPopup.clickUpdateEmail(true)
    verifyEmailPopup.typeNewEmail(anotherUser.email)
    verifyEmailPopup.clickUpdateEmail(false)
    loginModal.verifyVerificationModal(anotherUser.email)
    loginModal.openLoginLink(anotherUser.email)
    loginModal.verifyLoggedIn()
    cy.clearLocalStorage()
  })

  it('verify user can update phone number during login process', () => {
    clickElement('.login button', 'login.button_label_continue_with_phone')
    loginModal.loginWithEmailOrPhoneNumber('phone', user.phone)
    verifyEmailPopup.clickChangePhoneNumber()
    verifyEmailPopup.typeNewPhone(user.phone)
    verifyEmailPopup.clickUpdatePhoneNumber(true)
    verifyEmailPopup.typeNewPhone(anotherUser.phone)
    verifyEmailPopup.clickUpdatePhoneNumber(false)
    loginModal.verifyVerificationModal(anotherUser.phone)
    loginModal.enterVerificationCode(anotherUser.phone)
    loginModal.verifyLoggedIn()
    cy.clearLocalStorage()
  })
})

let spaceUrl: string
describe('User login with redirect', () => {
  before(() => {
    cy.backendDB('mock')
    loginUser(anotherUser)
    cy.clearLocalStorage()
  })

  it('verify user can stay on the same page after login', () => {
    search.openSearchPage()
    search.clickOnSearchResult(0)
    cy.url().then((currentUrl: string) => {
      spaceUrl = currentUrl
    })
    loginModal.clickLoginButton()
    clickElement('.login button', 'login.button_label_continue_with_email')
    loginModal.loginWithEmailOrPhoneNumber('email', anotherUser.email)
    loginModal.verifyVerificationModal(anotherUser.email)
    loginModal.openLoginLink(anotherUser.email)
    cy.url().should('equal', spaceUrl)
  })
})
