import moment from 'moment'
import bookingSelectors from '@/selectors/booking'
import venueBody from '@/data/venueBody'
import getBookingRequest from '@/utils/getBookingRequest'
import { ProfileType, randomChars } from '@/data/base'
import {
  clickElement,
  getTextareaByPlaceholder,
  replaceDotWithComma,
  shouldContain,
  shouldHaveText,
} from '@/utils/common'
import { defaultServiceFee } from '@/data/settings'
import checkHttpResponse from '@/utils/check/httpResponse'
import bookingResponse, {
  BookingResponseBodyType,
} from '@/data/bookingResponse'
import createBooking from '@/utils/booking/createBooking'
import updateBookingDetails from '@/utils/booking/updateBookingDetails'
import { loginExistingUser } from '@/chains/login'
import {
  defaultOrderItems,
  manualBookingOrderItems,
} from '@/utils/booking/orderItemsConfig'
import { backendUrl, frontendUrl } from '@/utils/getConfig'

const roundValue = (num: number) => {
  const number = (Math.round((num + Number.EPSILON) * 100) / 100).toFixed(2)
  return number.replace('.', ',')
}
const verifyBooking = (price: number, time: string) => {
  cy.get(bookingSelectors.bookingSummaryContentListItem).should(
    'to.contain',
    time,
  )
  cy.get(bookingSelectors.bookingSummaryListItem)
    .first()
    .should('to.contain', roundValue((price * (100 + defaultServiceFee)) / 100))
  cy.get(bookingSelectors.totalPrice)
    .first()
    .should('to.contain', roundValue((price * (100 + defaultServiceFee)) / 100))
  cy.get(bookingSelectors.totalPrice)
    .last()
    .should(
      'to.contain',
      roundValue(((price * (100 + defaultServiceFee)) / 100) * 1.21),
    )
}
const verifyStatus = (
  status: string,
  time: string,
  price: number | undefined,
) => {
  cy.get(bookingSelectors.name).should('to.contain', venueBody.venue_name)
  cy.get(bookingSelectors.paidStatus).should('have.text', ` ${status} `)
  cy.get(bookingSelectors.bookingSummaryContentListItem).should(
    'to.contain',
    time,
  )
  if (!price) return

  cy.get('.booking-pay-actions button')
    .should('be.visible')
    .should(
      'to.contain',
      roundValue(((price * (100 + defaultServiceFee)) / 100) * 1.21),
    )
}

