import { clickElement, shouldBeVisible } from '@/utils/common'

export default {
  typeNewEmail: (email: string) => {
    cy.get(
      '.verification--change-form > .form-input > label > .input-group > input',
    ).clear()

    cy.get(
      '.verification--change-form > .form-input > label > .input-group > input',
    ).type(email)

    cy.get(
      '.verification--change-form > .form-input > label > .input-group > input',
    ).should('have.value', email)
  },
  typeNewPhone: (phone: string) => {
    cy.get('.verification input[name="telephone"]').clear()
    cy.get('.verification input[name="telephone"]').type(phone)

    cy.get('.verification input[name="telephone"]').should('have.value', phone)
  },
  clickChangeEmailAddress: () =>
    clickElement(
      '.verification button',
      'code_verify.button_label_change_login_email',
    ),
  clickChangePhoneNumber: () =>
    clickElement(
      '.verification button',
      'code_verify.button_label_change_login_phone',
    ),
  clickUpdateEmail: (hasError = false) => {
    cy.i18n('code_verify.button_label_update_email').then((text) => {
      cy.contains('.verification button', text).click()

      if (hasError) {
        shouldBeVisible('div.error-message', 'common.errors.same')
      } else {
        cy.get('div.error-message').should('not.exist')
      }
    })
  },
  clickUpdatePhoneNumber: (hasError = false) =>
    cy.i18n('code_verify.button_label_update_phone_number').then((text) => {
      cy.contains('.verification button', text).click()

      if (hasError) {
        shouldBeVisible('div.error-message', 'common.errors.same')
      } else {
        cy.get('div.error-message').should('not.exist')
      }
    }),
}
