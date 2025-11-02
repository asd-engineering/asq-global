import { loginExistingUser } from '@/chains/login'
import {
  customerProfileData,
  ProfileType,
  vendorProfileData,
} from '@/data/base'
import bookingPage from '@/pages/booking'
import searchPage from '@/pages/search'
import addTwoSpaces from '@/utils/createTwoSpacesForSearch'
import emailsClient from '@/pages/emails'
import notificationsPage from '@/pages/notifications'
import settingsPage from '@/pages/Settings'
import { backendUrl } from '@/utils/getConfig'
import {
  clickElement,
  shouldBeVisible,
  startFresh,
  shouldContain,
} from '@/utils/common'
import spaces from '@/pages/spaces'

const vendor: ProfileType = vendorProfileData()
const customer: ProfileType = customerProfileData()
const customer2: ProfileType = customerProfileData()
let accessToken: string
let customerEmail: string
let accessToken2: string
let customerEmail2: string

describe('Initial organisation rating', () => {
  before(() => {
    startFresh()
    addTwoSpaces(vendor, false)
  })

  it('verify initial organisation rating is 5 stars', () => {
    searchPage.openSearchPage()
    searchPage.clickOnSearchResult(0)
    spaces.verifyRatingStars(5)
  })
})

describe('Booking cancellation (direct, paid)', () => {
  before(() => {
    cy.getTokenAndEmail(customer).then((result) => {
      accessToken = result.access_token
      customerEmail = result.email

      // make paid direct booking via API
      bookingPage.createBookingWithAPI(
        accessToken,
        customerEmail,
        '10:00',
        '14:00',
        1,
        true,
      )
    })

    // allow paid booking cancellation for vendor using API
    cy.request({
      method: 'GET',
      url: `${backendUrl}/qa/account/permissions?allowedCancellation=true&account_id=1`,
      failOnStatusCode: false,
    }).then((resp) => {
      expect(resp.status).to.eq(200)
    })

    loginExistingUser(vendor.email)
  })

  it('verify booking cancellation by vendor does not affect organisation rating', () => {
    bookingPage.openBooking('1')
    bookingPage.cancelBookingAsVendor()

    searchPage.openSearchPage()
    searchPage.clickOnSearchResult(0)
    spaces.verifyRatingStars(5)
  })
})

describe('Booking request decline (request, unpaid)', () => {
  before(() => {
    // make unpaid booking request via API
    bookingPage.createBookingWithAPI(
      accessToken,
      customerEmail,
      '15:00',
      '19:00',
      2,
      false,
      true,
    )
    loginExistingUser(vendor.email)
  })

  it('verify declined unpaid booking request by vendor does not affect organisation rating', () => {
    bookingPage.openBooking('2')
    bookingPage.clickDecline()
    bookingPage.verifyDeclined(customer)

    searchPage.openSearchPage()
    searchPage.clickOnSearchResult(0)
    spaces.verifyRatingStars(5)
  })
})

describe('Booking request expiration', () => {
  before(() => {
    // make unpaid booking request
    bookingPage.createBookingWithAPI(
      accessToken,
      customerEmail,
      '15:00',
      '19:00',
      2,
      false,
      true,
    )

    // force set booking as expired (as if vendor ignored it)
    bookingPage.expireBooking(3)
  })

  it('verify rating loses a star after booking request expiration', () => {
    searchPage.openSearchPage()
    searchPage.clickOnSearchResult(0)
    spaces.verifyRatingStars(4)
  })
})

