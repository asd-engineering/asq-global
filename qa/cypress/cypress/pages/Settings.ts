import settingsSelectors from '@/selectors/settings'
import servicesSelectors from '@/selectors/services'
import {
  clickElement,
  getInputByPlaceholder,
  getTextareaByPlaceholder,
  shouldBeVisible,
} from '@/utils/common'

export default {
  verifyPublicShareModal: () => {
    // Verify modal has been opened
    cy.get('.modal').should('be.visible')
    // Verify there is at least one button in the modal
    cy.get('.modal-popup > div > div > div:nth-child(1) > a > button')
    // Close modal
    cy.get('.close').click()
  },
  saveChanges: (verifySaved = false) => {
    cy.get(settingsSelectors.saveChanges, { timeout: 1000 }).last().click()

    if (verifySaved) {
      cy.get('.toast-message-text', { timeout: 10000 }).should('exist')
    }
  },
  clickAction: (action: 'activate' | 'deactivate' | 'remove') => {
    clickElement(
      settingsSelectors.action,
      `space.side_actions.button_label_${action}`,
    )
  },
  confirmAction: () => {
    cy.waitForAction(() =>
      cy.get('.delete-container .ui-button').first().click(),
    )
  },
  verifyDeactivated: () => {
    cy.get('.inactive').should('exist')
  },
  verifyDeactivateSpaceButtonExists: () => {
    cy.i18n('spaces.venue.details.button_label_deactivate').then((text) =>
      cy.get(settingsSelectors.action).eq(2).should('have.text', text),
    )
  },
  verifyActivated: () => {
    cy.get('.inactive').should('not.exist')
  },
  enterNewSpaceDescription: (description: string) => {
    getTextareaByPlaceholder('', 'space.details.input_placeholder_space_about')
      .clear()
      .fill(description)
      .should('have.value', description)
  },
  fillCustomPrice: (price: number) => {
    cy.get('div.radio-description input').first().clear()
    cy.get('div.radio-description input').first().fill(`${price}`)
    cy.get('div.radio-description input')
      .first()
      .should('have.value', `${price}`)
  },
  checkSpaceNameInputHasValue: (name: string) => {
    getInputByPlaceholder(
      '.input-group',
      'space.details.input_placeholder_space_name',
    ).should('have.value', name)
  },
  addFlipoverSpaceFacility: (price: string) => {
    cy.get('#check-flipover').click()
    cy.get('.ui-toggle > :nth-child(3)').eq(0).click()
    cy.waitUntil(() => cy.get('.custom-form').should('be.visible'))
    cy.get(servicesSelectors.orderTypeToggle).should('be.visible')
    cy.get('input').eq(2).fill(price).should('have.value', price)
  },
  setFlipoverQuantity: () => {
    cy.get('.radio-row').eq(1).click()
    Array.from({ length: 3 }).forEach(() => {
      cy.get('.increment').click()
    })
    cy.get('.radio input').should('have.value', 3)
    cy.get('.radio input').fill('9999')
    cy.get('.radio input').should('have.value', '999')
  },
  setServiceAvailabilityNumber: (amount: number) => {
    cy.get('.ui-toggle').should('have.length', amount)
  },
  verifySupportChatOpen: () => {
    cy.url().should('contain', '/chat')
    shouldBeVisible('.ui-button', 'chat.empty.actions.go_to_support')
  },
}
