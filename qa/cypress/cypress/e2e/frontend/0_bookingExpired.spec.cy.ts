import { customerProfileData, vendorProfileData } from '@/data/base'
import bookingPage from '@/pages/booking'
import spaceBody from '@/data/spaceBody'
import notificationsPage from '@/pages/notifications'
import createVenueWithSpaceAndActivate from '@/utils/steps/createVenueWithSpaceAndActivate'
import loginAndOpenNotifications from '@/utils/steps/loginAndOpenNotifications'
import notificationsSelectors from '@/selectors/notifications'

const vendorUser = vendorProfileData()
const customerUser = customerProfileData()
let accessToken: string
let customerEmail: string

describe('Sign up as a vendor as create a direct booking space', () => {
  it('should create a venue with a space and activate it', () => {
    createVenueWithSpaceAndActivate(
      vendorUser,
      'default',
      spaceBody,
      true,
      true,
    )
  })
})

describe('Expired Booking', () => {
  before(() => {
    cy.getTokenAndEmail(customerUser).then((result) => {
      accessToken = result.access_token
      customerEmail = result.email
    })
  })

  it('Booking creation', () => {
    bookingPage.createBookingWithAPI(
      accessToken,
      customerEmail,
      '09:00',
      '13:00',
      1,
    )
  })

  it('Verify booking status changed online', () => {
    cy.i18n('booking_summary.status.type.unpaid').then((text) => {
      bookingPage.verifyBookingStatusChanged(text)
    })
    bookingPage.expireBooking(1)
    cy.wait(10000) // eslint-disable-line cypress/no-unnecessary-waiting
    cy.i18n('booking_summary.status.type.expired').then((text) => {
      bookingPage.verifyBookingStatusChanged(text)
    })
  })

  it('Booking expired notification must be seen by the guest', () => {
    loginAndOpenNotifications(customerUser.email)
    cy.i18n(
      notificationsSelectors.bookingRequestExpireCustomerNotificationLocales,
    ).then((text) => {
      notificationsPage.verifyBookingNotification(text)
    })
  })

  it('Booking expired notification must be seen by the vendor', () => {
    loginAndOpenNotifications(vendorUser.email)
    cy.i18n(
      notificationsSelectors.bookingRequestExpireHostNotificationLocales,
    ).then((text) => {
      notificationsPage.verifyNotification(text)
    })
  })
})
