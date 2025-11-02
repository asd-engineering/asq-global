import { loginExistingUser, loginUser } from '@/chains/login'
import { vendorProfileData, customerProfileData } from '@/data/base'
import createTwoSpaces from '@/utils/steps/createTwoSpaces'
import search from '@/pages/search'
import spaces, { getServiceID } from '@/pages/spaces'
import bookingPage from '@/pages/booking'
import servicesSelectors from '@/selectors/services'
import spaceBody from '@/data/spaceBody'
import {
  clickElement,
  getElement,
  shouldBeVisible,
  shouldNotBeVisible,
  startFresh,
} from '@/utils/common'

const vendorUser = vendorProfileData()
const customerUser = customerProfileData()

const selectVATRate = () => {
  cy.get(servicesSelectors.vatRateDropdown).click()
  cy.contains(
    `${servicesSelectors.vatRateDropdown} .ui-select-option`,
    'Btw 9%',
  ).click()
}
const openServicesPage = () => {
  cy.waitForAction(() => cy.visit('/services/1'))
  cy.url().should('to.contain', 'services/1')
}

describe('Inventory management', () => {
  before(() => {
    startFresh()
    createTwoSpaces(vendorUser, spaceBody)
  })

  it('verify all initial services are visible', () => {
    loginExistingUser(vendorUser.email)
    openServicesPage()
    shouldBeVisible(
      servicesSelectors.name,
      'filter.facility.audio_conferencing.title',
    )
    shouldBeVisible(servicesSelectors.name, 'filter.facility.beamer.title')
    shouldBeVisible(servicesSelectors.name, 'filter.facility.breakfast.title')
    shouldBeVisible(
      servicesSelectors.name,
      'filter.facility.breakfast_gluten_free.title',
    )
    shouldBeVisible(
      servicesSelectors.name,
      'filter.facility.breakfast_halal.title',
    )
  })

  it('verify vendor can set a service as required for future bookings', () => {
    const requiredServiceLocaleKey = 'filter.facility.breakfast_halal.title'

    clickElement(servicesSelectors.name, requiredServiceLocaleKey)

    // Verify order type labels and popovers in the modal
    cy.get('body').then((body) => {
      if (body.find(servicesSelectors.orderTypeLabel).length > 0) {
        cy.get(servicesSelectors.orderTypeLabel).should('be.visible')
      } else {
        // The toggle must appear only for the services with combined order type
        cy.get(servicesSelectors.orderTypeToggle).should('be.visible')
      }
    })

    // Set service price
    const servicePrice = '20'
    // eslint-disable-next-line cypress/unsafe-to-chain-command
    cy.get(servicesSelectors.priceInput).first().clear().fill(servicePrice)
    selectVATRate()

    // Make service required
    clickElement(
      'span',
      'inventory_management.modal.make_required_button_label',
    )

    // Enable for future bookings
    clickElement('button', 'inventory_management.modal.disabled_button_label')

    // Apply changes
    clickElement('button', 'inventory_management.modal.apply_button_label')
  })

  it('verify vendor can enable services', () => {
    const servicesToBeEnabled = [
      'filter.facility.audio_conferencing.title',
      'filter.facility.beamer.title',
      'filter.facility.breakfast_gluten_free.title',
      'filter.facility.breakfast.title',
      'filter.facility.parking.title',
    ]

    servicesToBeEnabled.forEach((title, index) => {
      clickElement(servicesSelectors.name, title, true)
      // Set service price
      const servicePrice = '20'
      // eslint-disable-next-line cypress/unsafe-to-chain-command
      cy.get(servicesSelectors.priceInput).first().clear().fill(servicePrice)

      // Enable service for a future bookings
      selectVATRate()
      clickElement('button', 'inventory_management.modal.disabled_button_label')

      // Apply changes
      clickElement('button', 'inventory_management.modal.apply_button_label')

      // Service modal must be closed
      cy.get(servicesSelectors.manageInventoryModal).should('not.exist')

      // Check the enabled services have now has `Available` label in the services table row
      cy.get('.status-available')
        .find('span')
        .should('have.length', index + 2)

      // Check the 5 services have now `2` spaces count label in the services table row
      cy.get('.space-count-slot.available')
        .find('span')
        .should('have.length', index + 2)
        .each(($el) => {
          cy.wrap($el).should('to.contain', '2')
        })

      // Check the 5 services have now prices in the services table row
      cy.get('.history-table')
        .find('.price-slot.available')
        .should('have.length', index + 2)
        .each(($el) => {
          cy.wrap($el).should('to.contain', servicePrice.toString())
        })
    })
  })

  it('verify vendor can add a service usage limitation', () => {
    clickElement(servicesSelectors.name, 'filter.facility.parking.title')
    clickElement(
      servicesSelectors.radioButton,
      'onboarding.venue.facilities.label_manage_inventory_second',
    )
    // eslint-disable-next-line cypress/unsafe-to-chain-command
    cy.get(servicesSelectors.radioDescription).clear().fill('10')
    clickElement('button', 'inventory_management.modal.apply_button_label')
    cy.get(servicesSelectors.manageInventoryModal).should('not.exist')
    getElement(servicesSelectors.name, 'filter.facility.parking.title')
      .parent('td')
      .nextAll(servicesSelectors.inventory)
      .find('span')
      .should('to.contain', '10')
  })
})

