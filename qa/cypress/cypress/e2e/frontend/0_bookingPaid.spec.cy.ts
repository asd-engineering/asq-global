import { loginExistingUser } from '@/chains/login'
import { customerProfileData, vendorProfileData } from '@/data/base'
import search from '@/pages/search'
import spaces from '@/pages/spaces'
import bookingPage from '@/pages/booking'
import homePage from '@/pages/home'
import spaceBody from '@/data/spaceBody'
import notificationsPage from '@/pages/notifications'
import createVenueWithSpaceAndActivate from '@/utils/steps/createVenueWithSpaceAndActivate'
import createBooking from '@/utils/steps/createBooking'
import emailsClient from '@/pages/emails'
import mockExternalRequests from '@/utils/mockExternalRequest'
import { ToDo } from '@/global'
import { backendUrl } from '@/utils/getConfig'
import { clickElement, shouldContain, startFresh } from '@/utils/common'
import { defaultServiceFee } from '@/data/settings'
import bookingSelectors from '@/selectors/booking'
import notificationsSelectors from '@/selectors/notifications'

const vendor = vendorProfileData()
const customer = customerProfileData()

const verifyEmailAboutPayoutDetails = () => {
  cy.i18n('email_engine.payout_details_submitted.title').then((text) => {
    emailsClient.verifyEmailAPI(vendor.email, text, text, false)
  })
}

const onBeforeTestsRun = () => {
  startFresh()
  createVenueWithSpaceAndActivate(vendor, 'default', spaceBody, true, true)
  mockExternalRequests()
}

describe('Paid booking', () => {
  before(() => {
    onBeforeTestsRun()
  })

  afterEach(() => {
    cy.saveLocalStorage()
  })

  beforeEach(() => {
    cy.restoreLocalStorage()
  })

  it('verify user can book the space', () => {
    createBooking(customer, true)
    bookingPage.verifyBookingCreation(
      spaceBody.short_day_price,
      ` 09:00 – 10:00 (1 uur) `,
    )
    bookingPage.saveMollieLink()
  })

  it('verify user can see the red notifications dot as a reminder to pay', () => {
    homePage.openHomePage()
    homePage.verifyNotificationIcon()
    homePage.clickNotifications()
  })

  it('verify user can see the unpaid reservation notification', () => {
    cy.i18n('notifications.overview.list.actions.title').then(
      (text: string) => {
        cy.contains(notificationsSelectors.headerTitle, text)
          .siblings('span')
          .should('have.text', '1')
      },
    )
    cy.i18n('notifications.action.type.booking_unpaid').then((text: string) => {
      cy.get('.action-notification__heading p').should(
        'to.contain',
        text.slice(-37),
      )
    })
    cy.get(notificationsSelectors.actionBookingID)
      .first()
      .should('to.contain', 'ID 1')
    shouldContain(
      '.action-notification__status',
      'booking_summary.status.type.unpaid',
    )
    cy.get(notificationsSelectors.action).its('length').should('to.equal', 1)
  })

  it('verify user can see the correct booking counter on the bookings page', () => {
    bookingPage.openBookings()
    bookingPage.verifyReservedBookingCounter()
  })

  it('verify user can see the reservation on the bookings page', () => {
    bookingPage.clickReservations()
    cy.i18n('booking_summary.status.type.unpaid').then((text) => {
      bookingPage.verifyBookingTab(text)
      bookingPage.clickBooking()
      bookingPage.verifyBookingStatus(
        text,
        '09:00 – 10:00',
        spaceBody.short_day_price,
      )
    })
    emailsClient.clearEmails()
  })

  it('force set booking as paid', () => {
    bookingPage.payBooking(1) // for local usage (skips Mollie step)
  })

  it(
    'verify user receives a proof of payment email',
    {
      retries: 2,
    },
    () => {
      cy.i18n('email_engine.proof_of_payment.title').then((text) => {
        emailsClient.verifyEmailAPI(customer.email, text, text)
      })
    },
  )

  it(
    'verify user receives a booking confirmation email',
    {
      retries: 2,
    },
    () => {
      cy.i18n('email_engine.order_paid.title').then((text) => {
        emailsClient.verifyEmailAPI(customer.email, text, text)
      })
    },
  )

  it(
    'verify vendor receives a booking confirmation email',
    {
      retries: 2,
    },
    () => {
      cy.i18n('email_engine.direct_booking_created').then((text: ToDo) => {
        emailsClient.verifyEmailAPI(
          vendor.email,
          text.text.slice(0, 34),
          text.title,
        )
      })
    },
  )

  it('verify user can see an upcoming booking on the bookings page', () => {
    bookingPage.openBookings()
    cy.get(bookingSelectors.bookingsInfo)
      .get('div:nth-child(2)')
      .should('to.contain', '1')
  })

  it('verify user can see a paid booking page', () => {
    cy.i18n('booking_summary.status.type.paid').then((text) => {
      bookingPage.verifyBookingTab(text)
    })
    bookingPage.clickBooking()
    cy.get('.booking-details-summary__primary .list-item__options').should(
      'to.contain',
      bookingPage.roundValue(
        ((spaceBody.short_day_price * (100 + defaultServiceFee)) / 100) * 1.21,
      ),
    )
    cy.get(bookingSelectors.bookingSummaryContentListItem).should(
      'to.contain',
      '09:00 – 10:00',
    )
  })

  it('verify user can see payment notification', () => {
    homePage.openHomePage()
    homePage.verifyNotificationIcon()
    homePage.clickNotifications()
    cy.i18n('notifications.overview.title').then((text: string) => {
      cy.contains(notificationsSelectors.headerTitle, text)
        .siblings('span')
        .should('have.text', '1')
    })
    cy.i18n('notifications.notification.title').then((text: string) => {
      cy.get(notificationsSelectors.notificationInfo)
        .first()
        .should('to.contain', text)
    })
    cy.get(notificationsSelectors.bookingID)
      .first()
      .should('to.contain', 'ID 1')
    cy.i18n('notifications.notification.type.order_paid').then(
      (text: string) => {
        cy.get(notificationsSelectors.infoType)
          .first()
          .should('to.contain', text.split(' ').pop())
      },
    )
    cy.get(notificationsSelectors.notificationBlock)
      .its('length')
      .should('to.equal', 1)
    cy.get(notificationsSelectors.action).should('not.to.exist')
    // https://asq.atlassian.net/browse/WM-2196
    cy.get('.notification').click()
    cy.url().should('contain', '/bookings/1')
  })

  it('verify vendor can see payment notification', () => {
    loginExistingUser(vendor.email)
    homePage.verifyNotificationIcon()
    homePage.clickNotifications()
    notificationsPage.verifyTwoNotifications()
  })

  it('verify vendor can see a paid booking on the bookings page', () => {
    bookingPage.openBookings()
    bookingPage.verifyReservedBookingCounter()
  })

  it('force allow vendor to cancel paid bookings', () => {
    cy.request({
      method: 'GET',
      url: `${backendUrl}/qa/account/permissions?allowedCancellation=true&account_id=1`,
      failOnStatusCode: false,
    }).then((resp) => {
      expect(resp.status).to.eq(200)
    })
  })

  it('verify vendor can cancel paid booking', () => {
    bookingPage.openOrder()
    bookingPage.cancelBooking()
    bookingPage.verifyCancelled()
  })

  it('verify user can see a booking cancellation notification', () => {
    loginExistingUser(customer.email)
    homePage.openHomePage()
    homePage.verifyNotificationIcon()
    homePage.clickNotifications()
    cy.i18n('notifications.notification.type.booking_cancelled_by_host').then(
      (text) => {
        notificationsPage.verifyNotification(text, 1)
      },
    )
  })
})

