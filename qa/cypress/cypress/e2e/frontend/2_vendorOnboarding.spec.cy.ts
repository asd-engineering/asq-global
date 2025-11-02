import venueDetailsPage from '@/pages/venueDetails'
import organisationDetailsPage from '@/pages/organisationDetails'
import settingsPage from '@/pages/Settings'
import spaceDetails from '@/pages/spaces'
import forms from '@/pages/forms'
import { loginExistingUser, loginUser, logOutUser } from '@/chains/login'
import { vendorProfileData, randomChars, ProfileType } from '@/data/base'
import notificationsPage from '@/pages/notifications'
import { baseAsqDetails } from '@/data/settings'
import {
  clickElement,
  getElement,
  getInputByPlaceholder,
  getTextareaByPlaceholder,
  shouldContain,
} from '@/utils/common'
import globalActions from '@/pages/global'
import venueSelectors from '@/selectors/venue'
import servicesSelectors from '@/selectors/services'
import spaceSelectors from '@/selectors/spaces'

const vendor: ProfileType = vendorProfileData()
const venueContactPhone = '638060874'
let spaceId: string

describe('Vendor onboarding', () => {
  before(() => {
    cy.clearLocalStorageSnapshot()
    cy.backendDB('truncate')
    cy.backendDB('mock') // to generate initial venue tags data required during onboarding
    cy.intercept('GET', '1280720.jpeg', 'image/jpeg').as('uploadImage')
    cy.intercept('GET', 'meetingRoom.jpeg', 'image/jpeg').as('uploadImage')
    cy.intercept('GET', 'meetingRoom1.jpeg', 'image/jpeg').as('uploadImage')
  })

  beforeEach(() => {
    cy.restoreLocalStorage()
  })

  afterEach(() => {
    // This will ensure a snapshot of localstorage is passed on to the next test: it() <- is a test.
    cy.saveLocalStorage()
  })

  it('verify vendor can go to the organisation details page', () => {
    loginUser(vendor)
    organisationDetailsPage.openOrganisationPage()
    organisationDetailsPage.verifyOnboardingIsOpened()
  })

  it('verify vendor can create organisation', () => {
    organisationDetailsPage.enterOrganisationName(
      baseAsqDetails.fullCompanyName,
    )
    organisationDetailsPage.clickOnFirstItem(baseAsqDetails.fullCompanyName)
    organisationDetailsPage.enterVAT(baseAsqDetails.vatNumber)
    organisationDetailsPage.changeVATRate()
    organisationDetailsPage.clickContinue()
  })

  it('verify vendor can proceed to venue creation', () => {
    getElement(
      'div.modal h1',
      'onboarding.organisation_created_popup.label_header',
    )
    cy.get('.modal-result-popup', { timeout: 7000 }).should('be.visible')
    cy.waitForAction(
      () =>
        cy.get('.modal-result-popup .action button', { timeout: 7000 }).click(),
      /\/api\/service\/venue\/?.*/,
      'GET',
    )
    cy.url().should('contain', '/vendor/onboarding/venue/details')
    cy.get('.menu .menu-item-link').should(($m) => {
      expect($m).to.have.length(4)
      expect($m.eq(0)).to.have.class('venue-details-link')
      expect($m.eq(1)).to.have.class('venue-facilities-link')
      expect($m.eq(2)).to.have.class('venue-catering-link')
      expect($m.eq(3)).to.have.class('venue-tags-link')
      expect($m.eq(0)).to.have.class('router-link-exact-active')
      expect($m.eq(1)).not.to.have.class('router-link-exact-active')
      expect($m.eq(2)).not.to.have.class('router-link-exact-active')
      expect($m.eq(3)).not.to.have.class('router-link-exact-active')
    })
    shouldContain(
      venueSelectors.header,
      'onboarding.venue.details.label_header',
    )
    getElement(venueSelectors.header, 'onboarding.venue.details.label_header')
    cy.get('button.primary').should('be.visible')
  })

  it('verify vendor can add venue details', () => {
    const text = randomChars()
    cy.get('#name input').fill(text).should('have.value', text)
    venueDetailsPage.enterMoreInfo(randomChars())
    cy.get(venueSelectors.locationRules).fill(text).should('have.value', text)
    cy.get(venueSelectors.addressInput)
      .fill('Nieuwe Keizersgracht 1A')
      .should('have.value', 'Nieuwe Keizersgracht 1A')
    cy.get(`li.option:visible:first`).click()
    cy.get(venueSelectors.contactNameInput)
      .fill(text)
      .should('have.value', text)
    cy.get(venueSelectors.contactPhoneInput)
      .fill(venueContactPhone)
      .should('have.value', `+31${venueContactPhone}`)
    clickElement(
      '.form-checkbox span.label-text',
      'onboarding.venue.details.checkbox_label_inspiring_location',
    )
    forms.uploadImage('1280720.jpeg')
    forms.uploadImage('meetingRoom.jpeg')
    forms.uploadImage('meetingRoom1.jpeg')
    venueDetailsPage.dragImagesInContainer()
    venueDetailsPage.toggleBookableDay('monday')
    venueDetailsPage.toggleBookableDay('saturday')
    venueDetailsPage.setWorkingHours('allDays', '07:00', '22:00')
    venueDetailsPage.setWorkingHours('eachIndividual', '09:00', '23:00')
    cy.get(venueSelectors.contactEmailInput)
      .fill(vendor.email)
      .should('contain.value', vendor.email)
  })

  it('verify vendor can add venue facilities', () => {
    cy.get('.straight').click()
    cy.url().should('contain', '/facilities')

    // verify tab content
    cy.get('.menu .menu-item-link').should(($m) => {
      expect($m).to.have.length(4)
      expect($m.eq(0)).to.have.class('venue-details-link')
      expect($m.eq(0)).not.to.have.class('router-link-exact-active')
      expect($m.eq(1)).to.have.class('venue-facilities-link')
      expect($m.eq(1)).to.have.class('router-link-exact-active')
      expect($m.eq(2)).to.have.class('venue-catering-link')
      expect($m.eq(2)).not.to.have.class('router-link-exact-active')
    })
    shouldContain(
      venueSelectors.header,
      'onboarding.venue.details.label_header',
    )
    cy.get('button.primary').should('be.visible').should('not.be.disabled')
    cy.url().should('contain', '/vendor/onboarding/venue/facilities')
    cy.get('#check-scanner').should('be.visible')
    cy.get('#check-printer').should('be.visible')
    cy.get('#check-locker').should('be.visible')
    cy.get('#check-kitchen').should('be.visible')
    cy.get('#check-parking').should('be.visible')
    cy.get('#check-childcare').should('be.visible')
    cy.get('#check-general_assistant').should('be.visible')

    cy.get('#check-scanner').click()
    cy.get('.facility-item img').eq(3).should('have.class', 'checked')
    cy.get('#check-printer').click()
    cy.get('.facility-item img').eq(2).should('have.class', 'checked')
    venueDetailsPage.typeParkingPrice('87')
    venueDetailsPage.setParkingQuantity()
    venueDetailsPage.setVATRate()
    getElement(
      'button.primary',
      'onboarding.venue.facilities.button_label_primary',
    )
      .click()
      .then(() =>
        cy.url().should('contain', '/vendor/onboarding/venue/catering'),
      )
  })

  it('verify vendor can add venue catering', () => {
    cy.get('.menu .menu-item-link').should(($m) => {
      expect($m).to.have.length(4)
      expect($m.eq(0)).to.have.class('venue-details-link')
      expect($m.eq(0)).not.to.have.class('router-link-exact-active')
      expect($m.eq(1)).to.have.class('venue-facilities-link')
      expect($m.eq(1)).not.to.have.class('router-link-exact-active')
      expect($m.eq(2)).to.have.class('venue-catering-link')
      expect($m.eq(2)).to.have.class('router-link-exact-active')
    })
    shouldContain('.venue-catering h1', 'onboarding.venue.details.label_header')
    cy.get('button.primary').should('be.visible').should('not.be.disabled')
    cy.url().should('contain', '/vendor/onboarding/venue/catering')
    // verify list of Catering
    cy.get('#form-lunch').should('be.visible')
    cy.get('#check-lunch_vegetarian').should('be.visible')
    cy.get('#form-lunch_halal').should('be.visible')
    cy.get('#check-lunch_gluten_free').should('be.visible')
    cy.get('#check-lunch_vegan').should('be.visible')
    cy.get('#form-drinks_non_alcoholic').should('be.visible')
    cy.get('#check-snacks_cold').should('be.visible')
    cy.get('#check-snacks_warm').should('be.visible')
    cy.get('#check-snacks_pretzels').should('be.visible')
    cy.get('#check-snacks_cookies').should('be.visible')
    cy.get('#check-coffee_tea_is_served').should('be.visible')

    clickElement(
      '.ui-toggle-option',
      'onboarding.venue.catering.button_label_yes',
    )
    cy.get('#check-lunch').click()

    // Check the order type label is visible
    cy.get(servicesSelectors.orderTypeLabel).should('be.visible')

    cy.get('#form-lunch')
      .find('input')
      .eq(0)
      .fill('20')
      .should('have.value', '20')
      .then(() => {
        cy.get('#check-lunch').find('img').should('have.class', 'checked')
      })
    venueDetailsPage.changeVATRate()
    cy.waitForAction(() =>
      getElement(
        'button.primary',
        'onboarding.venue.facilities.button_label_primary',
      ).click(),
    )
  })

  it('verify vendor can add venue tags', () => {
    venueDetailsPage.verifyTagsPage()
    venueDetailsPage.selectVenueTags(2, true) // must see an error
    venueDetailsPage.selectVenueTags(3, false)
  })

  it('verify vendor can leave venue creation flow', () => {
    globalActions.clickBack()
    cy.get('.modal-popup').should('be.visible')
    getElement(
      'button.ui-button.accent.small',
      'onboarding.venue.modal.leave_btn_label',
    ).click()
    cy.get('div.modal-popup > div > h1').should('not.exist')
    cy.url().should('contain', 'vendor/spaces')
  })

  it('verify vendor can restore venue data and finish venue creation', () => {
    cy.waitForAction(
      () => clickElement('span', 'components.empty_view.venue.add_first_venue'),
      /\/api\/organisation\/.*/,
      'GET',
    )
    cy.get('.modal-popup').should('be.visible')
    clickElement('span', 'onboarding.venue.modal.restore_btn_label')
    cy.get('.modal-popup').should('not.exist')
    cy.url().should('contain', '/tags')
    clickElement('span', 'onboarding.venue.catering.button_label_primary')
    cy.url().should('not.contain', '/vendor/onboarding/venue/tags')
  })

  it('verify vendor can add space details', () => {
    cy.get('[href="/vendor/spaces"]').click()
    cy.get('.adds-space').click()
    cy.url().should('contain', '/vendor/onboarding/space/details')
    const text = randomChars()
    getInputByPlaceholder('', 'space.details.input_placeholder_space_name')
      .fill(text)
      .should('have.value', text)
    getTextareaByPlaceholder('', 'space.details.input_placeholder_space_about')
      .fill(text)
      .should('have.value', text)
    getInputByPlaceholder('', 'space.details.input_placeholder_space_address')
      .fill(text)
      .should('have.value', text)

    // Select activities
    clickElement('span', 'components.activities_selector.button_label_primary')
    cy.get('.modal-popup').should('be.visible')
    clickElement('div', 'filter.activity.asq_global.title')
    clickElement('span', 'components.activities_selector.button_confirm')
    cy.get('.modal-popup').should('not.exist')

    forms.uploadImage('1280720.jpeg')
    forms.uploadImage('meetingRoom.jpeg')
    forms.uploadImage('meetingRoom1.jpeg')
    cy.waitForAction(
      () => cy.get('button.can-continue').click(),
      /\/api\/configuration\/.*/,
      'GET',
    )
  })

  it('verify vendor can add space configuration', () => {
    cy.url().should('contain', '/vendor/onboarding/space/configurations')
    cy.get('#space_size input').fill('150').should('contain.value', '150')
    cy.get(`#check-block img.unchecked`).click()
    cy.get(`#check-block`).find('img').should('have.class', 'checked')
    cy.get('.increment > .fa-solid').click()
    clickElement('span', 'space.details.button_label_primary')
  })

  it('verify vendor can add space booking rules', () => {
    cy.url().should('contain', '/vendor/onboarding/space/booking-rules')
    cy.get('.booking-rules-selector').first().click()
    cy.get('.ui-select-option').first().click()
    cy.get('.ui-select__label')
      .first()
      .should(($t) => {
        expect($t).to.contain('1 uur')
      })
    cy.i18n('space.booking_rules.combined_payment').then((text) => {
      cy.get(':nth-child(4) > .radio-row > .radio-left')
        .should('be.visible')
        .contains(text)
    })

    cy.get('.booking-rules-selector').last().click()
    cy.contains('.ui-select-option', '2 uur').click()
    cy.get('.ui-select__label')
      .last()
      .should(($t) => {
        expect($t).to.contain('2 uur')
      })

    cy.waitForAction(
      () => cy.get('button.primary').click(),
      /\/api\/service\/space\/.*/,
      'GET',
    )
  })

  it('verify vendor can add space facilities and services', () => {
    cy.url().should('contain', '/vendor/onboarding/space/facilities')
    cy.get('#check-self_service_beverages').should('be.visible')
    cy.get('#check-smart_board').should('be.visible')
    cy.get('#check-white_board').should('be.visible')
    cy.get('#check-flipover').should('be.visible')
    cy.get('#check-flatscreen_tv').should('be.visible')
    cy.get('#check-hybrid_meeting').should('be.visible')
    cy.get('#check-audio_conferencing').should('be.visible')
    cy.get('#check-beamer').should('be.visible')
    cy.get('#check-light_installation').should('be.visible')
    cy.get('#check-sound_system_incl_mic').should('be.visible')
    cy.get('#check-sound_system_excl_mic').should('be.visible')
    cy.get('#check-stage_parts').should('be.visible')

    const text = randomChars()
    getInputByPlaceholder('', 'space.facilities.input_placeholder_wifi_name')
      .fill(text)
      .should('contain.value', text)
    getInputByPlaceholder(
      '',
      'space.facilities.input_placeholder_wifi_password',
    )
      .fill(text)
      .should('contain.value', text)
    cy.get('#check-self_service_beverages').click()
    cy.get('#check-self_service_beverages')
      .find('img')
      .should('have.class', 'checked')
    cy.get('#check-smart_board').click()
    cy.get('#check-smart_board').find('img').should('have.class', 'checked')
    cy.get('#check-white_board').click()
    cy.get('#check-white_board').find('img').should('have.class', 'checked')
    settingsPage.setServiceAvailabilityNumber(3)
    settingsPage.addFlipoverSpaceFacility('8')
    settingsPage.setFlipoverQuantity()
    venueDetailsPage.setVATRate()
    clickElement('span', 'space.details.button_label_primary')
  })

  it('verify vendor can add space pricing', () => {
    cy.url().should('contain', '/vendor/onboarding/space/pricing')

    cy.get('form.space-pricing-form .input-group')
      .eq(0)
      .find('input')
      .type('100')
    cy.get('form.space-pricing-form .input-group')
      .eq(0)
      .find('input')
      .should('contain.value', '100')

    cy.get('form.space-pricing-form .input-group')
      .eq(3)
      .find('input')
      .type('120')
    cy.get('form.space-pricing-form .input-group')
      .eq(3)
      .find('input')
      .should('contain.value', '120')

    cy.get('form.space-pricing-form .input-group')
      .eq(6)
      .find('input')
      .type('140')
    cy.get('form.space-pricing-form .input-group')
      .eq(6)
      .find('input')
      .should('contain.value', '140')

    cy.waitForAction(
      () => cy.get('button.primary').click(),
      /\/api\/feature\/space\/.*/,
      'GET',
    )
  })

  it('verify vendor can add space features', () => {
    cy.url().should('contain', '/vendor/onboarding/space/features')
    cy.get('#check-privacy').find('img').click()
    cy.get('#check-privacy').find('img').should('have.class', 'checked')
    cy.get('#check-cabled_internet').find('img').click()
    cy.get('#check-cabled_internet').find('img').should('have.class', 'checked')

    cy.get('#check-toilet_for_disabled').find('img').click()
    cy.get('#check-toilet_for_disabled')
      .find('img')
      .should('have.class', 'checked')

    cy.waitForAction(
      () => cy.get('button.primary').click(),
      /\/api\/space\/.*/,
      'POST',
    )
    cy.url().should('contain', '/space-success')
  })

  it('verify vendor can be redirected to the space activation when finish payout details', () => {
    cy.get(spaceSelectors.goToPayoutDetailsButton)
      .should('be.visible')
      .click({ multiple: true })
    cy.url().should('contain', '/profile/payout')

    cy.get('form.finance-payout-form .input-group')
      .eq(1)
      .find('input')
      .fill(baseAsqDetails.ibanNumber)
      .should('contain.value', baseAsqDetails.ibanNumber)

    clickElement('button', 'profile.payout_page.validate')
    cy.i18n('profile.payout_page.spaces_button').then((text) => {
      cy.get('button.ui-button.primary')
        .should('not.have.class', 'straight')
        .and('be.visible')
        .and('contain', text)
        .click()
    })
    cy.url().should('contain', '/vendor/spaces')
  })

  it('verify vendor can see see a submit payout details action card', () => {
    clickElement('.header-right a', 'header.link_label_notifications')
    notificationsPage.clickSpaceActivationNotification()
    cy.url().then((url) => {
      const matches = url.match(/\/space\/(\d+)\/details/)
      // eslint-disable-next-line prefer-destructuring
      spaceId = matches[1]
    })
  })
})

