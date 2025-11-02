import spaceBody from '@/data/spaceBody'
import settingsPage from '@/pages/Settings'
import {
  vendorProfileData,
  customerProfileData,
  getRandomPhone,
  randomChars,
  randomNumber,
  ProfileType,
} from '@/data/base'
import { loginExistingUser, loginUser } from '@/chains/login'
import forms from '@/pages/forms'
import createVenueWithSpace from '@/chains/createVenueWithSpace'
import randomEmail from '@/utils/randomEmail'
import {
  clickElement,
  getInputByPlaceholder,
  shouldBeVisible,
  startFresh,
} from '@/utils/common'
import settingsSelectors from '@/selectors/settings'
import bookingSelectors from '@/selectors/booking'
import bookingPage from '@/pages/booking'
import venueDetails from '@/pages/venueDetails'
import venueBody from '@/data/venueBody'
import servicesSelectors from '@/selectors/services'
import globalActions from '@/pages/global'

const customer: ProfileType = customerProfileData()
const vendor: ProfileType = vendorProfileData()
let spaceUrl: string
let venueUrl: string

describe('Space preview', () => {
  before(() => {
    startFresh()
    loginUser(vendor)
    createVenueWithSpace(vendor.email)
    cy.saveLocalStorage()
  })

  beforeEach(() => {
    cy.restoreLocalStorage()
  })

  it('verify vendor can preview a space', () => {
    cy.visit('vendor/venue/1/space/1/details')
    cy.waitForAction(() =>
      // eslint-disable-next-line cypress/no-force
      cy
        .get(settingsSelectors.previewButton)
        .invoke('removeAttr', 'target')
        .click({ force: true }),
    )
    cy.get('.space-title').should('to.contain', venueBody.venue_name)
    cy.get('.supported-activities').should('be.visible')
    cy.get('.space-block__location span').should('be.visible')
    cy.get('.section-date-time').should('be.visible')
    cy.get('.section-items').should('be.visible')
    cy.get('.booking-preview').should('exist')
    cy.url().then((currentUrl: string) => {
      spaceUrl = currentUrl
    })
  })

  it('verify vendor can share venue page', () => {
    cy.visit('vendor/venue/1/details')
    clickElement('.action-button', 'venue.side_actions.button_label_share')
    settingsPage.verifyPublicShareModal()
  })

  it('verify vendor can share space page', () => {
    cy.visit('vendor/venue/1/space/1/details')
    clickElement('.name', 'space.side_actions.button_label_share')
    settingsPage.verifyPublicShareModal()
  })

  it('verify vendor can deactivate the space', () => {
    cy.visit('vendor/venue/1/space/1/details')
    settingsPage.clickAction('deactivate')
    settingsPage.confirmAction()
    settingsPage.verifyDeactivated()
  })

  it('verify vendor can not book deactivated space', () => {
    cy.waitForAction(() => cy.visit(spaceUrl))
    cy.get(bookingSelectors.bookNowBtn).should('be.disabled')
  })
})

