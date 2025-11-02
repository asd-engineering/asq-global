import mainPageSelectors from '@/selectors/mainPage'
import { clickElement } from '@/utils/common'

export default {
  checkLocationTabItemsVisible: () => {
    cy.get(mainPageSelectors.subTabMenuItem)
      .should('exist')
      .should('be.visible')
  },
  clickNotifications: () => {
    clickElement('.menu-link > div', 'header.link_label_notifications')
  },
  clickOnFavoriteSpaces: () => {
    cy.waitForAction(() =>
      clickElement('.menu-link__favorites', 'header.link_label_favorites'),
    )
    cy.url().should('contain', '/favorites')
  },
  closeMenu: () => {
    cy.get('.fa-solid.fa-xmark.fa-lg').click()
  },
  openHomePage: () => {
    cy.waitForAction(() => cy.visit('/'))
    cy.get('a div.logo').should('be.visible')
  },
  openMenu: () => {
    cy.get('.burger-button').click()
  },
  selectMenuItem: () => {
    cy.get(mainPageSelectors.subTabMenuItem)
      .first()
      .invoke('text')
      .then((locationName) => {
        const locationNameLowerCase = locationName.toLowerCase()
        cy.get(mainPageSelectors.subTabMenuItem).first().click()
        cy.url().should('include', locationNameLowerCase)
      })
  },
  verifyNotificationIcon: () => {
    cy.get(mainPageSelectors.notificationIcon).should('be.visible')
  },
}
