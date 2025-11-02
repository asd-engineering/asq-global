import {
  customerProfileData,
  randomChars,
  vendorProfileData,
} from '@/data/base'
import createVenueWithSpaceAndActivate from '@/utils/steps/createVenueWithSpaceAndActivate'
import { loginExistingUser, loginUser, logOutUser } from '@/chains/login'
import search from '@/pages/search'
import spaces from '@/pages/spaces'
import createBookingRequest from '@/utils/steps/createBookingRequest'
import bookingPage from '@/pages/booking'
import spaceBody from '@/data/spaceBody'
import spaceBodyManual from '@/data/spaceBodyManual'
import {
  roundPrice,
  shouldContain,
  shouldNotBeVisible,
  clickElement,
  startFresh,
} from '@/utils/common'
import { baseAsqDetails, defaultServiceFee } from '@/data/settings'
import bookingSelectors from '@/selectors/booking'

const customerUser = customerProfileData()
const customerUser2 = customerProfileData()
const customerUser3 = customerProfileData()
const vendorUser = vendorProfileData()
let paymentLink: string

const expectedVATPopoverAmount = 4.62
const expectedTotalVATExcluded: number = roundPrice(
  (spaceBody.half_day_price * (100 + defaultServiceFee)) / 100,
)
const expectedTotalVATIncluded: number = roundPrice(
  expectedTotalVATExcluded * 1.21,
  2,
)
const expectedSpacePrice: number = roundPrice(
  (spaceBody.half_day_price * (100 + defaultServiceFee)) / 100,
)

describe('Booking process', () => {
  before(() => {
    cy.clearLocalStorage()
    startFresh()
    // register vendor user and create 2 spaces with different booking types
    createVenueWithSpaceAndActivate(
      vendorUser,
      'default',
      spaceBody,
      true,
      true,
    )
    createVenueWithSpaceAndActivate(
      vendorUser,
      'default',
      spaceBodyManual,
      false,
      false,
    )
    loginUser(customerUser)
    cy.saveLocalStorage()
    search.openSearchPage()
    // select space card with DIRECT booking type
    search.clickOnSearchResult(0)
  })

  beforeEach(() => {
    cy.restoreLocalStorage()
  })

  it('verify user can change month and week views on the space page', () => {
    spaces.nextWeekBtn()
    clickElement('.ui-toggle .ui-toggle-option', 'common.month')
    spaces.nextWeekBtn()
    cy.get('.we-calendar-body .we-calendar-day-item').should('be.visible')
    cy.waitForAction(() =>
      clickElement('.ui-toggle .ui-toggle-option', 'common.week'),
    )
    cy.get('.we-calendar-body-week .day-grid').should('be.visible')
  })

  it('verify user can set attendees amount', () => {
    bookingPage.addAmountOfAttendees('2')
  })

  it('verify user can see booking summary block', () => {
    spaces.nextWeekBtn()
    spaces.nextWeekBtn()
    spaces.pickerDayOption(2, '12:00', '16:00') // 4 hours, half-day price
    spaces.verifyVATPopover(expectedVATPopoverAmount)
    spaces.verifyBookingPriceVATExcluded(expectedTotalVATExcluded)
    spaces.verifyBookingPriceVATIncluded(expectedTotalVATIncluded)
    bookingPage.verifySpacePrice(expectedSpacePrice)
  })

  it('verify user can proceed to checkout page', () => {
    spaces.bookingNowBtn()
    cy.url().should('contain', '/booking/')
  })

  it('verify user can submit meeting details and booking', () => {
    bookingPage.enterMeetingInfo()
    bookingPage.checkLocationRules()
    spaces.verifyVATPopover(expectedVATPopoverAmount)
    bookingPage.verifySpacePrice(expectedSpacePrice)
    spaces.verifyBookingPriceVATExcluded(expectedTotalVATExcluded)
    spaces.verifyBookingPriceVATIncluded(expectedTotalVATIncluded)
    bookingPage.clickContinueOnMeetingInfo()
  })

  it('verify user can see booking summary page', () => {
    cy.url().should('contain', '/summary')
    spaces.verifyVATPopover(expectedVATPopoverAmount)
  })

  it('verify user can share the payment link', () => {
    cy.i18n('booking.details.pay.share_to_pay.button').then((text) => {
      cy.contains('.list-item-content', text).click()
    })
    cy.get('.share-to-pay-block__link')
      .invoke('text')
      .then((link) => {
        return link
      })
      .then((link: string) => {
        paymentLink = link
        bookingPage.assertPaymentLinkIsCorrect(vendorUser.email, link)
      })
  })

  it('verify user can extend the reservation time', () => {
    clickElement(
      '.list-item-content',
      'booking.direct.request.summary.actions.request_time',
    )
    // Verify the reservation time has been extended and the button is now not available (removed)
    shouldNotBeVisible(
      '.list-item-content',
      'booking.direct.request.summary.actions.request_time',
    )
    logOutUser()
  })

  it('verify anonymous user can open shared link', () => {
    const trimmedUrl = paymentLink.trim()
    cy.waitForAction(() => cy.visit(trimmedUrl))
  })

  it('verify anonymous user can fill account details and proceed to the booking payment page', () => {
    cy.get('.checkbox__icon').click({ multiple: true })
    cy.get('.input-group').eq(0).type(randomChars())
    cy.get('.vti__input.tel-input').type('+380937715047')
    cy.get('.input-group').eq(1).type(baseAsqDetails.financeEmail)
    cy.get('.input-group').eq(2).type(baseAsqDetails.fullCompanyName)
    cy.get('.input-group').eq(3).type(baseAsqDetails.fullAddress)
    cy.get('.ui-button.primary').last().click()
    cy.url().should('to.contain', 'booking/payment/')
  })

  it('should be navigate to payment system', () => {
    // Intercept the request to the Mollie payment URL
    cy.intercept('GET', 'https://www.mollie.com/checkout/select-method/*', {
      statusCode: 200,
      body: 'Mocked Mollie Payment Page',
    }).as('molliePayment')
    clickElement('button', 'booking.direct.request.summary.actions.continue')
    cy.wait('@molliePayment').its('response.statusCode').should('eq', 200)
  })
})