const pressBookNowButton = () => {
  cy.get('.book-now-button').click()
}
const verifyServiceLimit = (service: string, limit: string) => {
  const labelText = `Beschikbaar: ${limit}`
  cy.get(
    `${getServiceID(service)} .content-left__extra-info__availability`,
  ).should('to.contain', labelText)
}

describe('Booking with services limits', () => {
  before(() => {
    loginUser(customerUser)
  })

  it('verify user can not book space without required services', () => {
    search.openSearchPage()
    search.clickOnSearchResult(0)
    spaces.nextWeekBtn()
    spaces.nextWeekBtn()
    spaces.pickerDayOption()
    bookingPage.addAmountOfAttendees('5')
    spaces.addServiceWithAmount('parkingPlace', '5')
    pressBookNowButton()
    shouldBeVisible(
      'span',
      'customer.space.additional_facilities.required_extra_service',
    )
    shouldBeVisible('div', 'common.errors.booking.mandatory_services_violated')
  })

  it('verify user can book space after selecting all required services', () => {
    spaces.addServiceWithAmount('breakfastHalal', '5')
    pressBookNowButton()
    bookingPage.enterMeetingInfo()
    bookingPage.clickContinueOnMeetingInfo()
  })

  it('verify parking slots availability is reduced from 10 to 5', () => {
    search.openSearchPage()
    search.clickOnSearchResult(1)
    spaces.nextWeekBtn()
    spaces.nextWeekBtn()
    spaces.pickerDayOption() // set the same time as in previous booking
    verifyServiceLimit('parkingPlace', '5')
  })

  it('verify parking slots availability is again 10 when selecting other booking time', () => {
    search.openSearchPage()
    search.clickOnSearchResult(1)
    spaces.nextWeekBtn()
    spaces.nextWeekBtn()
    spaces.pickerDayOption(3, '14:00', '15:00') // set NOT the same time as in previous booking
    verifyServiceLimit('parkingPlace', '10')
  })
})

const verifyServiceNotListed = () => {
  search.openSearchPage()
  // Common search.clickOnSearchResult(0) method is not used here because it sometimes doesn't work
  // as search results page cards order is not guaranteed by the server, so the space gets found by its URL
  cy.get('a[href$="/101"]').invoke('attr', 'href').as('savedFirstSpaceHref')
  cy.get('@savedFirstSpaceHref').then((href: string) => {
    cy.visit(href)
  })
  spaces.nextWeekBtn()
  spaces.nextWeekBtn()
  spaces.pickerDayOption(2, '12:00', '13:00')
  shouldNotBeVisible('span', 'filter.facility.audio_conferencing.title')
}

describe('Services disabled for future bookings', () => {
  before(() => {
    loginExistingUser(vendorUser.email)
    openServicesPage()
  })

  it('disable service for future bookings and make it required', () => {
    cy.i18n('filter.facility.audio_conferencing.title').then((serviceName) => {
      cy.contains('.name-slot', serviceName).click()
      cy.get(servicesSelectors.manageInventoryModal).should('be.visible')
      clickElement(
        'span',
        'inventory_management.modal.make_required_button_label',
      )
      clickElement(
        'button',
        'inventory_management.modal.available_button_label',
      )
      clickElement('button', 'inventory_management.modal.apply_button_label')
      cy.get(servicesSelectors.manageInventoryModal).should('not.exist')

      cy.i18n('services.button_label_disabled').then((text) => {
        cy.contains('table', serviceName)
          .find('.column-5 span')
          .should('to.contain', text)
      })
    })
  })

  it('verify disabled service is not listed on the space page', () => {
    verifyServiceNotListed()
  })

  it('verify vendor can enable service only for specific spaces', () => {
    loginExistingUser(vendorUser.email)
    openServicesPage()
    cy.i18n('filter.facility.audio_conferencing.title').then((serviceName) => {
      cy.contains('.name-slot', serviceName).click()
      cy.get(servicesSelectors.manageInventoryModal).should('be.visible')
      clickElement('button', 'inventory_management.modal.disabled_button_label')
      // Deselect first space
      cy.i18n('inventory_management.modal.selector_label').then((text) => {
        cy.get('.list-item-content__title').contains(text).click()
      })
      cy.get('.checkbox .checkbox__icon').first().click()
      clickElement('button', 'inventory_management.modal.apply_button_label')
      cy.get(servicesSelectors.manageInventoryModal).should('not.exist')

      cy.i18n('services.button_label_available').then((text) => {
        cy.contains('table', serviceName)
          .find('.column-5 span')
          .should('to.contain', text)
      })
      cy.contains('table', serviceName)
        .find('.column-3 span')
        .should('to.contain', '1')
    })
  })

  it('verify excluded service is not listed on the space page', () => {
    verifyServiceNotListed()
  })

  it('verify excluded service is listed on another space page', () => {
    search.openSearchPage()
    // Find second space with activated service
    // Common search.clickOnSearchResult(0) method is not used here because it sometimes doesn't work
    // as search results page cards order is not guaranteed by the server, so the space gets found by its URL
    cy.get('a[href$="/102"]').invoke('attr', 'href').as('savedSecondSpaceHref')
    cy.get('@savedSecondSpaceHref').then((href: string) => {
      cy.visit(href)
    })
    spaces.nextWeekBtn()
    spaces.nextWeekBtn()
    spaces.pickerDayOption(2, '12:00', '13:00')
    shouldBeVisible('span', 'filter.facility.audio_conferencing.title')
  })
})
