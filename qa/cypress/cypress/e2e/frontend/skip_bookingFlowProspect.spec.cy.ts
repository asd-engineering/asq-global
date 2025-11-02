import {
  customerProfileData,
  vendorProfileData,
  randomChars,
} from '@/data/base'
import createVenueWithSpaceAndActivate from '@/utils/steps/createVenueWithSpaceAndActivate'
import { loginExistingUser, loginUser } from '@/chains/login'
import search from '@/pages/search'
import spaces from '@/pages/spaces'
import bookingPage from '@/pages/booking'
import spaceBody from '@/data/spaceBody'
import notifications from '@/pages/notifications'
import homePage from '@/pages/home'
import settingsPage from '@/pages/Settings'
import notificationsSelectors from '@/selectors/notifications'
import profile from '@/pages/profile'
import venueDetailsPage from '@/pages/venueDetails'
import emailsClient from '@/pages/emails'
import cityFilterSelectors from '@/selectors/cityFilter'
import organisationDetailsPage from '@/pages/organisationDetails'
import forms from '@/pages/forms'
import { backendUrl } from '@/utils/getConfig'
import {
  clickElement,
  getTextareaByPlaceholder,
  shouldHaveText,
  startFresh,
} from '@/utils/common'
import bookingSelectors from '@/selectors/booking'

const customer = customerProfileData()
const vendor = vendorProfileData()
const spaceID = 1

const verifyEmail = (email: string, title: string) => {
  cy.i18n(title).then((text) => {
    emailsClient.verifyEmailAPI(email, text, text, false)
  })
}

const makeSpaceAsProspect = () => {
  cy.request({
    method: 'GET',
    url: `${backendUrl}/qa/query/make_prospect_space?space_id=${spaceID}`,
  }).then((resp) => {
    expect(resp.status).to.eq(200)
  })
}

describe('Location creation', () => {
  before(() => {
    startFresh()
  })

  it('should be able to signup as a vendor and create a space', () => {
    createVenueWithSpaceAndActivate(vendor, 'default', spaceBody, false, true)
  })

  it('make space prospect in the database', () => {
    makeSpaceAsProspect()
  })
})

describe('Prospect space booking creation by a guest', () => {
  before(() => {
    cy.clearLocalStorage()
    loginUser(customer)
  })

  it('should be able to find a space', () => {
    search.openSearchPage()
    search.clickOnSearchResult(0)
  })

  it('should be able to book a space', () => {
    spaces.nextWeekBtn()
    spaces.nextWeekBtn()
    spaces.nextWeekBtn()
    spaces.pickerDayOption(2, '12:00', '16:00')
    bookingPage.addAmountOfAttendees('2')
    cy.get('.book-now-button').click()
    bookingPage.verifyProspectConfirmationText()
    bookingPage.confirmBookingProspect()
    cy.url().should('contain', '/booking/')
  })

  it('should be able to fill booking info and complete booking', () => {
    bookingPage.enterMeetingInfo()
    bookingPage.checkLocationRules()
    bookingPage.clickContinueOnMeetingInfo()
  })
})

describe('Notifications verification by a vendor', () => {
  before(() => {
    cy.clearLocalStorage()
    cy.intercept('GET', '1280720.jpeg', 'image/jpeg').as('uploadImage')
    cy.intercept('GET', 'meetingRoom.jpeg', 'image/jpeg').as('uploadImage')
    cy.intercept('GET', 'meetingRoom1.jpeg', 'image/jpeg').as('uploadImage')
    loginExistingUser(vendor.email)
  })

  beforeEach(() => {
    cy.restoreLocalStorage()
  })

  afterEach(() => {
    // This will ensure a snapshot of localstorage is passed on to the next test
    cy.saveLocalStorage()
  })

  it('should be able to see prospect notifications', () => {
    notifications.selectNotificationMenu()
    notifications.verifyNotificationReceived(6)
  })

  it('should be able to submit the prospect request', () => {
    cy.get('.countdown-timer').should('be.visible')
    notifications.selectBookingNotification(1)
    clickElement(
      bookingSelectors.decisionActions,
      'booking.manual.request.summary.actions.claim_button',
    )
    cy.get(bookingSelectors.userDetailsContact)
      .last()
      .should('to.contain', customer.phone)
    cy.get(bookingSelectors.userDetailsContact)
      .first()
      .should('to.contain', customer.email)
    shouldHaveText(
      bookingSelectors.paidStatus,
      'booking_summary.status.type.confirmed',
    )
  })

  it(
    'should be able to receive prospect emails',
    {
      retries: 2,
    },
    () => {
      verifyEmail(
        vendor.email,
        notificationsSelectors.requestApproveHostEmailLocales,
      )
    },
  )

  it('should be able to update payout details', () => {
    loginExistingUser(vendor.email)
    homePage.openHomePage()
    homePage.clickNotifications()
    notifications.verifyNotificationReceived(6)
    notifications.clickNotificationCard(notificationsSelectors.payoutDetails)
    profile.fillInIBANNumber()
    clickElement('.ui-button', 'profile.payout_page.validate')
    homePage.clickNotifications()
  })

  it('should be able to update organisation details', () => {
    homePage.clickNotifications()
    notifications.clickNotificationCard(
      notificationsSelectors.organisationDetails,
    )
    organisationDetailsPage.changeVATRate('none')
    profile.saveChanges()
    cy.visit('notifications')
  })

  it('should be able to update venue details', () => {
    homePage.clickNotifications()
    notifications.clickNotificationCard(notificationsSelectors.locationDetails)
    cy.visit('vendor/venue/1/details')
    venueDetailsPage.enterMoreInfo(randomChars())
    forms.uploadImage('1280720.jpeg')
    forms.uploadImage('meetingRoom.jpeg')
    forms.uploadImage('meetingRoom1.jpeg')
    cy.wait(500) // eslint-disable-line cypress/no-unnecessary-waiting
    profile.saveChanges()
    cy.visit('notifications')
  })

  it('should be able to update space details', () => {
    homePage.clickNotifications()
    cy.get('[href="/vendor/venue/1/space/1/details"] > .action-notification')
      .contains('Werk je')
      .should('exist')
      .click()
    settingsPage.checkSpaceNameInputHasValue(spaceBody.internal_name)
    settingsPage.enterNewSpaceDescription(randomChars())
    forms.uploadImage('1280720.jpeg')
    forms.uploadImage('meetingRoom.jpeg')
    forms.uploadImage('meetingRoom1.jpeg')
    cy.wait(500) // eslint-disable-line cypress/no-unnecessary-waiting
    settingsPage.saveChanges(false)
    cy.visit('notifications')
  })

  it.skip('should be able to activate space again', () => {
    homePage.clickNotifications()
    cy.syncSpaceCalendar('1').then(() => {
      notifications.clickSpaceActivationNotification()
      settingsPage.clickAction('activate')
      settingsPage.confirmAction()
      settingsPage.verifyActivated()
      settingsPage.verifyDeactivateSpaceButtonExists()
    })
  })
})