export default {
  addAmountOfAttendees: (amount: string) => {
    cy.get('.input-place').first().type(amount)
    cy.get('.input-place').first().type('{enter}')
  },
  applyDiscount: (action: boolean) => {
    const expectedAction = action
      ? '.discount-rules__actions > button.ui-button.green.primary.small'
      : '.discount-rules__actions > button.ui-button.accent.primary.small'
    cy.get(expectedAction).click()
  },
  assertPaymentLinkIsCorrect: (email: string, link: string) => {
    cy.i18n('booking.direct.request.summary.share-btn').then((text) => {
      cy.contains('.ui-button', text).click()
    })
    return getBookingRequest(email).then((resp) => {
      const expectedLink = `${frontendUrl}/booking/payment/${resp.body.data.specific_booking.booking_hash}`
      expect(link).to.include(expectedLink)
    })
  },
  cancelBooking: () => {
    cy.get(bookingSelectors.cancelButton).click()
    cy.get('.booking-cancel-form textarea').fill(randomChars())
    cy.get(bookingSelectors.cancelSubmitButton).click()
  },
  cancelBookingAsCustomer: () => {
    cy.get(bookingSelectors.cancelButton).click()

    // Cancellation reason modal must be seen
    cy.get('.booking-cancel-form').should('be.visible')

    // Submit button must be disabled before the cancellation reason is entered
    cy.get(bookingSelectors.cancelSubmitButton).eq(1).should('be.disabled')

    // Type the cancellation reason
    getTextareaByPlaceholder(
      '',
      'booking.details.cancel.reason.field.placeholder',
    )
      .fill('Cancellation reason')
      .should('have.value', 'Cancellation reason')

    cy.waitForAction(() => cy.get(bookingSelectors.cancelSubmitModal).click())
  },
  cancelBookingAsVendor: () => {
    cy.get(bookingSelectors.cancelButton).click()
    cy.get('.ui-textarea').fill('Cancelled by Vendor')
    cy.waitForAction(() => cy.get(bookingSelectors.cancelSubmitButton).click())
  },
  checkHasBookNowButtonDisabled: (shouldBeDisabled: boolean) => {
    const expectedState = shouldBeDisabled ? 'be.disabled' : 'not.be.disabled'
    cy.get(bookingSelectors.bookNowBtn).should(expectedState)
  },
  checkBookingTimelineVisibility: () => {
    cy.get('.booking-timeline').should('be.visible')
  },
  checkDiscountRulesVisibility: () => {
    cy.get('.discount-rules').should('be.visible')
  },
  checkLocationRules: () => {
    cy.get(':nth-child(2) > .link-dark').should('exist')
    cy.i18n('booking.manual.request.form.user.terms.location_rules').then(
      (text) => {
        cy.get(
          '[data-gtm="booking_checkout_terms_agreement_checkbox"] > .label',
        )
          .should('be.visible')
          .contains(text)
      },
    )
  },
  checkPaymentButtonVisibility: (isVisible) => {
    cy.get('.booking-pay').should(isVisible ? 'be.visible' : 'not.exist')
  },
  checkPayout: () => {
    cy.request('GET', `${backendUrl}/qa/trigger/payout-check`)
  },
  clickAccept: () => {
    cy.waitForAction(() =>
      clickElement(
        bookingSelectors.decisionActions,
        'booking.manual.request.summary.actions.accept_button',
      ),
    )
  },
  clickBooking: () => {
    cy.get('a .space-details').click()
  },
  clickContinueOnMeetingInfo: () => {
    cy.waitForAction(() => cy.get('.ui-button.primary').click())
    cy.url().should('to.contain', 'summary')
  },
  clickDecline: () => {
    clickElement(
      bookingSelectors.decisionActions,
      'booking.manual.request.summary.actions.decline_button',
    )

    // Decline reason modal must be visible
    cy.get('.booking-decision-form').should('be.visible')
    cy.get(bookingSelectors.cancelSubmitButton).should('be.disabled')
    getTextareaByPlaceholder(
      '',
      'booking.details.cancel.reason.field.decline_placeholder',
    )
      .fill('Cancellation reason')
      .should('have.value', 'Cancellation reason')

    cy.waitForAction(() =>
      clickElement(
        '.booking-decision-form__cancel',
        'booking.manual.request.summary.actions.decline_button',
      ),
    )
  },
  clickReservations: () => {
    cy.get('.info-block')
    clickElement(
      'div header span',
      'booking.user_bookings.booking_types.reservations',
    )
  },
  clickRequests: () => {
    cy.get('.info-block')
    clickElement(
      'div header span',
      'booking.user_bookings.booking_types.requests',
    )
  },
  confirmBookingProspect: () => {
    cy.i18n('booking.confirmation_modal.proceed_button_text').then((text) => {
      cy.get('.booking-confirmation')
        .should('be.visible')
        .contains(text)
        .click()
    })
  },
  createBookingWithAPI: (
    accessToken: string,
    customerEmail: string,
    startTime: string,
    endTime: string,
    spaceId = 1,
    isPaid = false,
    useManualBookingOrderItems = false,
  ) => {
    let bookingId: number

    const orderItems = useManualBookingOrderItems
      ? manualBookingOrderItems
      : defaultOrderItems

    const bookingBody = {
      space_id: spaceId,
      booking_start: moment().add(14, 'day').format(`YYYY-MM-DD ${startTime}`),
      booking_end: moment().add(14, 'day').format(`YYYY-MM-DD ${endTime}`),
      attendees: 3,
      is_pending_for_discount: false,
      order_items: orderItems,
    }
    createBooking(accessToken, bookingBody)
      .then((resp: BookingResponseBodyType) => {
        checkHttpResponse(resp, 201)
        expect(resp.body).to.contain.keys(bookingResponse)
        bookingId = resp.body.booking_id

        return updateBookingDetails(accessToken, bookingId)
      })
      .then((resp) => {
        checkHttpResponse(resp, 200)
        if (isPaid) {
          cy.request(
            'GET',
            `${backendUrl}/qa/trigger/booking?booking_id=${bookingId}&status=paid`,
          )
        }
        loginExistingUser(customerEmail, false)
        cy.visit(`bookings/${bookingId}`)
      })
  },
  enterMeetingInfo: () => {
    cy.get('.manual-booking-form-user__checkbox .checkbox__icon')
      .last()
      .should('be.visible')
    cy.get('.manual-booking-form-user__checkbox .checkbox__icon').last().click()
    cy.get('.manual-booking-form-meeting .manual-booking-form__field input')
      .first()
      .fill(randomChars())
    cy.get('.manual-booking-form-meeting .manual-booking-form__field input')
      .last()
      .fill(randomChars())
  },
  expireBooking: (bookingId = 1) => {
    cy.request(
      'GET',
      `${backendUrl}/qa/trigger/booking?booking_id=${bookingId}&status=expired`,
    )
  },
  failBookingPayment: (bookingId = 1) => {
    cy.request(
      'GET',
      `${backendUrl}/qa/trigger/booking?booking_id=${bookingId}&status=failed`,
    )
  },
  inputCouponCode: (code: string) => {
    cy.get('.input-group > input').type(code)
    cy.waitForAction(() => cy.get('.coupon-form > .ui-button').click())
  },
  openBooking: (bookingId: string) => {
    cy.waitForAction(() => cy.visit(`bookings/${bookingId}`))
  },
  openBookings: () => {
    cy.waitForAction(() => cy.visit(`bookings/all`))
  },
  openOrder: () => {
    cy.task('getValue', 'orderNumber').then((order) => {
      cy.visit(`bookings/${order}`)
    })
  },
  passBooking: (bookingId = 1) => {
    cy.request(
      'GET',
      `${backendUrl}/qa/trigger/booking?booking_id=${bookingId}&status=passed`,
    )
  },
  payBooking: (bookingId = 1) => {
    cy.request(
      'GET',
      `${backendUrl}/qa/trigger/booking?booking_id=${bookingId}&status=paid`,
    )
  },
  preparePayout: (bookingId = 1) => {
    cy.request(
      'GET',
      `${backendUrl}/qa/trigger/payout/booking?booking_id=${bookingId}`,
    )
  },
  proceedCancellationAndChat: () => {
    cy.get('.primary').should('be.visible').click()
    cy.url().should('contain', '/chat/')
  },
  requestDiscount: (discount: number) => {
    cy.get('.social-discount-content-label')
      .should('to.contain', `${discount}`)
      .should('to.contain', 'Boek met')
      .click()
  },
  roundValue,
  saveMollieLink: () => {
    cy.location().then(($loc) => {
      const splitPath = $loc.pathname.split('/')
      const orderNumber = splitPath[splitPath.length - 2] // http://localhost: 3000/nl/booking/1992/summary
      cy.task('pushValue', {
        name: 'orderNumber',
        value: orderNumber,
      })
      cy.task('pushValue', {
        name: 'link',
        value: `http://localhost:3000/bookings/${orderNumber}`,
      })
    })
  },
  verifyAccepted: (user: ProfileType) => {
    cy.get(bookingSelectors.userDetailsContact)
      .last()
      .should('to.contain', user.phone)
    cy.get(bookingSelectors.userDetailsContact)
      .first()
      .should('to.contain', user.email)
    shouldHaveText(
      bookingSelectors.paidStatus,
      'booking_summary.status.type.unpaid',
    )
  },
  verifyBooking,
  verifyBookingAsVendor: (user: ProfileType, price: number, time: string) => {
    cy.get(bookingSelectors.name).should('to.contain', venueBody.venue_name)
    shouldHaveText(
      bookingSelectors.paidStatus,
      'booking_summary.status.type.pending',
    )
    cy.get(bookingSelectors.bookingSummaryContentListItem).should(
      'to.contain',
      time,
    )
    cy.checkElementHasValue(bookingSelectors.userDetailsContact, user.phone)
    cy.checkElementHasValue(bookingSelectors.userDetailsContact, user.email)
    cy.get('.booking-details-summary__price>strong').should(($pr) => {
      expect($pr.eq(0)).to.contain(
        roundValue((price * 1.21) / defaultServiceFee),
      )
      expect($pr.eq(1)).to.contain(roundValue(price * 1.21))
    })
  },
  verifyBookingCreation: (price: number, time = ' 09:00 – 10:00 (1 uur) ') => {
    cy.get('.booking-direct-request__title').should('not.be.empty')
    shouldHaveText(
      bookingSelectors.status,
      'booking_summary.status.type.unpaid',
    )
    verifyBooking(price, time)
  },
  verifyBookingHistoryStatus: (index: number, value: string) => {
    cy.get('.booking-history-item').eq(index).contains(value)
  },
  verifyBookingRecreation: (id: number) => {
    cy.visit(`bookings/${id}`)
    cy.i18n('booking.details.expired.direct.header.description').then(
      (text) => {
        cy.get('.booking-timeline-card').should('to.contain', text)
      },
    )
    clickElement('button', 'booking.details.expired.direct.header.title')
  },
  verifyBookingStatus: (
    status: string,
    time = '09:00 – 10:00',
    price: number | undefined = undefined,
  ) => {
    verifyStatus(status, time, price)
    cy.get(bookingSelectors.userDetailsContact).should('not.exist')
  },
  verifyBookingStatusChanged: (status) => {
    cy.get(bookingSelectors.paidStatus).should('have.text', ` ${status} `)
  },
  verifyBookingTab: (status: string, time = '09:00 - 10:00') => {
    cy.get(bookingSelectors.spaceName).should(
      'to.contain',
      venueBody.venue_name,
    )
    cy.get(bookingSelectors.paidStatus)
      .first()
      .should('have.text', ` ${status} `)
    cy.get(bookingSelectors.slot).should('to.contain', time)
  },
  verifyCancelButtonIsVisible: () => {
    cy.get(bookingSelectors.cancelButton).should('be.visible')
  },
  verifyCancellationModal: () => {
    cy.get(bookingSelectors.cancelButton).click()
    cy.get('.modal__popup').should('be.visible')
    cy.get(bookingSelectors.cancelButtonFromCancellationModal).should(
      'be.visible',
    )
  },
  verifyCancelled: () => {
    shouldContain(
      bookingSelectors.paidStatus,
      'booking_summary.status.type.cancelled',
    )
  },
  verifyCouponConfirmed: () => {
    cy.i18n('coupon.applied').then((text) => {
      cy.checkElementHasValue('.toast-message-text', text)
    })
  },
  verifyDeclined: (user: ProfileType) => {
    cy.get(bookingSelectors.userDetailsContact)
      .last()
      .should('to.contain', user.phone)
    cy.get(bookingSelectors.userDetailsContact)
      .first()
      .should('to.contain', user.email)
    shouldHaveText(
      bookingSelectors.paidStatus,
      'booking_summary.status.type.declined',
    )
  },
  verifyDiscountTotal: (sum: string) => {
    cy.get(
      '.booking-summary-list__discount-total .list-item__options > span',
    ).should('contain', `${replaceDotWithComma(sum)}`)
  },
  verifyProspectConfirmationText: () => {
    cy.i18n('booking.confirmation_modal.prospect_space_confirmation_text').then(
      (text) => {
        cy.get('.booking-confirmation')
          .should('be.visible')
          .should('contain', text)
      },
    )
  },
  verifyReservedBookingCounter: () => {
    cy.get(bookingSelectors.bookingsInfo)
      .last()
      .get('.bookings-num')
      .should('to.contain', '1')
  },
  verifySpacePrice: (value: number) => {
    cy.get(bookingSelectors.bookingSummaryListItem).should(
      'contain',
      replaceDotWithComma(value),
    )
  },
  verifyStatus,
}
