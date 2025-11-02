import notificationsSelectors from '@/selectors/notifications'
import { clickElement, getElement } from '@/utils/common'

const verifyNotification = (status: string, n = 0) => {
  cy.i18n('notifications.notification.title').then((text: string) => {
    cy.get(notificationsSelectors.notificationInfo)
      .eq(n)
      .should('to.contain', text)
  })
  cy.get(notificationsSelectors.bookingID).eq(n).should('to.contain', 'ID 1')
  cy.get(notificationsSelectors.infoType)
    .eq(n)
    .should('to.contain', status.split(' ').pop())
}

export default {
  openNotificationsPage: () => {
    cy.waitForAction(() => cy.visit('/notifications'))
  },
  clickBookingRequestAction: () => {
    cy.get('.action-notification__booking-id').click()
  },
  clickNotificationCard: (notification: string) => {
    getElement(notificationsSelectors.action, notification)
      .should('be.visible')
      .click()
  },
  clickSpaceActivationNotification: () => {
    cy.get('.notification-events__list > :nth-child(1)')
      .contains('Activeer je ruimte')
      .should('exist')
      .click()
  },
  disableBookingPaidNotificationDelivery: () => {
    clickElement(
      '.label-text-title',
      'notifications.manage_notifications.events_description.order_paid',
    )
  },
  openNotificationPreferences: () => {
    clickElement(
      '.ui-button',
      'notifications.manage_notifications.manage_notifications',
    )
    cy.url().should('contain', 'profile/notifications')
  },
  selectBookingNotification: (id: number) => {
    cy.get(notificationsSelectors.actionBookingID)
      .first()
      .should('to.contain', `ID ${id}`)
      .click()
  },
  selectNotificationMenu: () => {
    cy.waitForAction(() =>
      // eslint-disable-next-line cypress/no-force
      cy.get('.menu-link__notifications').click({ force: true }),
    )
    cy.url().should('contain', '/notifications')
  },
  verifyBookingNotification: (status = 'been approved') => {
    getElement(
      notificationsSelectors.headerTitle,
      'notifications.overview.title',
    )
      .siblings('span')
      .should('have.text', '1')
    cy.get(notificationsSelectors.notificationBlock)
      .its('length')
      .should('to.equal', 1)
    verifyNotification(status)
  },
  verifyNotification,
  verifyNotificationReceived: (counter: number) => {
    cy.get('.notification-events-header__counter', {
      timeout: 2000,
    }).contains(counter)
  },
  verifyTwoNotifications: () => {
    cy.i18n('notifications.notification.type.direct_booking_created').then(
      (text: string) => {
        verifyNotification(text, 1)
      },
    )
    cy.i18n('notifications.notification.type.order_paid').then((text) => {
      verifyNotification(text)
    })
    cy.get(notificationsSelectors.notificationBlock)
      .its('length')
      .should('to.equal', 2)
  },
}