describe('Visible space in search', () => {
  it('should be able to find space as a guest after re-activation', () => {
    search.openSearchPage()
    search.clickOnSearchResult(0)
    cy.url().should(
      'contain',
      'huge-palace-with-stuuning-view-at-sightseeing-location',
    )
  })
})

describe('Prospect request decline', () => {
  before(() => {
    startFresh()
  })

  it('should be able to create a space as a vendor', () => {
    createVenueWithSpaceAndActivate(vendor, 'default', spaceBody, false, true)
  })

  it('make space prospect in the database', () => {
    makeSpaceAsProspect()
  })
})

describe('Decline prospect request and do not opt out', () => {
  before(() => {
    cy.clearLocalStorage()
    loginUser(customer)
  })

  it('should be able to book the space', () => {
    search.openSearchPage()
    search.clickOnSearchResult(0)
    spaces.nextWeekBtn()
    spaces.nextWeekBtn()
    spaces.nextWeekBtn()
    spaces.pickerDayOption(2, '12:00', '16:00')
    bookingPage.addAmountOfAttendees('2')
    cy.get('.book-now-button').click()
    bookingPage.verifyProspectConfirmationText()
    bookingPage.confirmBookingProspect()
    cy.url().should('contain', '/booking/')
    bookingPage.enterMeetingInfo()
    bookingPage.checkLocationRules()
    bookingPage.clickContinueOnMeetingInfo()
  })

  it(
    'should be able to receive email as a guest',
    {
      retries: 2,
    },
    () => {
      verifyEmail(
        customer.email,
        notificationsSelectors.requestApproveCustomerEmailLocales,
      )
    },
  )

  it('should be able to decline booking request and keep receiving future requests', () => {
    loginExistingUser(vendor.email)
    homePage.clickNotifications()
    notifications.selectBookingNotification(1)
    clickElement(
      bookingSelectors.decisionActions,
      'booking.manual.request.summary.actions.decline_button',
    )
    cy.get('.modal__popup').should('be.visible')
    clickElement(
      '.prospect-decline-confirmation-modal_buttons .primary',
      'booking.details.cancel.confirmation.decline_and_keep_receiving',
    )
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
    bookingPage.verifyDeclined(customer)
  })

  it('should be still able to see the space as a guest', () => {
    loginExistingUser(customer.email)
    search.openSearchPage()
    cy.get(cityFilterSelectors.spaceCard).should(($list) => {
      expect($list).to.have.length.at.least(1)
      expect($list).to.have.length.at.most(18)
    })
  })
})

describe('Decline prospect request and do opt out', () => {
  before(() => {
    cy.clearLocalStorage()
  })

  it('should be able to book the space', () => {
    loginExistingUser(customer.email)
    search.openSearchPage()
    search.clickOnSearchResult(0)
    spaces.nextWeekBtn()
    spaces.nextWeekBtn()
    spaces.nextWeekBtn()
    spaces.pickerDayOption(2, '12:00', '16:00')
    bookingPage.addAmountOfAttendees('2')
    cy.get('.book-now-button').click()
    bookingPage.verifyProspectConfirmationText()
    bookingPage.confirmBookingProspect()
    cy.url().should('contain', '/booking/')
    bookingPage.enterMeetingInfo()
    bookingPage.checkLocationRules()
    bookingPage.clickContinueOnMeetingInfo()
  })

  it('should be able to receive new booking request as a vendor and decline it with opt out', () => {
    loginExistingUser(vendor.email)
    notifications.selectNotificationMenu()
    notifications.selectBookingNotification(2)
    clickElement(
      bookingSelectors.decisionActions,
      'booking.manual.request.summary.actions.decline_button',
    )
    cy.get('.modal__popup').should('be.visible')
    clickElement(
      '.prospect-decline-confirmation-modal_buttons .accent',
      'booking.details.cancel.confirmation.decline_and_opt_out',
    )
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
    bookingPage.verifyDeclined(customer)
  })

  it(
    'should be able to receive opt out email as a vendor',
    {
      retries: 2,
    },
    () => {
      verifyEmail(
        vendor.email,
        notificationsSelectors.prospectRequestUnsubscribedHostEmailLocales,
      )
    },
  )

  it('should not be able to find a space as a guest', () => {
    search.openSearchPage()
    search.verifyEmptySearch()
  })
})
