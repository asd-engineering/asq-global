import { loginExistingUser, loginUser } from '@/chains/login'
import {
  customerProfileData,
  ProfileType,
  vendorProfileData,
} from '@/data/base'
import spaceBody from '@/data/spaceBody'
import createVenueWithSpaceAndActivate from '@/utils/steps/createVenueWithSpaceAndActivate'
import search from '@/pages/search'
import {
  clickElement,
  shouldContain,
  shouldHaveText,
  startFresh,
} from '@/utils/common'
import spaces from '@/pages/spaces'
import bookingPage from '@/pages/booking'
import notificationsPage from '@/pages/notifications'
import homePage from '@/pages/home'
import bookingSelectors from '@/selectors/booking'
import { defaultServiceFee } from '@/data/settings'

const customer: ProfileType = customerProfileData()
const vendor: ProfileType = vendorProfileData()
const couponCode = 'discount'
const couponDiscount = 10

const createCoupon = (
  code: string,
  discount: string,
  limit: string,
  reused = true,
) => {
  cy.visit('bookings/vendor/1/coupons')
  clickElement('.ui-button.primary', 'coupon.add_new_coupon_button')
  cy.get('.input-group').eq(0).type(code)
  cy.get('.mx-datepicker').eq(0).click()
  cy.get('.today').click()
  cy.get('.mx-datepicker').eq(1).click()
  cy.get('.mx-icon-double-right').last().click()
  cy.get('[data-row-col="2,3"] > div').last().click()
  // eslint-disable-next-line cypress/no-force
  cy.get('.modal').click({ force: true })
  cy.get('.form-input').eq(1).type(discount)
  cy.get('.form-input').eq(2).type(limit)

  if (reused) {
    cy.get('.checkbox__icon').eq(0).click()
  }

  clickElement('.ui-button.primary', 'coupon.create_coupon_modal.button_add')
  cy.get('.column-0').should('contain', code)
  cy.get('.column-4').should('contain', discount)
  cy.get('.column-5').should('contain', limit)
}

describe('Venue coupon usage', () => {
  before(() => {
    startFresh()
    createVenueWithSpaceAndActivate(vendor, 'default', spaceBody, false, true)
    createCoupon(couponCode, couponDiscount.toString(), '1', false)
    loginUser(customer)
    homePage.closeMenu()
    cy.saveLocalStorage()
  })

  beforeEach(() => {
    cy.restoreLocalStorage()
  })

  it('verify user can apply coupon code', () => {
    search.openSearchPage()
    search.clickOnSearchResult(0)
    spaces.nextWeekBtn()
    spaces.pickerDayOption(2, '10:00', '14:00')
    bookingPage.addAmountOfAttendees('2')
    bookingPage.inputCouponCode(couponCode)
    bookingPage.verifyCouponConfirmed()
    spaces.bookingNowBtn()
    bookingPage.enterMeetingInfo()
    bookingPage.clickContinueOnMeetingInfo()
    bookingPage.payBooking(1) // Mock payment
  })
})

describe.skip('Coupon discount as vendor', () => {
  before(() => {
    cy.clearLocalStorage()
    loginExistingUser(vendor.email)
    cy.saveLocalStorage()
    homePage.openHomePage()
  })

  beforeEach(() => {
    cy.restoreLocalStorage()
  })

  it('verify vendor can see new booking notification', () => {
    notificationsPage.selectNotificationMenu()
    cy.i18n('notifications.notification.title').then((text) => {
      cy.get(bookingSelectors.bookingNotification)
        .should('be.visible')
        .contains(text)
        .click()
    })
    const discount = spaceBody.half_day_price * (couponDiscount / 100)
    shouldHaveText(
      bookingSelectors.paidStatus,
      'booking_summary.status.type.paid',
    )
    cy.get('.booking-details-summary__primary .list-item__options').should(
      'to.contain',
      bookingPage.roundValue(
        (((spaceBody.half_day_price - discount) * (100 + defaultServiceFee)) /
          100) *
          1.21,
      ),
    )
  })
})

describe.skip('Space coupon usage (100% discount)', () => {
  before(() => {
    startFresh()
    createVenueWithSpaceAndActivate(vendor, 'default', spaceBody, false, true)
    createCoupon(couponCode, '100', '1', true)
    loginUser(customer)
    homePage.closeMenu()
    cy.saveLocalStorage()
  })

  beforeEach(() => {
    cy.restoreLocalStorage()
  })

  it('verify user can apply coupon and see errors trying to apply wrong coupon code', () => {
    search.openSearchPage()
    search.clickOnSearchResult(0)
    cy.get('.coupon').should('exist')
    cy.get('.coupon-form-button').should('be.disabled')
    cy.get('.coupon-form input').fill('Invalid code')
    cy.get('.coupon-form-button').should('be.enabled')
    clickElement('.coupon-form-button', 'coupon.apply')
    shouldContain('.toast-message-text', 'common.errors.coupon.not_valid')
    spaces.nextWeekBtn()
    spaces.pickerDayOption(2, '12:00', '16:00')
    bookingPage.addAmountOfAttendees('2')
    bookingPage.inputCouponCode('testCoupon')
    bookingPage.verifyCouponConfirmed()

    // Check that the total sum is free because of 100% coupon discount
    cy.i18n('common.free').then((text) => {
      cy.get('.booking-summary-list__total > :nth-child(3)')
        .should('be.visible')
        .contains(text)
    })
  })

  it('verify user can deactivate applied coupon', () => {
    cy.waitForAction(() =>
      cy
        .get('.ui-button.deactivate_coupon_button.accent.straight')
        .should('be.visible')
        .click(),
    )
    cy.i18n('coupon.deactivated').then((text) => {
      cy.waitForAction(() =>
        cy.get('.toast-message-text').should('be.visible').contains(text),
      )
    })
  })

  it('verify user can apply the same coupon again', () => {
    bookingPage.inputCouponCode('testCoupon')
    bookingPage.verifyCouponConfirmed()
  })

  it('verify user can complete booking with 100% discount coupon', () => {
    spaces.bookingNowBtn()
    bookingPage.enterMeetingInfo()
    bookingPage.clickContinueOnMeetingInfo()
  })
})