describe('Space update', () => {
  before(() => {
    cy.intercept('GET', '1280720.jpeg', 'image/jpeg').as('uploadImage')
    cy.intercept('GET', 'meetingRoom.jpeg', 'image/jpeg').as('uploadImage')
    cy.intercept('GET', 'meetingRoom1.jpeg', 'image/jpeg').as('uploadImage')
    loginExistingUser(vendor.email)
    cy.visit('vendor/venue/1/space/1/details')
    cy.saveLocalStorage()
  })

  beforeEach(() => {
    cy.restoreLocalStorage()
  })

  it('verify vendor can update space details', () => {
    settingsPage.checkSpaceNameInputHasValue(spaceBody.internal_name)

    // Fill in new space name
    const newSpaceName = randomChars()
    getInputByPlaceholder(
      '.input-group',
      'space.details.input_placeholder_space_name',
    )
      .clear()
      .fill(newSpaceName)
      .should('have.value', newSpaceName)

    // Fill in new space description
    settingsPage.enterNewSpaceDescription(randomChars())

    // Fill in new space access instructions
    const newSpaceAccessInstructions = randomChars()
    getInputByPlaceholder(
      '.input-group',
      'space.details.input_placeholder_space_address',
    )
      .clear()
      .fill(newSpaceAccessInstructions)
      .should('have.value', newSpaceAccessInstructions)

    // Update space activities
    cy.get('#activities button.selector').click()
    cy.get('.activity-item .checkbox-icon img').last().click()
    clickElement(
      '.modal .ui-button',
      'components.activities_selector.button_confirm',
    )

    // Upload new images
    forms.uploadImage('1280720.jpeg')
    forms.uploadImage('meetingRoom.jpeg')
    forms.uploadImage('meetingRoom1.jpeg')
    settingsPage.saveChanges(true)
  })

  it('verify vendor can update space configuration details', () => {
    clickElement(
      settingsSelectors.menuItem,
      'space.side_menu.label_configurations_link',
    )
    cy.url().should('contain', '/configurations')
    cy.get(settingsSelectors.spaceSize).should('not.be.empty')

    // Fill in new space size
    const newSpaceSize = '50'
    cy.get('#space_size input').clear()
    cy.get('#space_size input').fill(newSpaceSize)
    cy.get('#space_size input').should('have.value', newSpaceSize)

    // Select new default configuration
    clickElement('.row', 'filter.configurations.theatre.title')
    cy.get('.incremented-input-container input').last().clear()
    cy.get('.incremented-input-container input').last().fill('10')
    cy.get('.incremented-input-container input')
      .last()
      .should('have.value', '10')

    clickElement(
      '.switcher .ui-toggle-option',
      'components.space_configurations_selector.default_switcher.default',
    )
    settingsPage.saveChanges()
  })

  it('verify vendor can update space booking rules', () => {
    clickElement(
      settingsSelectors.menuItem,
      'space.side_menu.label_booking_rules_link',
    )
    cy.url().should('contain', '/booking-rules')

    const newBookingsLimit = '6'
    cy.get('.incremented-input input').clear()
    cy.get('.incremented-input input').fill(newBookingsLimit)
    cy.get('.incremented-input input').should('have.value', newBookingsLimit)

    settingsPage.saveChanges()
  })

  it('verify vendor can update space facilities & services', () => {
    clickElement(
      settingsSelectors.menuItem,
      'space.side_menu.label_facilities_link',
    )
    cy.url().should('contain', '/facilities')

    // Update WiFi details
    cy.get('#wifi input').should('have.value', spaceBody.wifi_name)
    const newWifiName = randomChars()
    cy.get('#wifi input').clear()
    cy.get('#wifi input').fill(newWifiName)
    cy.get('#wifi input').should('have.value', newWifiName)

    const newWifiPassword = randomChars()
    getInputByPlaceholder(
      '.input-group',
      'space.facilities.input_placeholder_wifi_password',
    )
      .clear()
      .fill(newWifiPassword)
      .should('have.value', newWifiPassword)

    // Select new default facilities
    cy.get('.checkbox-icon img').first().click()
    cy.get('.checkbox-icon img').eq(1).click()

    // Update flipover details
    settingsPage.setServiceAvailabilityNumber(2)
    settingsPage.addFlipoverSpaceFacility('8')
    settingsPage.setFlipoverQuantity()
    venueDetails.setVATRate()
    settingsPage.saveChanges()
  })

  it('verify vendor can update space pricing', () => {
    clickElement(
      settingsSelectors.menuItem,
      'space.side_menu.label_pricing_link',
    )
    cy.url().should('contain', '/pricing')
    cy.get(settingsSelectors.radioButton)
      .eq(1)
      .should('have.attr', 'alt', 'checked')

    // Update space price
    const newHalfDayPrice = randomNumber(999) + 1
    const invalidCustomPrice = newHalfDayPrice * 3
    cy.get('#half_day_price input').first().clear()
    cy.get('#half_day_price input').first().fill(`${newHalfDayPrice}`)
    cy.get('#half_day_price input')
      .first()
      .should('have.value', `${newHalfDayPrice}`)

    cy.get('#day_price input').first().clear()
    cy.get('#day_price input')
      .first()
      .fill(`${newHalfDayPrice * 2}`)
    cy.get('#day_price input')
      .first()
      .should('have.value', `${newHalfDayPrice * 2}`)

    cy.get('#full_day_price input').first().clear()
    cy.get('#full_day_price input')
      .first()
      .fill(`${newHalfDayPrice * 3}`)
    cy.get('#full_day_price input')
      .first()
      .should('have.value', `${newHalfDayPrice * 3}`)

    // check the custom price validation works (custom price must not be higher than half day price)
    // fill the invalid price (higher than half day price)
    settingsPage.fillCustomPrice(invalidCustomPrice)
    settingsPage.saveChanges()

    // check the custom price form field error is shown
    shouldBeVisible('div', 'space.pricing.errors.short_day_price_validation')

    // fill valid custom price to continue
    settingsPage.fillCustomPrice(newHalfDayPrice)
    cy.get('#service_break i.fa-circle-plus').click({
      multiple: true,
    })
    cy.get('#service_break input').should('have.value', '60')
    const newDiscountValue = randomNumber(98) + 1 // max 99%
    const newDiscountDescription = 'new description'
    cy.get('#discount_percentage input').clear()
    cy.get('#discount_percentage input').fill(`${newDiscountValue}`)
    cy.get('#discount_percentage input').should(
      'have.value',
      `${newDiscountValue}`,
    )

    cy.get('#discount_description input').clear()
    cy.get('#discount_description input').fill(newDiscountDescription)
    cy.get('#discount_description input').should(
      'have.value',
      newDiscountDescription,
    )

    settingsPage.saveChanges()
    cy.get('.chart').should('be.visible')
  })

  it('verify vendor can update space features', () => {
    clickElement(
      settingsSelectors.menuItem,
      'space.side_menu.label_features_link',
    )
    cy.url().should('contain', '/features')
    cy.get(settingsSelectors.toiletForDisabledCheckbox).should(
      'have.class',
      'checked',
    )

    cy.get('#check-privacy img').click()
    cy.get('#check-airconditioning img').click()
    settingsPage.saveChanges()
  })
})

