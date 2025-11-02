import {
  customerProfileData,
  ProfileType,
  vendorProfileData,
} from '@/data/base'
import createVenueWithSpaceAndActivate from '@/utils/steps/createVenueWithSpaceAndActivate'
import { loginExistingUser } from '@/chains/login'
import notificationsPage from '@/pages/notifications'
import homePage from '@/pages/home'
import spaces from '@/pages/spaces'
import createBookingRequest from '@/utils/steps/createBookingRequest'
import bookingPage from '@/pages/booking'
import spaceBodyManual from '@/data/spaceBodyManual'
import spaceBody from '@/data/spaceBody'
import createBooking from '@/utils/steps/createBooking'
import { clickElement, shouldBeVisible, startFresh } from '@/utils/common'
import emailsClient from '@/pages/emails'
import notificationsSelectors from '@/selectors/notifications'

const user: ProfileType = customerProfileData()
const vendor: ProfileType = vendorProfileData()
const couponCode = 'change'

describe('Unpaid booking editing', () => {
  before(() => {
    startFresh()
    createVenueWithSpaceAndActivate(
      vendor,
      'default',
      spaceBodyManual,
      true,
      true,
    )
    cy.createDiscountCouponSpace(1, couponCode, 20, false, 1)
    createBookingRequest(user, 0, true)
    cy.saveLocalStorage()
  })

  beforeEach(() => {
    cy.restoreLocalStorage()
  })

  it('verify user can click edit booking button and be redirected to the space page', () => {
    bookingPage.openBookings()
    bookingPage.clickRequests()
    cy.get('a .space-details').click() // Open booking page from the list
    clickElement(
      '.list-item-content__title',
      'booking.details.edit.edit_booking',
    )
  })

  it('verify user can submit booking changes', () => {
    cy.url().should('contain', '/customer/space/')
    // change date and time
    spaces.nextWeekBtn()
    spaces.pickerDayOption(3, '12:00', '16:00')
    // Change guests number
    bookingPage.addAmountOfAttendees('5')
    // Add scanner
    cy.get(
      '#service-10 > .content > .content-right > .increment-input > .ui-button',
    ).click()
    // Add lunch for 3 people
    Array.from({ length: 3 }).forEach(() => {
      cy.get('.fa-circle-plus').eq(1).click()
    })
    cy.get(
      '#service-19 > .content > .content-right > .increment-input > .ui-button',
    ).click()
    // Apply coupon
    bookingPage.inputCouponCode(couponCode)
    bookingPage.verifyCouponConfirmed()

    // Submit changes
    clickElement(
      '.book-now-button',
      'customer.space.book_preview.request_update',
    )
    cy.get('.modal').should('be.visible')
    cy.get('.buttons > .accent').should('be.visible')
    cy.waitForAction(() =>
      cy.get('.buttons > .primary').should('be.visible').click(),
    )
    bookingPage.enterMeetingInfo()
    bookingPage.clickContinueOnMeetingInfo()
  })

  it('verify booking changes', () => {
    clickElement('.ui-button', 'booking.manual.request.summary.actions.details')

    // Check user can toggle between original and updated booking
    cy.get('.booking-info__buttons').should('be.visible') // Toggle buttons between original and updated booking
    cy.get('.changed').should('be.visible')
    shouldBeVisible('span', 'booking.details.cancel.actions.cancel_changes')
    shouldBeVisible(
      'span',
      'booking.details.cancel.actions.cancel_entire_booking',
    )
    clickElement('div', 'booking.editable.buttons.original')
    cy.get('.changed').should('not.exist')
    shouldBeVisible('span', 'booking.details.cancel.actions.cancel_booking')
    clickElement('div', 'booking.editable.buttons.updates')
    cy.get('.changed').should('be.visible')

    // Check cancellation option
    clickElement('span', 'booking.details.cancel.actions.cancel_changes')
    cy.get('.modal__popup').should('be.visible')
    cy.get('.fa-solid.fa-xmark.fa-sm').click()
  })
})

