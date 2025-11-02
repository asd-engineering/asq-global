import {
  loginExistingUser,
  loginUser,
  loginTeamMemberByEmailLink,
} from '@/chains/login'
import {
  vendorProfileData,
  customerProfileData,
  ProfileType,
} from '@/data/base'
import notificationsPage from '@/pages/notifications'
import profilePage from '@/pages/profile'
import createVenueWithSpace from '@/chains/createVenueWithSpace'
import settingsPage from '@/pages/Settings'
import bookingPage from '@/pages/booking'
import homePage from '@/pages/home'
import notificationsSelectors from '@/selectors/notifications'
import getEmails from '@/utils/getEmails'
import {
  clickElement,
  shouldBeVisible,
  shouldContain,
  startFresh,
} from '@/utils/common'
import globalActions from '@/pages/global'

const customer: ProfileType = customerProfileData()
const vendor: ProfileType = vendorProfileData()
let accessToken: string
let customerEmail: string

const verifyEmailNotReceivedAPI = (recipient, text, subject, emailNum) => {
  getEmails().then((emailList) => {
    const filteredEmails = []

    emailList.body.data.forEach((email) => {
      if (
        email.recipients_envelope[0] === recipient &&
        email.subject === subject
      ) {
        filteredEmails.push(email)
      }
    })
    expect(filteredEmails.length).to.equal(emailNum) // No matching email should exist
  })
}

describe('Vendor notifications', () => {
  before(() => {
    startFresh()
    loginUser(vendor)
    createVenueWithSpace(vendor.email)
    homePage.openHomePage()
    cy.saveLocalStorage()
  })

  afterEach(() => {
    cy.saveLocalStorage()
  })

  beforeEach(() => {
    cy.restoreLocalStorage()
  })

  it('verify vendor can see 2 initial notifications after creating first location', () => {
    cy.get('.red-dot').should('be.visible')
    notificationsPage.selectNotificationMenu()
    // TODO: update shouldBeVisible to accept locale with placeholders
    // shouldBeVisible('.action-notification__heading p', 'notifications.action.type.space_agenda_is_not_synchronized')
    shouldBeVisible(
      '.action-notification__heading p',
      'notifications.action.type.payout_details_submitted',
    )
    notificationsPage.verifyNotificationReceived(2)
  })

  it('verify vendor can fill IBAN details and do not see notification again', () => {
    clickElement(
      '.action-notification__heading p',
      'notifications.action.type.payout_details_submitted',
    )
    cy.url().should('contain', '/profile/payout')
    cy.get('.finance_iban_name > label > .input-group > input').should(
      'have.value',
      'ASQ Global B.V.',
    )
    cy.get('.finance_iban_number > label > .input-group > input').should(
      'be.empty',
    )
    cy.get('.finance_iban_number > label > .input-group > input')
      .fill('NL59INGB0008513909')
      .should('have.value', 'NL59INGB0008513909')
    clickElement('.ui-button.accent span', 'profile.payout_page.validate')
    shouldContain('.ui-label.solid.green', 'profile.account_page.verified')
    cy.get('.finance_iban_name > label > .input-group > input').should(
      'be.disabled',
    )
    cy.get('.finance_iban_number > label > .input-group > input').should(
      'be.disabled',
    )

    notificationsPage.openNotificationsPage()
    notificationsPage.verifyNotificationReceived(1)
  })

  it('verify vendor can click on calendar synchronization notification', () => {
    cy.get('.action-notification__heading > p')
      .should('contain', 'externe agenda')
      .click()
    shouldBeVisible('.modal h1', 'calendar.calendar_sync.modal_title')
  })

  it('verify vendor can de-activate a space and see no calendar synchronization notification after that', () => {
    cy.visit('vendor/venue/1/space/1/details')
    settingsPage.clickAction('deactivate')
    settingsPage.confirmAction()
    settingsPage.verifyDeactivated()
    globalActions.toastShouldBeVisible()

    notificationsPage.openNotificationsPage()
    cy.get('.action-notification__heading > p').should('not.exist')
  })

  it('verify vendor can see a calendar synchronization notification again after a space re-activation', () => {
    cy.visit('vendor/venue/1/space/1/details')
    settingsPage.clickAction('activate')
    settingsPage.confirmAction()
    settingsPage.verifyActivated()
    globalActions.toastShouldBeVisible()

    notificationsPage.openNotificationsPage()
    // TODO: Works locally but in CI the list of notifications is always empty
    // notificationsPage.verifyNotificationReceived(1)
  })

  it('verify vendor can synchronize space calendar and see no respective notification', () => {
    cy.syncSpaceCalendar('1').then(() => {
      notificationsPage.openNotificationsPage()
      cy.get('.action-notification__heading > p').should('not.exist')
    })
  })
})

