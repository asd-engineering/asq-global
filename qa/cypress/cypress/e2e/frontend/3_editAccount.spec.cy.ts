import profile from '@/pages/profile'
import { loginUser } from '@/chains/login'
import {
  customerProfileData,
  vendorProfileData,
  getRandomPhone,
  randomChars,
  ProfileType,
} from '@/data/base'
import randomEmail from '@/utils/randomEmail'
import createVenueWithSpace from '@/chains/createVenueWithSpace'
import {
  clickElement,
  getInputByPlaceholder,
  shouldBeVisible,
  shouldNotBeVisible,
  startFresh,
} from '@/utils/common'
import profileSelectors from '@/selectors/profile'

const customer: ProfileType & { language: string } = {
  ...customerProfileData(),
  language: 'Nederlands',
}
const updatedCustomer: ProfileType & { language: string } = {
  ...customer,
}
const vendor: ProfileType = vendorProfileData()
const updatedEmail: string = randomEmail()
const updatedPhone: string = getRandomPhone()
const updateName: string = randomChars()
const updatedLastName: string = randomChars()

describe('Account details editing', () => {
  before(() => {
    startFresh()
    loginUser(customer)
    cy.waitForAction(
      () => cy.visit('/profile/account'),
      /\/api\/account\/.*/,
      'GET',
    )
  })

  beforeEach(() => {
    cy.restoreLocalStorage()
  })

  afterEach(() => {
    cy.saveLocalStorage()
  })

  it('verify user can visit profile page and see basic settings', () => {
    profile.verifyAccountPage(customer, false)
  })

  it('verify user can update first and last name', () => {
    cy.get(profileSelectors.firstNameInput).clear()
    cy.get(profileSelectors.firstNameInput).type(updateName)
    cy.get(profileSelectors.lastNameInput).clear()
    cy.get(profileSelectors.lastNameInput).type(updatedLastName)
    profile.saveChanges()
    profile.verifyDetailsUpdated()
    updatedCustomer.first_name = updateName
    updatedCustomer.last_name = updatedLastName
    profile.verifyAccountPage(updatedCustomer, false)
  })

  it('verify user can update email address', () => {
    clickElement('button', 'profile.account_page.change_email')
    shouldBeVisible('span', 'profile.account_page.current_email')
    shouldBeVisible('span', 'profile.account_page.new_email')
    shouldNotBeVisible('button', 'profile.account_page.update_email')

    // Fill in current email
    cy.get('.email-section .form-input:nth-child(2) .input-group > input').fill(
      customer.email,
    )
    // Fill in new email
    cy.get('.email-section .form-input:nth-child(3) .input-group > input').fill(
      updatedEmail,
    )
    // Update email
    clickElement('button', 'profile.account_page.update_email')
    shouldBeVisible(
      '.verification-label',
      'profile.account_page.email_verification',
    )
    cy.get('.verification .form-input .input-group > input')
      .should('have.value', updatedEmail)
      .should('be.disabled')

    // Confirm email
    cy.getValidationTokens('email', updatedEmail).then((body) => {
      const url = new URL(body.email_request_for_auth_token)
      cy.visit(url.search).then(() => {
        cy.get('.email-verified > .ui-button').click()
      })
    })
    updatedCustomer.email = updatedEmail
    profile.openProfilePage()
    profile.verifyAccountPage(updatedCustomer, false)
  })

  it('verify user can update phone number', () => {
    clickElement('button', 'profile.account_page.change_phone_number')
    cy.get(profileSelectors.phoneInput).should(($input) => {
      expect($input).to.have.lengthOf(2)
    })
    shouldNotBeVisible('button', 'profile.account_page.update_phone_number')

    cy.get(profileSelectors.phoneInput).last().fill(updatedPhone)
    shouldBeVisible('button', 'profile.account_page.update_phone_number')

    clickElement(
      'div.update-control .primary',
      'profile.account_page.update_phone_number',
    )
    shouldBeVisible(
      '.verification-label',
      'profile.account_page.phone_verification',
    )
    getInputByPlaceholder(
      '.input-group',
      'profile.account_page.phone_code_placeholder',
    ).should('be.visible')

    // need to cut '+' before the phone number
    cy.getValidationTokens('phone', updatedPhone.substring(1)).then((body) => {
      getInputByPlaceholder(
        '.input-group',
        'profile.account_page.phone_code_placeholder',
      )
        .fill(body.phone_verification_request)
        .should('have.value', body.phone_verification_request)
    })
    clickElement('button', 'common.update')

    profile.verifyDetailsUpdated()
    updatedCustomer.phone = updatedPhone
    profile.openProfilePage()
    profile.verifyAccountPage(updatedCustomer, true)
  })

  it('verify user can change preferred system language', () => {
    // Change preferred language first time
    profile.selectLanguage(false)
    profile.saveChanges() // Nederlands -> English

    // eslint-disable-next-line cypress/no-unnecessary-waiting
    cy.wait(500)
    // New language is now English
    // Change preferred language second time
    profile.selectLanguage(true)
    profile.saveChanges() // English -> Nederlands

    profile.verifyDetailsUpdated()
  })

  it('verify users can delete account', () => {
    profile.clickDeleteProfile()
    cy.get('.delete-confirmation').should('be.visible')
    profile.clickDeleteConfirmation(false)
    cy.get('.account').should('be.visible')
    profile.clickDeleteProfile()
    // Proceed button must delete the account, user logged out, no access tokens in the storage
    profile.clickDeleteConfirmation(true)
    cy.get('.header div.avatar')
      .should('not.exist')
      .then(() => {
        // tokens have been cleared
        const vuexData = localStorage.getItem('vuex')
        const startIndex = vuexData?.indexOf('"authentication":') || 0
        const endIndex = vuexData?.indexOf('},"booking":') || 0

        const authenticationData = `${vuexData?.substring(
          startIndex,
          endIndex,
        )}}`
        expect(authenticationData).to.equal(
          '"authentication":{"accessToken":"","refreshToken":""}',
        )
      })
  })

  it('verify users cannot delete account if they have organisation created', () => {
    loginUser(vendor)
    createVenueWithSpace(vendor.email)
    cy.visit('/profile/account')
    cy.get('.account-delete-button').should('not.exist')
  })
})
