import { loginExistingUser, loginUser } from '@/chains/login'
import {
  customerProfileData,
  vendorProfileData,
  randomChars,
  ProfileType,
} from '@/data/base'
import profile from '@/pages/profile'
import addTwoSpaces from '@/utils/createTwoSpacesForSearch'
import searchPage from '@/pages/search'
import profileSelectors from '@/selectors/profile'
import settingsPage from '@/pages/Settings'
import cityFilterSelectors from '@/selectors/cityFilter'
import { clickElement, shouldContain, startFresh } from '@/utils/common'

const customer: ProfileType = customerProfileData()
const vendor: ProfileType = vendorProfileData()
const collectionName = 'ASQ Global B.V.'
const collectionLink = 'we-meet-b-dot-v-dot'

describe('Organisation social page (vendor view)', () => {
  before(() => {
    cy.clearLocalStorage()
    startFresh()
    cy.intercept('GET', 'asq.jpeg', 'image/jpeg').as('uploadImage')
    addTwoSpaces(vendor, true, false, 'default')
  })

  afterEach(() => {
    cy.saveLocalStorage()
  })

  beforeEach(() => {
    cy.restoreLocalStorage()
  })

  it('verify vendor can visit collection settings', () => {
    loginExistingUser(vendor.email)
    profile.openSocialTab()
  })

  it('verify vendor cannot save changes without uploaded organisation logo', () => {
    profile.inputData('#collectionName .input-group', 'New collection name')
    settingsPage.saveChanges(false)
    shouldContain('.error', 'organisation.errors.collection_logo.missing')
  })

  it('verify vendor can upload social location logo', () => {
    cy.getTokensByEmail(vendor.email).then((resp) => {
      const authToken = resp.access_token
      cy.wrap(authToken).then((token) => {
        cy.intercept('POST', '/api/image', (req) => {
          req.headers.Authorization = `Bearer ${token}`
        }).as('uploadPhoto')
        // eslint-disable-next-line cypress/unsafe-to-chain-command
        cy.get('.organisation-dummy').selectFile(
          {
            contents: 'cypress/fixtures/asq.jpeg',
            mimeType: 'image/jpeg',
          },
          {
            action: 'drag-drop',
          },
        )
        cy.wait('@uploadPhoto')
      })
    })
  })

  it('verify vendor can update collection name', () => {
    // empty input must raise an error
    cy.get('#collectionName .input-group').clear()
    settingsPage.saveChanges(false)
    shouldContain('.error-message', 'common.errors.required')

    profile.inputData('#collectionName .input-group', collectionName)
    settingsPage.saveChanges(false)
  })

  it('verify vendor can update links to social media', () => {
    profile.inputData(
      ':nth-child(1) > .social-networks-edit__icon',
      'https://asq.global',
    )
    profile.inputData(
      ':nth-child(2) > .social-networks-edit__icon',
      'https://www.facebook.com/asqglobal/',
    )
    profile.inputData(
      ':nth-child(3) > .social-networks-edit__icon',
      'https://twitter.com/asqglobal',
    )
    profile.inputData(
      ':nth-child(4) > .social-networks-edit__icon',
      'https://www.instagram.com/asqglobal/',
    )
    profile.inputData(
      ':nth-child(5) > .social-networks-edit__icon',
      'https://www.linkedin.com/company/asq-global',
    )
  })

  it('verify vendor can update about us and promo text', () => {
    profile.inputData(
      '[data-gtm="collection_page_social_about_us_input"] > .ui-textarea',
      randomChars(),
    )
    profile.inputData(
      '[data-gtm="collection_page_social_promo_text_input"] > .ui-textarea',
      randomChars(),
    )
  })

  it('verify vendor can activate collection and save changes', () => {
    cy.get('.form-activation').click()
    settingsPage.saveChanges(false)
    shouldContain('.toast-message-text', 'profile.footer.close_label')
  })

  it('verify vendor can preview collection page', () => {
    cy.get('.ui-button[data-gtm="collection_page_preview_button"]')
      .parents('a')
      .invoke('removeAttr', 'target')
      .click()
    cy.url().should('contain', collectionLink)
    cy.get('.left-block__organisation-title').should('contain', collectionName)
    cy.get('.list-title').should('contain', collectionName)
    profile.checkCollectionAttributesVisible()

    profile.collectionItemsCounter(2)
    cy.get(cityFilterSelectors.spaceCard).eq(0).click()
    profile.verifyVenueBreadcrumbs()
    cy.get(profileSelectors.collectionButton)
      .should('contain', collectionName)
      .click()
    cy.get('.space-card').eq(0).click()
  })
})

describe('Organisation social page (user view)', () => {
  before(() => {
    loginUser(customer)
    searchPage.openSearchPage()
    searchPage.clickOnSearchResult(0)
  })

  beforeEach(() => {
    cy.restoreLocalStorage()
  })

  afterEach(() => {
    cy.saveLocalStorage()
  })

  it('verify user can visit collection page using breadcrumbs link', () => {
    cy.get(':nth-child(5) > .breadcrumbs__link > span')
      .should('contain', collectionName)
      .click()
    cy.url().should('contain', collectionLink)
    cy.get('.left-block__organisation-title').should('contain', collectionName)
    profile.collectionItemsCounter(2)
    cy.get(cityFilterSelectors.spaceCard).eq(0).click()
  })

  it('verify user can see social location item in city page carousel', () => {
    cy.get(':nth-child(4) > .breadcrumbs__link > span').click()
    cy.get('.organisations-block__item > img').should('exist')
  })

  it('verify user gets redirected to the collection page after carousel item click', () => {
    cy.get('.organisations-block a')
      .first()
      .invoke('removeAttr', 'target')
      .click()
    cy.url().should('contain', collectionLink)
  })
})

describe('Collection de-activation', () => {
  before(() => {
    loginExistingUser(vendor.email)
    profile.openSocialTab()
  })

  beforeEach(() => {
    cy.restoreLocalStorage()
  })

  afterEach(() => {
    cy.saveLocalStorage()
  })

  it('verify vendor can de-activate collection page', () => {
    clickElement('.ui-button', 'venue.side_actions.button_label_deactivate')
    settingsPage.saveChanges(false)

    // preview must be disabled
    cy.get('[data-gtm="collection_page_preview_button"]').should('be.disabled')
  })

  it('verify user can no longer see collection breadcrumb link', () => {
    loginExistingUser(customer.email)
    searchPage.openSearchPage()
    searchPage.clickOnSearchResult(0)
    cy.get(':nth-child(5) > .breadcrumbs__link > span').should(
      'not.contain',
      collectionName,
    )
  })
})
