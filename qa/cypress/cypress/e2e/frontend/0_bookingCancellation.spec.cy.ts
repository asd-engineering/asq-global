import {
  loginUser,
  loginExistingUser,
  loginTeamMemberByEmailLink,
  logOutUser,
} from '@/chains/login'
import {
  vendorProfileData,
  customerProfileData,
  getRandomPhone,
} from '@/data/base'
import spaceBody from '@/data/spaceBody'
import bookingPage from '@/pages/booking'
import profilePage from '@/pages/profile'
import randomEmail from '@/utils/randomEmail'
import createVenueWithSpaceAndActivate from '@/utils/steps/createVenueWithSpaceAndActivate'
import { backendUrl } from '@/utils/getConfig'
import bookingSelectors from '@/selectors/booking'
import {
  clickElement,
  getInputByPlaceholder,
  shouldContain,
} from '@/utils/common'

const vendorUser = vendorProfileData()
const teamMember = randomEmail()
const customer = customerProfileData()
const randomUser = customerProfileData()
const updatedPhone = getRandomPhone()
let accessToken: string
let customerEmail: string

const allowBookingCancellation = (spaceID: string) => {
  cy.request({
    method: 'GET',
    url: `${backendUrl}/qa/account/permissions?allowedCancellation=true&account_id=${spaceID}`,
    failOnStatusCode: false,
  }).then((resp) => {
    expect(resp.status).to.eq(200)
  })
}

describe('Sign up as a vendor and create a direct booking space', () => {
  it('should be able to create a new vendor and space', () => {
    createVenueWithSpaceAndActivate(
      vendorUser,
      'default',
      spaceBody,
      true,
      true,
    )
  })
})

describe('Booking Cancellation (for different roles)', () => {
  before(() => {
    cy.clearLocalStorageSnapshot()
    loginExistingUser(vendorUser.email)
    profilePage.openTeamTab()
    profilePage.sendInvitationLink(teamMember)
    cy.getTokenAndEmail(customer).then((result) => {
      accessToken = result.access_token
      customerEmail = result.email
    })
    logOutUser()
  })

  afterEach(() => {
    cy.saveLocalStorage()
  })

  beforeEach(() => {
    cy.restoreLocalStorage()
  })

  const createAndCancelBooking = (role: string, bookingIndex: string) => {
    bookingPage.createBookingWithAPI(
      accessToken,
      customerEmail,
      '10:00',
      '14:00',
      1,
      true,
    )

    switch (role) {
      case 'customer':
        bookingPage.cancelBookingAsCustomer()
        break
      case 'vendor':
        loginExistingUser(vendorUser.email)
        bookingPage.openBooking(bookingIndex)
        bookingPage.verifyCancellationModal()
        break
      case 'teamMember':
        loginTeamMemberByEmailLink(teamMember)
        bookingPage.openBooking(bookingIndex)
        bookingPage.verifyCancellationModal()
        break
      default:
        throw new Error(`Unexpected role: ${role}`)
    }
  }

  it('should be able to cancel as a customer', () => {
    createAndCancelBooking('customer', '2')
    bookingPage.verifyCancelled()
  })

  it('should not be able to cancel as a vendor without admin permission', () => {
    createAndCancelBooking('vendor', '2')
  })

  it('verify vendor navigates to support chat', () => {
    bookingPage.proceedCancellationAndChat()
  })

  it('*admin* give permission for booking cancellation', () => {
    allowBookingCancellation('1')
  })

  it('verify after admin permission vendor is able to cancel booking', () => {
    bookingPage.openBooking('2')
    bookingPage.cancelBookingAsVendor()
    bookingPage.verifyCancelled()
  })

  it('should not be able to cancel as a team member without admin permission', () => {
    createAndCancelBooking('teamMember', '3')
  })

  it('verify team member navigates to support chat', () => {
    cy.get('.primary').should('be.visible').click()
    cy.get('.vti__input').clear()
    cy.get('.vti__input').type(updatedPhone)
    cy.get('.ui-button').click()

    // need to cut '+' before the phone number
    cy.getValidationTokens('phone', updatedPhone.substring(1)).then((body) => {
      getInputByPlaceholder('.input-group', 'code_verify.label_phone_code')
        .fill(body.phone_verification_request)
        .should('have.value', body.phone_verification_request)
    })
    clickElement('button', 'code_verify.button_label_phone_verify')
    clickElement('button', 'phone_verified.continue')
    bookingPage.verifyCancellationModal()
    bookingPage.proceedCancellationAndChat()
  })

  it('*admin* give permission for booking cancellation', () => {
    allowBookingCancellation('2')
  })

  it('verify after admin permission team member is able to cancel booking', () => {
    bookingPage.openBooking('3')
    cy.get(bookingSelectors.cancelButton).click()
    cy.get('.ui-textarea').fill('Cancelled by TeamMember')
    cy.waitForAction(() => cy.get(bookingSelectors.cancelSubmitButton).click())
    bookingPage.verifyCancelled()
  })

  it('should get 401 error when trying to cancel as other users', () => {
    createAndCancelBooking('customer', '4')
    loginUser(randomUser)
    bookingPage.openBooking('4')
    shouldContain('.error-container', 'status_pages.not_found.label_header')
    shouldContain('.info', 'status_pages.not_found.label_info')
  })
})
