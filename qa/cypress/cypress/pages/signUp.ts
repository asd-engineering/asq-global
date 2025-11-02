import singUpFormSelectors from '@/selectors/signUp'
import {
  shouldBeVisible,
  shouldHave,
  clickElement,
  shouldContain,
  getInputByPlaceholder,
  getElement,
} from '@/utils/common'

const checkLoginLink = () => {
  shouldBeVisible(
    `${singUpFormSelectors.formCSSClass} .sign-up--login`,
    'signup.label_signup',
  )
  shouldHave(
    singUpFormSelectors.formLink,
    'signup.label_signup_link',
    'have.attr',
    'href',
    singUpFormSelectors.loginLink,
  )
}

export const linkShouldContain = (
  selector: string,
  key: string,
  have: string,
  attr: string,
  partialLink: string,
) => {
  cy.i18n(key).then((text) => {
    return cy
      .contains(selector, text)
      .should('be.visible')
      .should(($el) => {
        // Get the attribute value
        const attributeValue = $el?.attr(attr)
        expect(attributeValue).to.include(partialLink)
      })
  })
}

export default {
  decideUserTypeRegistration: (type: string) =>
    clickElement('button', `signup.tab_label_${type}`),
  clickSignUpWithEmail: () =>
    clickElement('button', 'signup.button_label_email_signup').then(() => {
      shouldContain('.sign-up > h1', 'signup_email.label_header')
    }),
  enterFirstName: (text: string) =>
    getInputByPlaceholder(
      singUpFormSelectors.formCSSClass,
      'signup_email.input_placeholder_first_name',
    )
      .focus()
      .fill(text)
      .should('have.value', text),
  enterLastName: (text: string) =>
    getInputByPlaceholder(
      singUpFormSelectors.formCSSClass,
      'signup_email.input_placeholder_last_name',
    )
      .focus()
      .fill(text)
      .should('have.value', text),
  enterPhoneNumber: (number: string) =>
    getInputByPlaceholder(
      singUpFormSelectors.formCSSClass,
      'signup_email.input_placeholder_phone',
    )
      .focus()
      .fill(`+31${number}`)
      .should('have.value', `+31${number}`),
  enterEmail: (email: string) =>
    getInputByPlaceholder(
      singUpFormSelectors.formCSSClass,
      'signup_email.input_placeholder_email',
    )
      .focus()
      .fill(email)
      .should('have.value', email),
  clickSignUp: () =>
    clickElement('div.sign-up button', 'signup_email.button_label_action'),
  verifySignUpModal: () => {
    cy.get('.sign-up').should('be.visible')
    shouldBeVisible(singUpFormSelectors.formButton, 'social.facebook')
    shouldBeVisible(singUpFormSelectors.formButton, 'social.google')
    shouldBeVisible(singUpFormSelectors.formButton, 'social.linkedin')
    shouldBeVisible(
      singUpFormSelectors.formButton,
      'signup.button_label_email_signup',
    )
    shouldBeVisible(singUpFormSelectors.formTitle, 'signup.label_header')
    cy.get(`${singUpFormSelectors.formButton}.close`).should('be.visible')
    checkLoginLink()
  },
  clickOutsideModal: () => {
    // eslint-disable-next-line cypress/no-force
    cy.get('.modal__wrapper').click(-50, -50, { force: true })
    cy.get('.sign-up').should('not.exist')
  },
  clickLogin: () => {
    clickElement(singUpFormSelectors.formLink, 'signup.label_signup_link')
    cy.get('.login-wrapper').should('be.visible')
    cy.get('.sign-up-wrapper').should('not.exist')
  },
  clickClose: () => {
    cy.get(`${singUpFormSelectors.formCSSClass} .close`).click()
    cy.get(singUpFormSelectors.formCSSClass).should('not.exist')
  },
  verifySignUpUsingEmailModal: () => {
    cy.get('.sign-up-wrapper').should('be.visible')
    shouldBeVisible(singUpFormSelectors.formTitle, 'signup_email.label_header')
    shouldBeVisible(
      `${singUpFormSelectors.formCSSClass} span`,
      'social.facebook',
    )
    shouldBeVisible(`${singUpFormSelectors.formCSSClass} span`, 'social.google')
    shouldBeVisible(
      `${singUpFormSelectors.formCSSClass} span`,
      'social.linkedin',
    )
    getInputByPlaceholder(
      singUpFormSelectors.formCSSClass,
      'signup_email.input_placeholder_first_name',
    ).should('be.visible')
    getInputByPlaceholder(
      singUpFormSelectors.formCSSClass,
      'signup_email.input_placeholder_last_name',
    ).should('be.visible')
    getInputByPlaceholder(
      singUpFormSelectors.formCSSClass,
      'signup_email.input_placeholder_phone',
    ).should('be.visible')
    getInputByPlaceholder(
      singUpFormSelectors.formCSSClass,
      'signup_email.input_placeholder_email',
    ).should('be.visible')
    shouldBeVisible(
      `${singUpFormSelectors.formCSSClass} div`,
      'signup_email.checkbox_label_subscribe',
    )
    cy.get(`${singUpFormSelectors.formCSSClass} div.checkbox__icon`).should(
      'have.class',
      'checked',
    )
    linkShouldContain(
      singUpFormSelectors.formLink,
      'signup_email.label_terms_link',
      'have.attr',
      'href',
      singUpFormSelectors.termsLink,
    )
    linkShouldContain(
      singUpFormSelectors.formLink,
      'signup_email.label_payments_link',
      'have.attr',
      'href',
      singUpFormSelectors.paymentsLink,
    )
    linkShouldContain(
      singUpFormSelectors.formLink,
      'signup_email.label_privacy_link',
      'have.attr',
      'href',
      singUpFormSelectors.privacyLink,
    )
  },
  verifySignUpVerifyModal: (email: string) => {
    cy.get('.verification-wrapper').should('be.visible')
    cy.contains(
      `${singUpFormSelectors.formCSSClass} .verification--phone-or-email`,
      email,
    ).should('be.visible')
    shouldBeVisible(
      `${singUpFormSelectors.formCSSClass} .verification--info`,
      'code_verify.label_signup_email_info',
    )
    shouldBeVisible(
      `${singUpFormSelectors.formCSSClass} .verification--button`,
      'code_verify.button_label_change_login_email',
    )
    getElement(
      `${singUpFormSelectors.formCSSClass} .verification--button`,
      'code_verify.button_label_resend_timer',
    )
      .should('be.disabled')
      .should('be.visible')
  },
  verifyError: (type: string) => {
    getInputByPlaceholder(
      singUpFormSelectors.formCSSClass,
      `signup_email.input_placeholder_${type}`,
    ).should('have.class', 'error')
    shouldBeVisible(singUpFormSelectors.formError, 'common.errors.required')
  },
  verifyErrorPhone: () => {
    cy.get(`${singUpFormSelectors.formCSSClass} .form-tel-input`).should(
      'have.class',
      'error',
    )
    shouldBeVisible(singUpFormSelectors.formError, 'common.errors.required')
  },
  verifySignUpModalContent: () => {
    shouldBeVisible(singUpFormSelectors.formTitle, 'signup.label_header')
    shouldBeVisible(singUpFormSelectors.formButton, 'signup.tab_label_venue')
    shouldBeVisible(singUpFormSelectors.formButton, 'signup.tab_label_tenant')
    checkLoginLink()
  },
  clickVendorBooker: () => {
    cy.get('.role-change-button').click()
  },
}