let userAccessToken: string
describe('Space activation and deletion', () => {
  before(() => {
    cy.getTokenAndEmail(customer).then((result) => {
      userAccessToken = result.access_token
    })
    loginExistingUser(vendor.email)
    cy.visit('vendor/venue/1/space/1/details')
    cy.saveLocalStorage()
  })

  beforeEach(() => {
    cy.restoreLocalStorage()
  })

  it('verify vendor can activate the space again', () => {
    settingsPage.clickAction('activate')
    settingsPage.confirmAction()
    settingsPage.verifyActivated()
  })

  it('force create a booking using API', () => {
    bookingPage.createBookingWithAPI(
      userAccessToken,
      customer.email,
      '10:00',
      '14:00',
      1,
      true,
    )
  })

  it('verify vendor can not delete space if there is at least one active booking', () => {
    cy.visit('vendor/venue/1/space/1/details')
    settingsPage.clickAction('remove')
    settingsPage.confirmAction()
    cy.i18n('common.errors.delete.reject').then((text) => {
      const remainingText = text.slice(20)
      cy.get('.toast-message-text').contains(remainingText)
    })
  })

  it('verify vendor can delete space with no active bookings', () => {
    bookingPage.preparePayout(1)
    cy.visit('vendor/venue/1/space/1/details')
    settingsPage.clickAction('remove')
    settingsPage.confirmAction()
    globalActions.toastShouldBeVisible()
    cy.get('.inactive-label').should('be.visible')
  })
})

