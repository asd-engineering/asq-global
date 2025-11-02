import profileSelectors from '@/selectors/profile'
import { clickElement } from '@/utils/common'

export default {
  clickLoginAction: () => {
    cy.waitForAction(() =>
      clickElement('.ui-button.primary', 'login.button_label_login'),
    )
  },
  navigateToAdmin: () => {
    cy.waitForAction(() => cy.visit('admin'))
  },
  navigateToHighlighted: () => {
    cy.waitForAction(() => cy.visit('admin/highlighted'))
  },
  saveChanges: () => {
    clickElement(
      `${profileSelectors.footerSaveControl} button`,
      'profile.footer.save_changes',
    )
  },
}
