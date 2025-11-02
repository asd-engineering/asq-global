import spaceBody from '@/data/spaceBody'
import spaceBodyManual from '@/data/spaceBodyManual'
import { loginExistingUser, loginUser } from '@/chains/login'
import {
  customerProfileData,
  ProfileType,
  randomChars,
  vendorProfileData,
} from '@/data/base'
import createVenueWithSpace from '@/chains/createVenueWithSpace'
import search from '@/pages/search'
import searchSelectors from '@/selectors/search'
import spaces from '@/pages/spaces'
import bookingPage from '@/pages/booking'
import { shouldContain, shouldHaveText, startFresh } from '@/utils/common'
import bookingSelectors from '@/selectors/booking'
import emailsClient from '@/pages/emails'
import { baseAsqDetails } from '@/data/settings'

const customer: ProfileType = customerProfileData()
const vendor: ProfileType = vendorProfileData()

describe('Signup as a vendor and create 2 spaces, one with the post payment', () => {
  before(() => {
    startFresh()
  })

  it('should create 2 spaces', () => {
    loginUser(vendor)
    createVenueWithSpace(vendor.email, 'default', spaceBody, true) // space with post payment
    createVenueWithSpace(vendor.email, 'default', spaceBodyManual, false) // space without post payment
  })
})

describe('Space search', () => {
  before(() => {
    cy.clearLocalStorageSnapshot()
    loginUser(customer)
  })

  it('should be able to see the space with post payment in search results', () => {
    search.openSearchPage()
    cy.get(searchSelectors.spaceCard).should('have.length', 2)
    cy.get(searchSelectors.postpayLabel)
      .should('have.length', 1)
      .should('be.visible')
  })

  it('should be able to use post payment filter', () => {
    search.postPayFilterAvailability()
    search.openFilter('postPaymentBooking')
    search.verifyFilterResult(1)
    cy.get('.space-card').should('have.length', 1)
  })
})

describe('Post payment booking creation', () => {
  before(() => {
    loginExistingUser(customer.email)
    search.openSearchPage()
    search.clickOnSearchResult(0)
    emailsClient.clearEmails()
  })

  it('should be able to create post payment booking', () => {
    spaces.nextWeekBtn()
    spaces.nextWeekBtn()
    spaces.pickerDayOption()
    bookingPage.addAmountOfAttendees('2')
    spaces.bookingNowBtn(true)
    bookingPage.enterMeetingInfo()
    cy.i18n('booking.manual.request.form.payment_options.direct_payment').then(
      (text) => {
        cy.get('.payment-method-selector')
          .should('be.visible')
          .should('not.be.disabled')
          .should('contain', text)
      },
    )
    cy.get('#afterpay').click()
    cy.get('.form-input input')
      .eq(2)
      .fill(baseAsqDetails.fullCompanyName)
      .should('have.value', baseAsqDetails.fullCompanyName)
    cy.get('.form-input input')
      .eq(3)
      .fill(baseAsqDetails.fullAddress)
      .should('have.value', baseAsqDetails.fullAddress)
    cy.get('.form-input input')
      .eq(4)
      .fill(baseAsqDetails.cocNumber)
      .should('have.value', baseAsqDetails.cocNumber)
    cy.get('.ui-textarea').fill(randomChars())
    cy.get('.submit-button').should('not.be.disabled')
    bookingPage.clickContinueOnMeetingInfo()
    shouldContain(
      bookingSelectors.status,
      bookingSelectors.pendingStatusLocales,
    )
  })

  it(
    'should be able to receive booking request confirmation email as guest',
    {
      retries: 2,
    },
    () => {
      cy.i18n('email_engine.booking_request_created_for_customer').then(
        (loc) => {
          emailsClient.verifyEmailAPI(
            customer.email,
            loc.text.slice(0, 111),
            loc.title,
            false,
          )
        },
      )
    },
  )

  it(
    'should be able to receive booking request confirmation email as vendor',
    {
      retries: 2,
    },
    () => {
      cy.i18n('email_engine.booking_request_created_for_host').then((loc) => {
        emailsClient.verifyEmailAPI(
          vendor.email,
          loc.text.slice(0, 111),
          loc.title,
          false,
        )
      })
    },
  )
})

describe('Booking confirmation', () => {
  before(() => {
    cy.clearLocalStorageSnapshot()
    loginExistingUser(vendor.email)
    emailsClient.clearEmails()
  })

  it('should be able to accept booking request as a vendor', () => {
    bookingPage.openBooking('1')
    cy.get('.booking-info__labels .outline').should('have.length', 2)
    cy.get('.user-details').should('be.visible')
    cy.get('.user-details header').should('be.visible')
    cy.get('.user-details li').should('have.length', 5)
    bookingPage.clickAccept()
    shouldHaveText(
      bookingSelectors.paidStatus,
      'booking_summary.status.type.confirmed',
    )
  })

  it(
    'should be able to receive post payment approval email as guest',
    {
      retries: 2,
    },
    () => {
      cy.i18n('email_engine.post_payment_request_approved').then((loc) => {
        emailsClient.verifyEmailAPI(
          customer.email,
          loc.text.slice(0, 111),
          loc.title,
          false,
        )
      })
    },
  )

  it(
    'should be able to receive post payment confirmation email as guest',
    {
      retries: 2,
    },
    () => {
      cy.i18n('email_engine.order_paid.title').then((text: string) => {
        emailsClient.verifyEmailAPI(customer.email, text, text, false)
      })
    },
  )

  // TODO: Fix backend to send the email
  it.skip(
    'should be able to receive post payment confirmation email as vendor',
    {
      retries: 2,
    },
    () => {
      cy.i18n('email_engine.post_payment_confirmation_for_host.title').then(
        (text: string) => {
          emailsClient.verifyEmailAPI(vendor.email, text, text, false)
        },
      )
    },
  )
})

describe('Proof of Payment', () => {
  before(() => {
    cy.clearLocalStorageSnapshot()
    emailsClient.clearEmails()
    bookingPage.passBooking(1)
  })

  it('should be able to pay the passed booking as a vendor', () => {
    loginExistingUser(vendor.email)
    bookingPage.openBooking('1')
    cy.get('.user-details').should('be.visible')
    shouldHaveText(
      bookingSelectors.paidStatus,
      'booking_summary.status.type.passed',
    )
    bookingPage.checkPaymentButtonVisibility(true)
    bookingPage.checkBookingTimelineVisibility()
    bookingPage.payBooking(1)
    bookingPage.openBooking('1')
    shouldHaveText(
      bookingSelectors.paidStatus,
      'booking_summary.status.type.passed',
    )
    bookingPage.checkPaymentButtonVisibility(false)
    bookingPage.checkBookingTimelineVisibility()
  })

  it(
    'should be able to receive the proof of payment email as vendor',
    {
      retries: 2,
    },
    () => {
      cy.i18n('email_engine.proof_of_payment.title').then((text) => {
        emailsClient.verifyEmailAPI(vendor.email, text, text, false)
      })
    },
  )
})