const clickSettings = () => {
  cy.waitForAction(
    () => cy.get('#venue-0 .venue-buttons .left .change-settings').click(),
    /\/api\/venue\/[0-9]*\/feature\/.*/,
    'GET',
  )
  cy.url().should('contain', '/vendor/venue/')
}

describe('Venue preview', () => {
  before(() => {
    loginExistingUser(vendor.email)
    cy.visit('vendor/spaces')
    cy.saveLocalStorage()
  })

  beforeEach(() => {
    cy.restoreLocalStorage()
  })

  it('verify vendor can preview a venue', () => {
    clickSettings()
    settingsPage.verifyDeactivated()
    cy.waitForAction(() =>
      // eslint-disable-next-line cypress/no-force
      cy
        .get(settingsSelectors.previewButton)
        .invoke('removeAttr', 'target')
        .click({ force: true }),
    )
    cy.url().should('include', '/customer/venue/')
    cy.get('.title-block__header').should('to.contain', venueBody.venue_name)
    cy.get('.week-work-time .week-work-time-list .closed').should(($day) => {
      expect(7 - $day.length).to.eq(venueBody.working_time.length)
    })
    cy.get('.venue-detail-info p').should(
      'to.contain',
      venueBody.venue_description,
    )
    cy.url().then((currentUrl: string) => {
      venueUrl = currentUrl
    })
  })

  it('verify users can access deactivated venue page', () => {
    cy.waitForAction(() => cy.visit(venueUrl))
    venueDetails.verifyVenueDisabledText()
  })
})