describe('Venue and space activation and de-activation', () => {
  before(() => {
    // space activation is blocked until the space agenda is synchronized with the external calendars
    // to pass the test the emulation of the calendar synchronization is used
    cy.syncSpaceCalendar(spaceId)
    loginExistingUser(vendor.email)
    cy.saveLocalStorage()
  })

  beforeEach(() => {
    cy.restoreLocalStorage()
  })

  afterEach(() => {
    cy.saveLocalStorage()
  })

  it('verify vendor can activate the space', () => {
    cy.url().should('match', /\/vendor\/venue\/\d+\/space\/\d+\/details/)
    settingsPage.clickAction('activate')
    settingsPage.confirmAction()
    settingsPage.verifyActivated()
    settingsPage.verifyDeactivateSpaceButtonExists()
  })

  it('verify vendor can share space', () => {
    cy.get('.modal').should('be.visible')
    cy.i18n('common.social_sharing.subtitle').then((text) => {
      cy.contains('.modal', text)
    })
    cy.get('.share-network-facebook').should('be.visible')
    cy.get('.share-network-twitter').should('be.visible')
    cy.get('.share-network-linkedin').should('be.visible')
    cy.get('.fa-copy').should('be.visible')
    cy.get('.share-network-email').should('be.visible')
    cy.get('.close').click()
  })

  it('verify venue gets automatically activated after space activation', () => {
    spaceDetails.selectSpacesTab()
    spaceDetails.openVenueSettings()
    settingsPage.verifyActivated()
  })

  it('verify vendor can de-activate the space', () => {
    spaceDetails.selectSpacesTab()
    cy.get('.space-list-item').click()
    settingsPage.clickAction('deactivate')
    settingsPage.confirmAction()
    settingsPage.verifyDeactivated()
  })

  it('verify venue is automatically de-activated after all spaces de-activation', () => {
    spaceDetails.selectSpacesTab()
    spaceDetails.verifyVenueInactive()
    spaceDetails.openVenueSettings()
    settingsPage.verifyDeactivated()
  })

  it('verify vendor can still see de-activated space', () => {
    spaceDetails.selectSpacesTab()
    cy.get('.space-list-item.inactive').should('be.visible')
    cy.get('.activation-btn').should('be.visible').contains('Activeren')
    logOutUser()
  })
})

describe('Duplicated organisation', () => {
  it('verify users cannot create duplicated organisation', () => {
    loginUser(vendorProfileData())
    organisationDetailsPage.openOrganisationPage()
    organisationDetailsPage.verifyOnboardingIsOpened()
    organisationDetailsPage.enterOrganisationName(
      baseAsqDetails.fullCompanyName,
    )
    organisationDetailsPage.clickOnFirstItem(baseAsqDetails.fullCompanyName)
    organisationDetailsPage.enterVAT(baseAsqDetails.vatNumber)
    organisationDetailsPage.changeVATRate('none')

    organisationDetailsPage.clickContinue()
    cy.i18n('common.errors.organisation_exists').then((text) => {
      cy.get('.error-message').should('be.visible').and('contain', text)
    })
  })
})