describe('Change request approval by vendor', () => {
  before(() => {
    loginExistingUser(vendor.email)
    cy.saveLocalStorage()
    homePage.openHomePage()
  })

  beforeEach(() => {
    cy.restoreLocalStorage()
  })

  it('verify vendor receive a change request notification and go to a booking page', () => {
    notificationsPage.selectNotificationMenu()
    cy.waitForAction(() =>
      cy
        .get(notificationsSelectors.action)
        .first()
        .contains('boekingswijzigingen aangevraagd met korting')
        .should('exist')
        .click(),
    )
  })

  it('verify vendor can see booking changes and approve change request', () => {
    cy.get('.booking-info__buttons').should('be.visible') // Toggle buttons between original and updated booking
    cy.get('.changed').should('be.visible')
    bookingPage.clickAccept()
  })
})

describe('Change request approved', () => {
  before(() => {
    cy.clearLocalStorage()
    loginExistingUser(user.email)
    cy.saveLocalStorage()
  })

  beforeEach(() => {
    cy.restoreLocalStorage()
  })

  it('verify user can see approval notification', () => {
    homePage.openHomePage()
    homePage.verifyNotificationIcon()
    homePage.clickNotifications()
    cy.get(notificationsSelectors.notificationInfo)
      .first()
      .invoke('text')
      .then((text: string) => {
        if (text.match('is geaccepteerd')) {
          cy.get(notificationsSelectors.notificationInfo).first().click()
        }
      })
  })

  it('verify user receives an email with booking confirmation', () => {
    cy.i18n('email_engine.booking_request_approved.title').then((loc) => {
      emailsClient.verifyEmailAPI(user.email, loc.title, loc.title, false)
    })
  })
})

describe('Paid booking editing', () => {
  before(() => {
    startFresh()
    createVenueWithSpaceAndActivate(vendor, 'default', spaceBody, true, true)
    createBooking(user, true)
    bookingPage.payBooking(1)
    cy.createDiscountCouponSpace(1, couponCode, 20, false, 1)
    loginExistingUser(user.email)
    cy.saveLocalStorage()
  })

  beforeEach(() => {
    cy.restoreLocalStorage()
  })

  it('verify user can open paid booking from bookings page', () => {
    bookingPage.openBookings()
    cy.get('a .space-details').click() // Open booking page from the list
    clickElement(
      '.list-item-content__title',
      'booking.details.edit.edit_booking',
    )
  })

  it('verify user can submit paid booking changes', () => {
    cy.url().should('contain', '/customer/space/')
    // Apply coupon
    bookingPage.inputCouponCode(couponCode)
    bookingPage.verifyCouponConfirmed()

    // Submit changes
    clickElement(
      '.book-now-button',
      'customer.space.book_preview.request_update',
    )

    bookingPage.enterMeetingInfo()
    bookingPage.clickContinueOnMeetingInfo()
  })
})

describe('Change request refusal by vendor', () => {
  before(() => {
    cy.clearLocalStorage()
    loginExistingUser(vendor.email)
    notificationsPage.selectNotificationMenu()
    cy.waitForAction(() =>
      cy.get(notificationsSelectors.action).first().click(),
    )
  })

  it('verify vendor can discard booking changes', () => {
    clickElement(
      'span',
      'booking.manual.request.summary.actions.decline_button',
    )
    cy.get('.ui-textarea').type('Cancellation reason')
    cy.get('.ui-button.booking-decision-form__cancel.danger.small').click()
  })
})

describe('Change request discarded', () => {
  before(() => {
    cy.clearLocalStorage()
    loginExistingUser(user.email)
    cy.saveLocalStorage()
  })

  beforeEach(() => {
    cy.restoreLocalStorage()
  })

  it('verify user receives declined booking notification', () => {
    homePage.verifyNotificationIcon()
    homePage.clickNotifications()
    cy.get('.notification')
      .first()
      .contains('wijzigingen zijn geweigerd')
      .should('exist')
  })

  it('verify user receives an email with declined change request', () => {
    cy.i18n('email_engine.booking_request_cancelled.title').then((loc) => {
      emailsClient.verifyEmailAPI(user.email, loc.title, loc.title, false)
    })
  })
})
