import organisationDetailsSelectors from '@/selectors/organisationDetails'
import {
  clickElement,
  getInputByPlaceholder,
  shouldBeVisible,
} from '@/utils/common'
import { baseAsqDetails } from '@/data/settings'

export default {
  changeVATRate: (rate = '9') => {
    cy.get(organisationDetailsSelectors.dropdownList).click()
    clickElement(
      `${organisationDetailsSelectors.dropdownList} li`,
      `onboarding.organisation_details.select_option_vat_${rate}`,
    )
  },
  clickContinue: () => {
    clickElement(
      'button.primary',
      'onboarding.organisation_details.button_label_primary',
    )
  },
  clickOnFirstItem: (name: string = baseAsqDetails.fullCompanyName) => {
    cy.waitForAction(
      () =>
        cy
          .xpath(`//ul[@class='options-list']/li[contains(text(),'${name}')]`)
          .click(),
      /\/api\/kvk\/get_address\/.*/,
      'GET',
    )
  },
  enterOrganisationName: (name: string) =>
    cy.get('.form-input input').first().fill(name).should('have.value', name),
  enterVAT: (vat: string) =>
    getInputByPlaceholder(
      '.form-input',
      'onboarding.organisation_details.input_placeholder_vat_number',
    )
      .fill(vat)
      .should('have.value', vat),
  openOrganisationPage: () => {
    cy.waitForAction(
      () => cy.visit('vendor/onboarding/organisation-details'),
      /\/api\/category.*/,
      'GET',
    )
  },
  verifyOnboardingIsOpened: () => {
    cy.url().should('include', '/vendor/onboarding/organisation-details')
    shouldBeVisible('h1', 'onboarding.organisation_details.label_header')
  },
}
