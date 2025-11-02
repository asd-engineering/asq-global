import { loginExistingUser } from '@/chains/login'
import { customerProfileData, vendorProfileData } from '@/data/base'
import bookingPage from '@/pages/booking'
import spaceBody from '@/data/spaceBody'
import createVenueWithSpaceAndActivate from '@/utils/steps/createVenueWithSpaceAndActivate'
import { ToDo } from '@/global'
import { backendUrl } from '@/utils/getConfig'
import { startFresh } from '@/utils/common'

const vendor: ToDo = vendorProfileData()
const customer: ToDo = customerProfileData()
const customer2: ToDo = customerProfileData()
let accessToken: string
let customerEmail: string
let accessToken2: string
let customerEmail2: string

const extractIdFromUrl = () => {
  cy.location('href').then((url) => {
    const idRegex = /\/(\d+)$/
    const match = url.match(idRegex)
    if (match && match.length > 1) {
      const id = parseInt(match[1], 10)
      cy.wrap(id).as('extractedId')
    }
  })
}

const makeBookingPaidWithExtractedId = () => {
  cy.get('@extractedId').then((id) => {
    cy.url().should('include', `bookings/${id}`)
    cy.request(
      'GET',
      `${backendUrl}/qa/trigger/booking?booking_id=${id}&status=paid`,
    )
  })
}

describe('Create space and activate it', () => {
  before(() => {
    startFresh()
  })

  it('create space and activate it', () => {
    createVenueWithSpaceAndActivate(vendor, 'default', spaceBody, false, true)
  })
})

describe('Verify user able to create direct booking and after expiration re-create it', () => {
  before(() => {
    cy.clearLocalStorageSnapshot()
    cy.getTokenAndEmail(customer).then((result) => {
      accessToken = result.access_token
      customerEmail = result.email
    })
  })
  it('create unpaid booking and expire it', () => {
    bookingPage.createBookingWithAPI(
      accessToken,
      customerEmail,
      '09:00',
      '13:00',
      1,
    )
    bookingPage.expireBooking(1)
  })
  it('verify that user able to re-create booking', () => {
    loginExistingUser(customer.email)
    bookingPage.verifyBookingRecreation(1)
    extractIdFromUrl()
    bookingPage.saveMollieLink()
    makeBookingPaidWithExtractedId()
  })
})

describe('Verify that after expiration if same time slot booked by other customer, first created booking is unable to be re-create', () => {
  before(() => {
    // cy.clearLocalStorageSnapshot()
    cy.getTokenAndEmail(customer2).then((result) => {
      accessToken2 = result.access_token
      customerEmail2 = result.email
    })
  })
  it('create booking by customer1 and expire it', () => {
    bookingPage.createBookingWithAPI(
      accessToken,
      customerEmail,
      '15:00',
      '20:00',
      1,
    )
    bookingPage.expireBooking(3)
  })
  it('create paid booking by customer2 at the same date/time', () => {
    bookingPage.createBookingWithAPI(
      accessToken2,
      customerEmail2,
      '15:00',
      '20:00',
      1,
      true,
    )
  })

  it('verify that customer1 unable to re-create booking', () => {
    loginExistingUser(customer.email)
    bookingPage.verifyBookingRecreation(3)
    cy.i18n('booking.details.expired.not_available').then((text) => {
      cy.get('.booking-expired__not-available').should('contain', text)
    })
  })
})
