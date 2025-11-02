import { clickElement } from '@/utils/common'

export default {
  clickBack: () => {
    clickElement('span', 'common.back')
  },
  toastShouldBeVisible: () => {
    cy.get('.toast-message').should('be.visible')
  },
}