describe('Booking update process', () => {
  before(() => {
    cy.clearLocalStorage()
    loginUser(customerUser2)
    search.openSearchPage()
    // select space card with DIRECT booking type
    search.clickOnSearchResult(0)
  })

  it('verify user can setup a direct booking, then go to the checkout page and return back', () => {
    spaces.nextWeekBtn()
    spaces.pickerDayOption(4, '12:00', '16:00') // 4 hours, half-day price
    bookingPage.addAmountOfAttendees('2')
    bookingPage.verifySpacePrice(expectedSpacePrice)
    spaces.bookingNowBtn(true)
    clickElement('.ui-button', 'booking.details.edit.edit_booking')
    cy.get(bookingSelectors.dayPicker).should('not.be.empty')
  })
})

let bookingId: number
describe('Booking request cancellation', () => {
  before(() => {
    cy.clearLocalStorage()
    loginUser(customerUser3)
    cy.saveLocalStorage()
  })

  beforeEach(() => {
    cy.restoreLocalStorage()
  })

  it('verify user can create a booking request', () => {
    createBookingRequest(customerUser3, 1, false)
    cy.url().then((_bookingUrl) => {
      bookingId = Number(_bookingUrl.split('/')[4])
      bookingPage.openBooking(bookingId.toString())
      bookingPage.verifyCancelButtonIsVisible()
      shouldContain(
        bookingSelectors.bookingTimeLineListItem,
        'booking.details.timeline.customer_cancel_without_refund',
      )
      cy.get('.booking-info__links a').first().should('have.attr', 'href')
      cy.get('.booking-info__links a').last().should('have.attr', 'href')
    })
    logOutUser()
  })

  it('verify vendor can accept booking request', () => {
    cy.clearLocalStorage()
    loginExistingUser(vendorUser.email)
    bookingPage.openBooking(bookingId.toString())
    cy.get('.booking-cancel').should('be.visible')
    shouldContain(
      bookingSelectors.bookingTimeLineListItem,
      bookingSelectors.vendorCancelLocales,
    )
    bookingPage.clickAccept()
    bookingPage.verifyAccepted(customerUser3)
    bookingPage.payBooking(bookingId)
    bookingPage.verifyCancelButtonIsVisible()
    shouldContain(
      bookingSelectors.bookingTimeLineListItem,
      bookingSelectors.vendorCancelLocales,
    )
    logOutUser()
  })

  it('verify user can see updated booking timeline after approval', () => {
    cy.clearLocalStorage()
    loginExistingUser(customerUser3.email)
    bookingPage.openBooking(bookingId.toString())
    bookingPage.verifyCancelButtonIsVisible()
    cy.i18n('booking.details.timeline.customer_cancel_with_refund').then(
      (text) => {
        const splitText = text.split(' ')
        const partialText = splitText[splitText.length - 9]
        // TODO: Replace text splitting with regex to skip the dynamic cancellation duration text
        // const timeTermRegEx = /^.+\s\b\w+\b$/i  // this regex matches phrases like `7 days`, `30 minutes`
        cy.get(bookingSelectors.bookingTimeLineListItem).should(
          'to.contain',
          `${partialText}`,
        )
      },
    )
  })
})
