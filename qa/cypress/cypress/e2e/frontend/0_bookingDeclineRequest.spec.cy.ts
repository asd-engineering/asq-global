import { loginExistingUser } from '@/chains/login'
import homePage from '@/pages/home'
import { customerProfileData, vendorProfileData } from '@/data/base'
import bookingPage from '@/pages/booking'
import spaceBodyManual from '@/data/spaceBodyManual'
import notificationsPage from '@/pages/notifications'
import createVenueWithSpaceAndActivate from '@/utils/steps/createVenueWithSpaceAndActivate'
import loginAndOpenNotifications from '@/utils/steps/loginAndOpenNotifications'

const vendor = vendorProfileData()
const customer = customerProfileData()
let accessToken: string
let customerEmail: string

describe('Sign up as a vendor and create a space with manual booking type', () => {
  it('should be able to sign up as a vendor and create a space with manual booking type', () => {
    createVenueWithSpaceAndActivate(
      vendor,
      'default',
      spaceBodyManual,
      true,
      true,
    )
  })
})

describe('Decline Booking request', () => {
  before(() => {
    cy.clearLocalStorageSnapshot()
    cy.getTokenAndEmail(customer).then((result) => {
      accessToken = result.access_token
      customerEmail = result.email
    })
  })

  const createAndDeclineBooking = () => {
    bookingPage.createBookingWithAPI(
      accessToken,
      customerEmail,
      '09:00',
      '21:00',
      1,
    )

    homePage.openHomePage()
    loginExistingUser(vendor.email)
    bookingPage.openBooking('1')
    bookingPage.verifyBookingAsVendor(
      customer,
      spaceBodyManual.full_day_price,
      '09:00 – 21:00',
    )
    bookingPage.clickDecline()
    bookingPage.verifyDeclined(customer)
  }

  it('Booking request creation and decline booking as vendor', () => {
    createAndDeclineBooking()
  })

  it('Booking request declined notification must be seen by the guest', () => {
    loginAndOpenNotifications(customerEmail)
    cy.i18n('notifications.notification.type.booking_request_declined').then(
      (text) => {
        notificationsPage.verifyBookingNotification(text)
      },
    )
  })
})
