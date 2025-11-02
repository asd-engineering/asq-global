import { loginExistingUser } from '@/chains/login'
import homePage from '@/pages/home'
import { customerProfileData, vendorProfileData } from '@/data/base'
import bookingPage from '@/pages/booking'
import spaceBodyManual from '@/data/spaceBodyManual'
import notificationsPage from '@/pages/notifications'
import createVenueWithSpaceAndActivate from '@/utils/steps/createVenueWithSpaceAndActivate'
import createBookingRequest from '@/utils/steps/createBookingRequest'
import bookingSelectors from '@/selectors/booking'
import { ToDo } from '@/global'
import { shouldContain, shouldHaveText } from '@/utils/common'
import venueBody from '@/data/venueBody'
import notificationsSelectors from '@/selectors/notifications'

const vendorUser: ToDo = vendorProfileData()
const customerUser: ToDo = customerProfileData()

describe('Sign up as a vendor and create a space with manual booking', () => {
  it('should create a space with manual booking', () => {
    createVenueWithSpaceAndActivate(
      vendorUser,
      'default',
      spaceBodyManual,
      true,
      true,
    )
  })
})

describe('Booking request', () => {
  it('Create booking request', () => {
    createBookingRequest(customerUser, 0, true)
    shouldContain(
      bookingSelectors.status,
      'booking_summary.status.type.pending',
    )
    bookingPage.verifyBooking(
      spaceBodyManual.full_day_price,
      ` 09:00 – 21:00 (12 uur) `,
    )
  })

  it('Verify the requests counter on Bookings tab is correct', () => {
    loginExistingUser(customerUser.email)
    bookingPage.openBookings()
    cy.get(bookingSelectors.bookingsInfo)
      .first()
      .get('.bookings-num')
      .should('to.contain', '1')
  })

  it('Verify the booking on Bookings tab', () => {
    homePage.openHomePage()
    loginExistingUser(customerUser.email)
    bookingPage.openBookings()
    bookingPage.clickRequests()
    cy.i18n(bookingSelectors.pendingStatusLocales).then((status) => {
      bookingPage.verifyBookingTab(status, '09:00 - 21:00')
    })
    bookingPage.clickBooking()
    cy.get(bookingSelectors.name).should('to.contain', venueBody.venue_name)
    shouldHaveText(
      bookingSelectors.paidStatus,
      'booking_summary.status.type.pending',
    )
    cy.get(bookingSelectors.userDetailsContact).should('not.exist')
    cy.get(bookingSelectors.bookingSummaryContentListItem).should(
      'to.contain',
      '09:00 – 21:00',
    )
    cy.get('.booking-pay-actions button').should('not.exist')
  })

  it('Verify that the `Customer requested a Booking` notification is displayed for the host', () => {
    homePage.openHomePage()
    loginExistingUser(vendorUser.email)
    homePage.verifyNotificationIcon()
    homePage.clickNotifications()
    cy.i18n('notifications.action.type.booking_request_created_for_host').then(
      (status: string) => {
        cy.get('.action-notification__heading p').should(
          'to.contain',
          `${customerUser.first_name} ${customerUser.last_name} ${status.slice(
            7,
            26,
          )}`,
        )
      },
    )
    cy.get(notificationsSelectors.actionBookingID)
      .first()
      .should('to.contain', 'ID 1')
    shouldContain(
      '.action-notification__status',
      'booking_summary.status.type.pending',
    )
    cy.get(notificationsSelectors.notificationBlock).should('not.to.exist')
  })

  it('Verify the requested booking details are displayed upon clicking on the `Customer requested a booking` notification.', () => {
    homePage.openHomePage()
    loginExistingUser(vendorUser.email)
    homePage.clickNotifications()
    notificationsPage.clickBookingRequestAction()
    bookingPage.verifyBookingAsVendor(
      customerUser,
      spaceBodyManual.full_day_price,
      '09:00 – 21:00',
    )
  })

  it('Confirm booking as vendor', () => {
    homePage.openHomePage()
    loginExistingUser(vendorUser.email)
    bookingPage.openBooking('1')
    bookingPage.verifyBookingAsVendor(
      customerUser,
      spaceBodyManual.full_day_price,
      '09:00 – 21:00',
    )
    bookingPage.clickAccept()
    bookingPage.verifyAccepted(customerUser)
  })

  it('Verify that `Booking has been Approved` notification is displayed for the guest', () => {
    homePage.openHomePage()
    loginExistingUser(customerUser.email)
    homePage.verifyNotificationIcon()
    homePage.clickNotifications()
    cy.i18n(bookingSelectors.bookingRequestApprovedLocales).then((text) => {
      notificationsPage.verifyBookingNotification(text)
    })
  })

  it('Verify the booking on Bookings tab', () => {
    homePage.openHomePage()
    loginExistingUser(customerUser.email)
    bookingPage.openBookings()
    bookingPage.clickReservations()
    cy.i18n('booking_summary.status.type.unpaid').then((status) => {
      bookingPage.verifyBookingTab(status, '09:00 - 21:00')
    })
    bookingPage.clickBooking()
    cy.i18n('booking_summary.status.type.unpaid').then((status) => {
      bookingPage.verifyStatus(
        status,
        '09:00 – 21:00',
        spaceBodyManual.full_day_price,
      )
    })
    cy.get(bookingSelectors.userDetailsContact)
      .last()
      .should('to.contain', vendorUser.phone)
    cy.get(bookingSelectors.userDetailsContact)
      .first()
      .should('to.contain', vendorUser.email)
  })
})
