import bookingSelectors from '@/selectors/booking'
import spaceSelectors from '@/selectors/spaces'
import {
  clickElement,
  getElement,
  replaceDotWithComma,
  shouldContain,
} from '@/utils/common'

export const getServiceID = (service: string) => {
  return spaceSelectors[service]
}

export default {
  openFirstSpace: () => {
    cy.waitForAction(
      () => cy.visit('vendor/venue/1/space/1/details'),
      /\/api\/image\/space\/.*/,
      'GET',
    )
  },
  acceptBookingRequestConfirmation: () => {
    cy.get('.booking-confirmation').should('be.visible')
    clickElement('button', 'booking.confirmation_modal.proceed_button_text')
  },
  exitBookingRequestConfirmation: () => {
    cy.get('.booking-confirmation').should('be.visible')
    clickElement('button', 'booking.confirmation_modal.back_button_text')
  },
  pickerDayOption: (day = 3, start = '9:00', end = '10:00') => {
    cy.get(bookingSelectors.dayPicker).click()
    cy.get(`.picker-day > .options-list > :nth-child(${day})`).click()
    cy.get(bookingSelectors.timePickerFrom).click()
    cy.contains('.picker-time ul.visible li', start).click()
    cy.get(bookingSelectors.timePickerTo).click()
    cy.contains('.picker-time ul.visible li', end).click()
  },
  bookingNowBtn: (isDirectBooking = true) => {
    cy.get(bookingSelectors.bookNowBtn).scrollIntoView()
    cy.waitForAction(() =>
      clickElement(
        bookingSelectors.bookNowBtn,
        `customer.space.book_preview.${
          isDirectBooking ? 'book_now' : 'request_booking'
        }`,
      ),
    )
  },
  nextWeekBtn: () => {
    cy.get('.calendar-controls > :nth-child(3)').click()
  },
  previousWeekBtn: () => {
    cy.get('.calendar-controls > :nth-child(1)').click()
  },
  clickShareButton: () => {
    clickElement('.section-hero__btn-button', 'common.share')
  },
  verifyUnpaidModal: (isActionButtonDisabled = false) => {
    getElement(
      spaceSelectors.modalButton,
      'customer.space.unpaid_reservation_modal.action_button_label',
    ).should('be.visible')
    getElement(
      spaceSelectors.modalButton,
      'customer.space.unpaid_reservation_modal.action_button_label',
    ).should(`${isActionButtonDisabled ? '' : 'not.'}be.disabled`)
    getElement(
      spaceSelectors.modalButton,
      'customer.space.unpaid_reservation_modal.cancel_button_label',
    ).should('be.visible')
  },
  selectBookingToCancel: () => {
    cy.get('.ui-select').click()
    cy.get('.ui-select-dropdown').first().click()
  },
  clickProceed: () => {
    cy.get(spaceSelectors.modalButton).eq(0).click()
  },
  addServiceWithAmount: (service: string, amount: string) => {
    cy.get(`${getServiceID(service)} .content-right input`).type(amount)
    cy.get(`${getServiceID(service)} button`).click()
  },
  verifyVATPopover: (value: number) => {
    cy.get(spaceSelectors.VATPopover).should('not.be.visible')
    cy.get(spaceSelectors.VATPopover).should(
      'to.contain',
      replaceDotWithComma(value),
    )
  },
  verifyBookingPriceVATExcluded: (value: number) => {
    cy.checkElementHasValue(
      bookingSelectors.bookingSummaryListItem,
      replaceDotWithComma(value),
    )
  },
  verifyBookingPriceVATIncluded: (value: number) => {
    cy.get('.booking-summary-list__total').should(
      'contain',
      replaceDotWithComma(value),
    )
  },
  selectSpacesTab: () => {
    cy.get('[href="/vendor/spaces"]').should('be.visible').click()
  },
  graphicCalendarNotPresented: () => {
    cy.get(spaceSelectors.graphicCalendar).should('not.exist')
  },
  previousDaysDisabled: () => {
    cy.get(bookingSelectors.dayPicker).click()
    cy.get(bookingSelectors.disableTime)
      .should('be.visible')
      .should('have.length', 7)
  },
  openVenueSettings: () => {
    cy.get(spaceSelectors.venueSettings).click()
  },
  verifyVenueInactive: () => {
    cy.get(spaceSelectors.venueInactiveLabel).should('exist')
  },
  verifyRatingStars: (stars: number) => {
    const ratingToLocalesMap = {
      5: 'components.organisation_labels_rating.super_reliable',
      4: 'components.organisation_labels_rating.reliable',
      3: 'components.organisation_labels_rating.average_rate',
      2: 'components.organisation_labels_rating.moderate_rate',
      1: 'components.organisation_labels_rating.low_rate',
      0: 'components.organisation_labels_rating.unreliable',
    }

    shouldContain('div', ratingToLocalesMap[stars])
  },
}
