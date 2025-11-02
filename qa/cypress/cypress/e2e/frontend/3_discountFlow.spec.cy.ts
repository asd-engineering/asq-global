import {
  customerProfileData,
  vendorProfileData,
  ProfileType,
} from '@/data/base'
import createVenueWithSpaceAndActivate from '@/utils/steps/createVenueWithSpaceAndActivate'
import { loginExistingUser, loginUser } from '@/chains/login'
import search from '@/pages/search'
import bookingPage from '@/pages/booking'
import spaceBody from '@/data/spaceBody'
import spacesPage from '@/pages/spaces'
import homePage from '@/pages/home'
import {
  clickElement,
  replaceDotWithComma,
  roundPrice,
  startFresh,
} from '@/utils/common'
import notificationsPage from '@/pages/notifications'
import { defaultServiceFee } from '@/data/settings'
import bookingSelectors from '@/selectors/booking'

function verifyCurrentSpacePrice(expectedPrice: string) {
  const localizedPrice = replaceDotWithComma(expectedPrice)
  cy.get('.list-item__options')
    .first()
    .should('to.contain', `${localizedPrice}`)
}

function verifyDiscountButtonTextAndDisableDiscount() {
  cy.i18n('customer.space.book_preview.discount_remove').then((text) => {
    cy.get('.social-discount-content-label')
      .should('to.contain', text.split(' ')[0])
      .click()
  })
}

type discountDetailsType = {
  half_day_advertised_price: number
  half_day_price_with_discount: number
  discount_percentage: number
  discount_amount: number
}

const vendor: ProfileType = vendorProfileData()
const customer: ProfileType = customerProfileData()
const discountDetails: discountDetailsType = {
  half_day_advertised_price: 0,
  half_day_price_with_discount: 0,
  discount_percentage: 0,
  discount_amount: 0,
}

discountDetails.half_day_advertised_price = roundPrice(
  (100.0 * (100 + defaultServiceFee)) / 100,
)
discountDetails.half_day_price_with_discount = roundPrice(
  discountDetails.half_day_advertised_price * 0.95,
)
discountDetails.discount_percentage = 5
discountDetails.discount_amount = roundPrice(
  discountDetails.half_day_advertised_price * 0.05,
)

describe('Signup as a vendor and create a space', () => {
  before(() => {
    startFresh()
  })

  it('should create a space', () => {
    spaceBody.half_day_price = 100.0
    discountDetails.half_day_advertised_price = roundPrice(
      (100.0 * (100 + defaultServiceFee)) / 100,
    ) // price + service fee
    spaceBody.has_discount = true
    spaceBody.discount_percentage = 5
    discountDetails.half_day_price_with_discount = roundPrice(
      discountDetails.half_day_advertised_price * 0.95,
    )
    discountDetails.discount_amount = roundPrice(
      discountDetails.half_day_advertised_price * 0.05,
    )

    // create space with DIRECT booking type
    createVenueWithSpaceAndActivate(vendor, 'default', spaceBody, false, true)
    loginUser(customer)
  })
})

describe('Discount flow', () => {
  it('should be able to apply for a discount as a customer', () => {
    loginExistingUser(customer.email)
    search.openSearchPage()
    search.clickOnSearchResult(0)
    spacesPage.nextWeekBtn()
    spacesPage.pickerDayOption(2, '9:00', '13:00')
    bookingPage.addAmountOfAttendees('2')
    verifyCurrentSpacePrice(`${discountDetails.half_day_advertised_price}`)
    cy.get('.social-discount-content').should('be.visible')
    bookingPage.requestDiscount(spaceBody.discount_percentage ?? 0)
    bookingPage.checkDiscountRulesVisibility()
    verifyCurrentSpacePrice(`${discountDetails.half_day_advertised_price}`)
    bookingPage.applyDiscount(false)
    verifyCurrentSpacePrice(`${discountDetails.half_day_advertised_price}`)
    bookingPage.requestDiscount(spaceBody.discount_percentage ?? 0)
    bookingPage.checkDiscountRulesVisibility()
    bookingPage.applyDiscount(true)
    cy.get(bookingSelectors.discountValue).should(
      'contain',
      `${spaceBody.discount_percentage ?? 0}`,
    )
    bookingPage.verifyDiscountTotal(discountDetails.discount_amount.toString())
    verifyCurrentSpacePrice(`${discountDetails.half_day_price_with_discount}`)
    verifyDiscountButtonTextAndDisableDiscount()
    verifyCurrentSpacePrice(`${discountDetails.half_day_advertised_price}`)
    cy.get('.social-discount-content-label').should(
      'to.contain',
      `${spaceBody.discount_percentage ?? 0}`,
    )
    cy.get(bookingSelectors.discountValue).should('not.exist')
    bookingPage.requestDiscount(spaceBody.discount_percentage ?? 0)
    bookingPage.applyDiscount(true)
    verifyCurrentSpacePrice(`${discountDetails.half_day_price_with_discount}`)
    spacesPage.bookingNowBtn(false)
    spacesPage.acceptBookingRequestConfirmation()
    bookingPage.verifyDiscountTotal(`${discountDetails.discount_amount}`)
    bookingPage.enterMeetingInfo()
    bookingPage.clickContinueOnMeetingInfo()
    clickElement(
      'button.ui-button',
      'booking.manual.request.summary.actions.details',
    )
  })

  it('should be able to observe the discount request in the booking summary details page as a vendor', () => {
    homePage.openHomePage()
    loginExistingUser(vendor.email)
    homePage.clickNotifications()
    notificationsPage.clickBookingRequestAction()

    // Verify discount list item is present in the summary
    cy.get('.discount-list-item').should('be.visible')
    cy.get(
      '.discount-list-item > .booking-details-summary__price > p > strong',
    ).should('contain', `${spaceBody.discount_percentage ?? 0}`)
    cy.get(
      '.discount-list-item > .booking-details-summary__price > :nth-child(2)',
    ).should('contain', replaceDotWithComma(discountDetails.discount_amount))
  })
})
