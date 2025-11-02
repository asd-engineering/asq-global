import profileSelectors from '@/selectors/profile'
import { baseAsqDetails } from '@/data/settings'
import {
  clickElement,
  getElement,
  shouldBeVisible,
  shouldContain,
} from '@/utils/common'
import cityFilterSelectors from '@/selectors/cityFilter'
import homePage from '@/pages/home'
import { ProfileType } from '@/data/base'

export default {
  checkCollectionAttributesVisible: () => {
    cy.get('.right-block__about-us').should('exist')
    cy.get(':nth-child(1) > a > .social-networks__icon').should('exist')
    cy.get(':nth-child(2) > a > .social-networks__icon').should('exist')
    cy.get(':nth-child(3) > a > .social-networks__icon').should('exist')
    cy.get(':nth-child(4) > a > .social-networks__icon').should('exist')
    cy.get(':nth-child(5) > a > .social-networks__icon').should('exist')
  },
  clickDeleteConfirmation: (isConfirmed: boolean) => {
    if (isConfirmed) {
      clickElement(
        'button',
        'profile.account_page.account_deletion_modal.confirmation_button',
      )
    } else {
      clickElement(
        'button',
        'profile.account_page.account_deletion_modal.back_button_text',
      )
    }
  },
  clickDeleteProfile: () => {
    clickElement(
      '.account-delete-button',
      'profile.account_page.account_delete_button',
    )
  },
  collectionItemsCounter: (amount: number) => {
    cy.get(cityFilterSelectors.spaceCard).its('length').should('be.eq', amount)
  },
  fillInIBANName: (name = baseAsqDetails.fullCompanyName) => {
    cy.get(profileSelectors.payoutInput)
      .first()
      .fill(name)
      .should('have.value', name)
  },
  fillInIBANNumber: (iban = baseAsqDetails.ibanNumber) => {
    cy.get(profileSelectors.payoutInput)
      .eq(1)
      .fill(iban)
      .should('have.value', iban)
  },
  inputData: (selector: string, data: string) => {
    cy.get(selector).click()
    cy.get(selector).type(data)
  },
  openFinanceTab: () => {
    cy.waitForAction(
      () => cy.visit('profile/payout'),
      /\/api\/organisation\/?.*/,
      'GET',
    )
  },
  openOrganisationTab: () => {
    cy.waitForAction(
      () => cy.visit(`profile/organisation`),
      /\/api\/organisation\/?.*/,
      'GET',
    )
  },
  openProfilePage: () => {
    homePage.openMenu()
    clickElement('p', 'header.link_label_account', true)
    cy.url().should('include', '/profile/account')
  },
  openSocialTab: () => {
    cy.waitForAction(() => cy.visit('profile/social'))
  },
  openTeamTab: () => {
    cy.waitForAction(() => cy.visit('profile/team'))
  },
  saveChanges: () => {
    cy.get('.footer-save-control').should('be.visible')
    cy.get('.footer-save-control .ui-button.primary').click()
  },
  selectLanguage: (reverse = false) => {
    if (reverse) {
      clickElement('div', 'common.languages.english')
      clickElement('li', 'common.languages.dutch')
    } else {
      clickElement('div', 'common.languages.dutch')
      clickElement('li', 'common.languages.english')
    }
  },
  sendInvitationLink: (email: string) => {
    cy.get('.team-members-invitation-list input')
      .fill(email)
      .should('have.value', email)
    cy.waitForAction(() => cy.get('button[type="submit"]').click())
    cy.get('.input-group .fa-trash').should('be.visible')
  },
  verifyAccountPage: (
    user: ProfileType & { language: string },
    phoneVerified: boolean,
  ) => {
    cy.get('.avatar-dummy').should('be.visible')
    cy.get(profileSelectors.firstNameInput).should(
      'have.value',
      user.first_name,
    )
    cy.get(profileSelectors.lastNameInput).should('have.value', user.last_name)
    cy.get(profileSelectors.phoneInput).then(($input) => {
      expect($input.val().replace(/ /g, '')).to.contain(user.phone)
    })
    cy.get(
      '.email-section .form-input:nth-child(1) .input-group > input',
    ).should(($input) => {
      expect($input).to.have.value(user.email)
      expect($input).to.be.disabled
    })

    shouldBeVisible('button', 'profile.account_page.change_phone_number')
    shouldBeVisible('button', 'profile.account_page.change_email')
    shouldBeVisible('.form-input .append', 'profile.account_page.verified')
    cy.get('.select .option-selected')
      .should('be.visible')
      .should('to.contain', user.language)
    if (phoneVerified) {
      getElement('button', 'code_verify.button_label_phone_verify').should(
        'not.exist',
      )
      shouldBeVisible(
        '.tel-input-wrapper .tel-input-append',
        'profile.account_page.verified',
      )
    } else {
      getElement(
        '.tel-input-wrapper .tel-input-append',
        'profile.account_page.verified',
      ).should('not.exist')
      shouldBeVisible('button', 'code_verify.button_label_phone_verify')
    }
  },
  verifyDetailsUpdated: () => {
    shouldContain('.toast-message-text', 'profile.footer.close_label')
    cy.get('.loader', { timeout: 15000 }).should('not.exist')
  },
  verifyNotFoundPage: () => {
    cy.url().should('include', '/not-found')
    cy.get('div.error-container').should('be.visible')
    shouldBeVisible('a', 'status_pages.not_found.button_label_primary')
  },
  verifyVenueBreadcrumbs: () => {
    cy.get(':nth-child(6) > .breadcrumbs__link > span').click()
  },
}