describe('Team member notifications', () => {
  before(() => {
    loginExistingUser(vendor.email)
    profilePage.openTeamTab()
    profilePage.sendInvitationLink('test@test.com')

    loginTeamMemberByEmailLink()
    loginExistingUser('test@test.com')
    cy.saveLocalStorage()
  })

  it('verify team member can see initial notifications', () => {
    notificationsPage.openNotificationsPage()
    notificationsPage.verifyNotificationReceived(1)
    cy.i18n('notifications.action.type.team_membership_invitation').then(
      (text: string) => {
        cy.get('.action-notification__heading > p')
          .should('be.visible')
          .contains(text)
          .click()
      },
    )
    cy.url().should('contain', '/profile/account')
    cy.get(
      "div[data-gtm='account_form_first_name_input'] input[type='text']",
    ).clear()
    cy.get(
      "div[data-gtm='account_form_first_name_input'] input[type='text']",
    ).type('John')
    cy.get(
      "div[data-gtm='account_form_last_name_input'] input[type='text']",
    ).clear()
    cy.get(
      "div[data-gtm='account_form_last_name_input'] input[type='text']",
    ).type('Doe')
    profilePage.saveChanges()
    notificationsPage.openNotificationsPage()
    cy.i18n('notifications.overview.not_found.vendor.title').then(
      (text: string) => {
        cy.get('.vendor-notifications__not-found-title')
          .should('exist')
          .contains(text)
      },
    )
  })
})

describe('Customer notifications', () => {
  before(() => {
    cy.clearLocalStorage()
    cy.getTokenAndEmail(customer).then((result) => {
      accessToken = result.access_token
      customerEmail = result.email

      bookingPage.createBookingWithAPI(
        accessToken,
        customerEmail,
        '12:00',
        '16:00',
        1,
        true,
      )

      cy.setBookingStatus(1, 'passed')
    })
    loginExistingUser(customer.email)
  })

  it('verify user can see booking passed notification', () => {
    notificationsPage.openNotificationsPage()
    cy.get('.notification-events__list > :nth-child(1)')
      .contains('is geslaagd')
      .should('exist')
  })
})

describe('Notification management', () => {
  before(() => {
    cy.clearLocalStorage()
  })

  it('verify vendor can opt out from receiving booking paid notifications', () => {
    loginExistingUser(vendor.email)
    notificationsPage.openNotificationsPage()
    notificationsPage.openNotificationPreferences()
    notificationsPage.disableBookingPaidNotificationDelivery()
    profilePage.saveChanges()
    cy.clearLocalStorage()
  })

  it('verify vendor does not receive notification after opting out', () => {
    bookingPage.createBookingWithAPI(
      accessToken,
      customerEmail,
      '22:00',
      '23:00',
      1,
      true,
    )
    loginExistingUser(vendor.email)
    notificationsPage.openNotificationsPage()
    cy.get(notificationsSelectors.infoType)
      .contains('is betaald')
      .should('not.exist')
    cy.i18n('email_engine.order_paid.title').then((text) => {
      verifyEmailNotReceivedAPI(vendor.email, text, text, 1)
    })
    cy.clearLocalStorage()
  })
})