describe('Failed payment', () => {
  before(() => {
    onBeforeTestsRun()
  })

  afterEach(() => {
    cy.saveLocalStorage()
  })

  beforeEach(() => {
    cy.restoreLocalStorage()
  })

  it('verify user can book the space', () => {
    createBooking(customer, true)
    bookingPage.verifyBookingCreation(
      spaceBody.short_day_price,
      ` 09:00 – 10:00 (1 uur) `,
    )
    bookingPage.saveMollieLink()
  })

  it('force set booking payment status as failed', () => {
    bookingPage.failBookingPayment(1)
  })

  it('verify user can still see unpaid booking', () => {
    bookingPage.openBookings()
    bookingPage.clickReservations()
    cy.i18n('booking_summary.status.type.unpaid').then((text) => {
      bookingPage.verifyBookingTab(text, '09:00 - 10:00')
      bookingPage.clickBooking()
      bookingPage.verifyBookingStatus(text, '09:00 – 10:00')
    })
  })
})

describe('Booking limitations', () => {
  before(() => {
    onBeforeTestsRun()
  })

  afterEach(() => {
    cy.saveLocalStorage()
  })

  beforeEach(() => {
    cy.restoreLocalStorage()
  })

  it('verify user can see unpaid reservation modal when booking limit is reached', () => {
    createBooking(customer, true)

    // create another booking
    search.openSearchPage()
    search.clickOnSearchResult(0)
    spaces.nextWeekBtn()
    spaces.nextWeekBtn()
    spaces.nextWeekBtn()
    spaces.pickerDayOption(3, '9:00', '17:00')
    bookingPage.addAmountOfAttendees('2')
    spaces.bookingNowBtn(true)
    spaces.verifyUnpaidModal(true)
  })

  it('verify user can select a booking to be canceled', () => {
    spaces.selectBookingToCancel()
    spaces.verifyUnpaidModal()
  })

  it('verify user can make a new booking after selecting old booking cancellation', () => {
    spaces.clickProceed()
    bookingPage.enterMeetingInfo()
    bookingPage.clickContinueOnMeetingInfo()
    bookingPage.verifyBookingCreation(
      spaceBody.day_price,
      ` 09:00 – 17:00 (8 uur) `,
    )
    bookingPage.openBookings()
    bookingPage.clickReservations()
    cy.i18n('booking_summary.status.type.unpaid').then((text) => {
      bookingPage.verifyBookingTab(text, '09:00 - 17:00')
    })
    cy.get('.info-block')
    clickElement(
      'div header span',
      'booking.user_bookings.booking_types.archive',
    )
    cy.i18n('booking_summary.status.type.cancelled').then((text) => {
      cy.get('.booked-item').should(($item) => {
        expect($item).to.have.lengthOf(2)
        expect($item.eq(1)).to.contain(text)
      })
    })
  })
})

const verifyBookingHistory = () => {
  bookingPage.openBooking('1')
  cy.get('.booking-history').should('be.visible')
}

describe('Booking history', () => {
  before(() => {
    onBeforeTestsRun()
  })

  it('verify user can book the space', () => {
    createBooking(customer, true)
    bookingPage.saveMollieLink()
  })

  it('force set booking as passed', () => {
    bookingPage.payBooking(1)
    bookingPage.passBooking(1)
    bookingPage.preparePayout(1)
    bookingPage.checkPayout()
  })

  it('verify user can see booking history', () => {
    loginExistingUser(customer.email)
    verifyBookingHistory()
  })

  it(
    'verify vendor receives email reminder to fill in IBAN details',
    {
      retries: 2,
    },
    () => {
      verifyEmailAboutPayoutDetails()
    },
  )

  it('verify vendor can see booking history', () => {
    loginExistingUser(vendor.email)
    verifyBookingHistory()
  })
})