describe('Critical rating', () => {
  before(() => {
    // make 2 unpaid booking requests and force set them as expired

    // eslint-disable-next-line no-plusplus
    for (let i = 0; i < 3; i++) {
      const expireValue = 4 + i
      bookingPage.createBookingWithAPI(
        accessToken,
        customerEmail,
        '15:00',
        '19:00',
        2,
        false,
        true,
      )
      bookingPage.expireBooking(expireValue)
    }
    loginExistingUser(customer.email)
  })

  it('verify user can see warning modal when visiting a space page with low rating', () => {
    searchPage.openSearchPage()
    searchPage.clickOnSearchResult(0)
    cy.get('.modal-popup').should('be.visible')
    shouldBeVisible('h1', 'space.low_rating_modal.title')
    clickElement('span', 'space.low_rating_modal.button_text', true)
    cy.get('.modal-popup').should('not.exist')
    spaces.verifyRatingStars(1)
  })

  it('verify vendor receives a notification and email with warning', () => {
    loginExistingUser(vendor.email)
    notificationsPage.selectNotificationMenu()

    cy.i18n('email_engine.organisation_rating_critical.title').then((text) => {
      emailsClient.verifyEmailAPI(vendor.email, text, text, true)
    })
  })
})

describe('Rating increasing after request approval', () => {
  before(() => {
    // make unpaid booking request
    bookingPage.createBookingWithAPI(
      accessToken,
      customerEmail,
      '15:00',
      '19:00',
      2,
      false,
      true,
    )
    loginExistingUser(vendor.email)
  })

  it('verify organisation rating increases after booking request approval by vendor', () => {
    bookingPage.openBooking('7')
    bookingPage.clickAccept()
    bookingPage.verifyAccepted(customer)
    searchPage.openSearchPage()
    searchPage.clickOnSearchResult(0)
    spaces.verifyRatingStars(2)
  })
})

describe('Rating increasing after successful booking', () => {
  before(() => {
    cy.getTokenAndEmail(customer2).then((result) => {
      accessToken2 = result.access_token
      customerEmail2 = result.email

      // make paid booking and force set it as passed
      bookingPage.createBookingWithAPI(
        accessToken2,
        customerEmail2,
        '09:00',
        '13:00',
        1,
        true,
      )
      bookingPage.preparePayout(8)
    })
  })

  it('verify organisation rating increases after successful booking', () => {
    searchPage.openSearchPage()
    searchPage.clickOnSearchResult(0)
    spaces.verifyRatingStars(3)
  })
})

describe('Zero rating', () => {
  before(() => {
    // create 2 unpaid booking requests and force set them as expired

    // eslint-disable-next-line no-plusplus
    for (let i = 0; i < 3; i++) {
      const expireValue = 9 + i
      bookingPage.createBookingWithAPI(
        accessToken2,
        customerEmail2,
        '12:00',
        '14:00',
        2,
        false,
        true,
      )
      bookingPage.expireBooking(expireValue)
    }
  })

  it('verify vendor locations are de-activated and not listed after rating became 0', () => {
    searchPage.openSearchPage()
    searchPage.verifyEmptySearch()
  })

  it(
    'verify vendor receives an email about de-activation',
    {
      retries: 2,
    },
    () => {
      cy.i18n('email_engine.organisation_banned.title').then((text) => {
        emailsClient.verifyEmailAPI(vendor.email, text, text, true)
      })
    },
  )
})

describe('Space activation with rating 0', () => {
  before(() => {
    loginExistingUser(vendor.email)
  })

  it('verify vendor is unable to activate space with rating 0', () => {
    cy.visit('vendor/venue/1/space/1/details')
    settingsPage.verifyDeactivated()
    settingsPage.clickAction('activate')
    settingsPage.confirmAction()
    shouldContain(
      '.toast-message',
      'common.errors.onboarding.space_activation_not_allowed',
    )
  })

  it('verify vendor receives a notification about contacting support', () => {
    notificationsPage.selectNotificationMenu()
    cy.i18n('notifications.action.type.organisation_banned').then((text) => {
      cy.get('.action-notification__heading > p')
        .should('to.contain', text)
        .first()
        .click()
    })
  })

  it('verify vendor is redirected to support chat on notification click', () => {
    settingsPage.verifySupportChatOpen()
  })
})
