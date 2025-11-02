import { customerProfileData, vendorProfileData } from '@/data/base'
import spaceBodyManual from '@/data/spaceBodyManual'
import notificationsPage from '@/pages/notifications'
import bookingPage from '@/pages/booking'
import createVenueWithSpaceAndActivate from '@/utils/steps/createVenueWithSpaceAndActivate'
import loginAndOpenNotifications from '@/utils/steps/loginAndOpenNotifications'
import bookingSelectors from '@/selectors/booking'
import { loginExistingUser } from '@/chains/login'

const vendor = vendorProfileData()
const customer = customerProfileData()
let accessToken: string
let customerEmail: string

describe('Sign up as a vendor and create a space with manual type of booking', () => {
  it('should create a space with manual type of booking', () => {
    createVenueWithSpaceAndActivate(
      vendor,
      'default',
      spaceBodyManual,
      true,
      true,
    )
  })
})

describe('Expired Booking request', () => {
  before(() => {
    cy.clearLocalStorageSnapshot()
    cy.getTokenAndEmail(customer).then((result) => {
      accessToken = result.access_token
      customerEmail = result.email
    })
  })
  it('Booking request creation', { retries: 3 }, () => {
    bookingPage.createBookingWithAPI(
      accessToken,
      customerEmail,
      '09:00',
      '21:00',
      1,
    )
  })

  it('Booking request expired notification must be seen by the guest', () => {
    bookingPage.expireBooking(1)
    loginAndOpenNotifications(customer.email)
    cy.i18n(bookingSelectors.bookingExpireLocales).then((text) => {
      notificationsPage.verifyBookingNotification(text)
    })
  })

  it('Check that booking history reperesent all booking states', () => {
    loginExistingUser(customer.email)
    bookingPage.openBooking('1')
    bookingPage.verifyBookingHistoryStatus(0, 'Reservering verlopen op')
    bookingPage.verifyBookingHistoryStatus(
      1,
      'Reservering aangemaakt en wacht op bevestiging van host sinds',
    )
  })

  it('Booking request expired notification must be seen by the vendor', () => {
    loginAndOpenNotifications(vendor.email)
    cy.i18n(bookingSelectors.bookingExpireLocales).then((text) => {
      notificationsPage.verifyBookingNotification(text)
    })
  })
})