describe('Venue update', () => {
  before(() => {
    cy.intercept('GET', '1280720.jpeg', 'image/jpeg').as('uploadImage')
    cy.intercept('GET', 'meetingRoom.jpeg', 'image/jpeg').as('uploadImage')
    cy.intercept('GET', 'meetingRoom1.jpeg', 'image/jpeg').as('uploadImage')
    loginExistingUser(vendor.email)
    cy.visit('vendor/spaces')
    cy.saveLocalStorage()
    clickSettings()
  })

  beforeEach(() => {
    cy.restoreLocalStorage()
  })

  it('verify vendor can update venue details', () => {
    const newVenueName = randomChars()
    getInputByPlaceholder(
      '.input-group',
      'onboarding.venue.details.input_placeholder_venue_name',
    )
      .clear()
      .fill(newVenueName)
      .should('have.value', newVenueName)

    const newAboutVenueText = randomChars()
    cy.i18n('onboarding.venue.details.input_placeholder_venue_about').then(
      (placeholderName) => {
        cy.get(`textarea[placeholder="${placeholderName}"]`).clear()
        cy.get(`textarea[placeholder="${placeholderName}"]`).type(
          newAboutVenueText,
        )
        cy.get(`textarea[placeholder="${placeholderName}"]`).should(
          'have.value',
          newAboutVenueText,
        )
      },
    )

    const newVenueAddress = 'Stationsplein 2, Amsterdam, Netherlands'
    getInputByPlaceholder(
      '.input-group',
      'onboarding.venue.details.input_placeholder_venue_address',
    )
      .clear()
      .fill(newVenueAddress)
      .should('have.value', newVenueAddress)

    // eslint-disable-next-line cypress/no-unnecessary-waiting
    cy.wait(500)
    cy.xpath(
      `//ul[@class='options-list']/li[contains(text(),'${newVenueAddress}')]`,
    ).click()

    // Add new feature
    cy.get('.form-checkbox.inline img').eq(0).click()

    // Add working hours
    cy.get('#workingTime div.checkbox-icon img').eq(0).click()
    venueDetails.setWorkingHours('allDays', '06:00', '24:00')

    forms.uploadImage('1280720.jpeg')
    forms.uploadImage('meetingRoom.jpeg')
    forms.uploadImage('meetingRoom1.jpeg')

    const newContactPhoneNumber = getRandomPhone()
    cy.get('input[type=tel]').clear()
    cy.get('input[type=tel]').type(newContactPhoneNumber)
    cy.get('input[type=tel]').should('contain.value', newContactPhoneNumber)
    const newContactEmail = randomEmail()
    cy.get('#contactEmail input').clear()
    cy.get('#contactEmail input').fill(newContactEmail)
    cy.get('#contactEmail input').should('have.value', newContactEmail)

    settingsPage.saveChanges(true)
  })

  it('verify vendor can update venue facilities', () => {
    cy.waitForAction(
      () =>
        clickElement(
          settingsSelectors.menuItem,
          'onboarding.venue.side_menu.label_facilities_link',
        ),
      /\/api\/venue\/[0-9]*\/services\/.*/,
      'GET',
    )
    cy.url().should('contain', '/facilities')

    cy.get('#check-printer img').click()
    cy.get('#check-kitchen img').click()

    venueDetails.typeParkingPrice('10')
    venueDetails.setParkingQuantity()
    venueDetails.setVATRate()

    settingsPage.saveChanges()
  })

  it('verify vendor can update venue catering', () => {
    cy.waitForAction(
      () =>
        clickElement(
          settingsSelectors.menuItem,
          'onboarding.venue.side_menu.label_catering_link',
        ),
      /\/api\/venue\/[0-9]*\/services\/.*/,
      'GET',
    )
    cy.url().should('include', '/catering')

    // tick the Lunch checkbox
    cy.get('#check-lunch_vegan .checkbox-icon img').click()
    // Verify the order type label is visible
    cy.get(servicesSelectors.orderTypeLabel).should('be.visible')
    // enter lunch price
    const lunchPrice = '9'
    cy.get(settingsSelectors.inputLunch).eq(0).clear()
    cy.get(settingsSelectors.inputLunch).eq(0).fill(lunchPrice)
    cy.get(settingsSelectors.inputLunch).eq(0).should('have.value', lunchPrice)
    // select VAT rate
    cy.get(settingsSelectors.lunchVatDropdown).click()
    cy.contains(`${settingsSelectors.lunchVatDropdown} li`, 'Btw 9%').click()
    // enter lunch description
    const lunchDescription = 'test description input'
    cy.get(settingsSelectors.inputLunch).eq(2).clear()
    cy.get(settingsSelectors.inputLunch).eq(2).fill(lunchDescription)
    cy.get(settingsSelectors.inputLunch)
      .eq(2)
      .should('have.value', lunchDescription)
    // tick the Drinks checkbox
    cy.get('#form-drinks_non_alcoholic .checkbox-icon img').click()
    // enter drinks price
    const drinksPrice = '11'
    cy.get(settingsSelectors.inputNonAlcoholicDrinks).eq(0).clear()
    cy.get(settingsSelectors.inputNonAlcoholicDrinks).eq(0).fill(drinksPrice)
    cy.get(settingsSelectors.inputNonAlcoholicDrinks)
      .eq(0)
      .should('have.value', drinksPrice)

    // select VAT rate
    cy.get(settingsSelectors.drinksNonAlcoholicVatDropdown).click()
    cy.contains(
      `${settingsSelectors.drinksNonAlcoholicVatDropdown} li`,
      'Btw 9%',
    ).click()
    const drinksDescription = 'test description input'
    // enter drinks description
    cy.get(settingsSelectors.inputNonAlcoholicDrinks).eq(2).clear()
    cy.get(settingsSelectors.inputNonAlcoholicDrinks)
      .eq(2)
      .fill(drinksDescription)
    cy.get(settingsSelectors.inputNonAlcoholicDrinks)
      .eq(2)
      .should('have.value', drinksDescription)

    settingsPage.saveChanges()
  })
})

describe('Venue deletion', () => {
  before(() => {
    loginExistingUser(vendor.email)
    cy.visit('vendor/spaces')
  })

  it('verify vendor can delete venue', () => {
    clickSettings()
    clickElement(
      settingsSelectors.action,
      'venue.side_actions.button_label_remove',
    )
    cy.get('.delete-container .danger').should('be.visible').click()
  })
})
