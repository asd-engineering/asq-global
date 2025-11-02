import { vendorProfileData } from '@/data/base'
import {
  loginExistingUser,
  loginUser,
  loginTeamMemberByEmailLink,
} from '@/chains/login'
import createVenueWithSpace from '@/chains/createVenueWithSpace'
import profilePage from '@/pages/profile'
import profileSelectors from '@/selectors/profile'
import organisationDetailsPage from '@/pages/organisationDetails'
import venueDetailsPage from '@/pages/venueDetails'
import spaceDetailsPage from '@/pages/spaces'
import { baseAsqDetails } from '@/data/settings'
import settingsPage from '@/pages/Settings'
import {
  clickElement,
  getInputByPlaceholder,
  shouldBeVisible,
  shouldContain,
  startFresh,
} from '@/utils/common'
import { ToDo } from '@/global'
import organisationDetailsSelectors from '@/selectors/organisationDetails'

const vendorUser: ToDo = vendorProfileData()

describe('Signup as a vendor and create a space', () => {
  before(() => {
    startFresh()
  })

  it('should be able to signup and create a space', () => {
    loginUser(vendorUser)
    createVenueWithSpace(vendorUser.email)
    cy.clearLocalStorageSnapshot()
  })
})

describe('IBAN details and team member invitation', () => {
  afterEach(() => {
    // This will ensure a snapshot of localstorage is passed on to the next test: it() <- is a test.
    cy.saveLocalStorage()
  })

  beforeEach(() => {
    cy.restoreLocalStorage()
    loginExistingUser(vendorUser.email)
  })

  it('should be able to open organisation page as vendor', () => {
    profilePage.openOrganisationTab()
    getInputByPlaceholder(
      '.input-group',
      'onboarding.organisation_details.input_placeholder_organisation_name',
    ).should('to.have.value', baseAsqDetails.fullCompanyName)

    getInputByPlaceholder(
      '',
      'onboarding.organisation_details.input_placeholder_finance_address',
    ).should(
      'to.have.value',
      'Nieuwe Keizersgracht 1A, 1018 DR Amsterdam, Netherlands',
    )
    getInputByPlaceholder(
      '.input-group',
      'onboarding.organisation_details.input_placeholder_coc_number',
    ).should(($input) => {
      expect($input).to.have.value(baseAsqDetails.cocNumber)
      expect($input).to.be.disabled
    })
  })

  it('should be able to edit organisation details', () => {
    profilePage.openOrganisationTab()
    organisationDetailsPage.enterOrganisationName(
      baseAsqDetails.fullCompanyName,
    )
    organisationDetailsPage.clickOnFirstItem(baseAsqDetails.fullCompanyName)
    organisationDetailsPage.enterVAT(baseAsqDetails.vatNumber)
    organisationDetailsPage.changeVATRate()
    getInputByPlaceholder(
      '.form-input',
      'onboarding.organisation_details.input_placeholder_organisation_name',
    ).should('to.have.value', baseAsqDetails.fullCompanyName)
    getInputByPlaceholder(
      '.form-input',
      'onboarding.organisation_details.input_placeholder_coc_number',
    ).should(($input) => {
      expect($input).to.have.value(baseAsqDetails.cocNumber)
      expect($input).to.be.disabled
    })
    cy.get(organisationDetailsSelectors.addressInput).should(
      'to.have.value',
      'Nieuwe Keizersgracht 1A, 1018 DR Amsterdam, Netherlands',
    )
    getInputByPlaceholder(
      '.form-input',
      'onboarding.organisation_details.input_placeholder_vat_number',
    ).should('to.have.value', baseAsqDetails.vatNumber)
    getInputByPlaceholder(
      '.form-input',
      'onboarding.organisation_details.input_placeholder_finance_address',
    ).should(
      'to.have.value',
      'Nieuwe Keizersgracht 1A, 1018 DR Amsterdam, Netherlands',
    )

    settingsPage.saveChanges()
    profilePage.verifyDetailsUpdated()
  })

  it('should show an error if no IBAN number has been entered', () => {
    profilePage.openFinanceTab()
    profilePage.fillInIBANName()
    clickElement('.ui-button', 'profile.payout_page.validate')
    shouldContain(
      '.finance-payout__field .error-message',
      'common.errors.required',
    )
  })

  it('should show an error if IBAN is not in correct format', () => {
    profilePage.openFinanceTab()
    profilePage.fillInIBANName()
    profilePage.fillInIBANNumber('NL59INGB7008513909')
    clickElement('.ui-button', 'profile.payout_page.validate')
    shouldContain('.finance-payout__error', 'common.errors.iban.not_valid')
  })

  it('should be able to update company financial name and IBAN number', () => {
    profilePage.openFinanceTab()
    profilePage.fillInIBANName()
    cy.get('input').eq(1).should('be.empty')
    cy.get('button[type="submit"]').should('be.visible')
    cy.get('.green').should('not.exist')
    cy.get('input').eq(1).fill('NL67ASNB0781279569')
    cy.get('button').eq(2).click()
    cy.get(profileSelectors.payoutInput)
      .eq(0)
      .should('have.value', 'rentoffice & Co') // Mock from backend
    cy.get(profileSelectors.payoutInput)
      .eq(1)
      .should('have.value', 'NL59INGB0008513909') // Mock from backend
    shouldBeVisible(
      profileSelectors.verifiedLabel,
      'profile.account_page.verified',
    )
    cy.get('button[type="submit"]').should('be.visible')
    shouldContain(
      'button[type="submit"]',
      'profile.payout_page.change_bank_details',
    )
    cy.get('.green').should('be.visible')
  })

  it('should be able to invite a team member', () => {
    profilePage.openTeamTab()
    profilePage.sendInvitationLink('test@test.com')
  })
})

describe('Team member ACL rules', () => {
  before(() => {
    loginTeamMemberByEmailLink()
  })
  beforeEach(() => {
    loginExistingUser('test@test.com')
  })

  it('should not be able to adjust financial details', () => {
    profilePage.openFinanceTab()
    cy.url().should('contain', '/profile/payout')
    cy.get(profileSelectors.payoutForm).should('be.visible')
    cy.get(profileSelectors.payoutFormInput).each(($input) => {
      expect($input).to.be.disabled
    })
  })

  it('should not be able to remove or publish venue', () => {
    venueDetailsPage.openFirstVenue()
    cy.get('.other-actions').should('not.exist')
  })

  it('should not be able to remove or publish space', () => {
    spaceDetailsPage.openFirstSpace()
    cy.get('.other-actions').should('not.exist')
  })

  it('should not be able to adjust organisation details', () => {
    profilePage.openOrganisationTab()
    cy.url().should('contain', '/profile/organisation')
    cy.get(profileSelectors.organisationDetails).should('be.visible')
    cy.get(profileSelectors.formInput).should('be.visible')
    cy.get(profileSelectors.formInputFields).each(($input) => {
      expect($input).to.be.disabled
    })
  })
})
