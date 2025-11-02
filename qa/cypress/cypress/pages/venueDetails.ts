import venueSelectors from '@/selectors/venue'
import servicesSelectors from '@/selectors/services'
import { clickElement, getElement } from '@/utils/common'

const tagSelector = '[data-gtm="venue_tag_button"]'

export default {
  openFirstVenue: () => {
    cy.waitForAction(
      () => cy.visit('vendor/venue/1/details'),
      /\/api\/venue\/1\/feature\/.*/,
      'GET',
    )
  },
  enterMoreInfo: (text: string) =>
    cy.get(venueSelectors.description).fill(text).should('have.value', text),
  toggleBookableDay: (day: string) =>
    getElement('.form-time-table-checkbox span', `day_names.${day}`)
      .click()
      .then(() => {
        cy.get('.form-time-table-checkbox.inline div.checkbox-icon img')
          .eq(0)
          .should('have.class', 'checked')
      }),
  typeParkingPrice: (price: string) => {
    cy.get('#check-parking').click()
    cy.get('.facility-item img').eq(6).should('have.class', 'checked')
    cy.get(servicesSelectors.orderTypeToggle).should('be.visible')
    cy.get('input').eq(0).fill(price)
    cy.get('input').eq(0).should('have.value', price)
  },
  setParkingQuantity: () => {
    cy.get('.radio-row').eq(1).click()
    Array.from({ length: 5 }).forEach(() => {
      cy.get('.increment').click()
    })
    cy.get('input').eq(3).should('have.value', 5)
    cy.get('input').eq(3).fill('9999').should('have.value', '999')
  },
  setVATRate: () => {
    cy.get('.option-selected').click()
    clickElement(
      '.option',
      'onboarding.organisation_details.select_option_vat_21',
    )
  },
  changeVATRate: () => {
    cy.get('#vatRate-19 .option-selected').click()
    clickElement(
      '.option',
      'onboarding.organisation_details.select_option_vat_9',
    )
  },
  reload: () => cy.reload(),
  verifyTagsPage: () => {
    cy.get('.menu .menu-item-link').should(($m) => {
      expect($m).to.have.length(4)
      expect($m.eq(0)).to.have.class('venue-details-link')
      expect($m.eq(0)).not.to.have.class('router-link-exact-active')
      expect($m.eq(1)).to.have.class('venue-facilities-link')
      expect($m.eq(1)).not.to.have.class('router-link-exact-active')
      expect($m.eq(2)).to.have.class('venue-catering-link')
      expect($m.eq(2)).not.to.have.class('router-link-exact-active')
      expect($m.eq(3)).to.have.class('venue-tags-link')
      expect($m.eq(3)).to.have.class('router-link-exact-active')
    })
    cy.get('button.primary').should('be.visible').should('not.be.disabled')
    cy.url().should('contain', '/vendor/onboarding/venue/tags')
    cy.get(venueSelectors.tagsTitle).should('be.visible')
    cy.get(venueSelectors.tagsDescription).should('be.visible')
    cy.get(venueSelectors.tagsLastTitle).should('be.visible')
    cy.get(venueSelectors.tagsList).should('be.visible')
  },
  dragImagesInContainer: () => {
    cy.get(venueSelectors.imagesContainer)
      .find(venueSelectors.imageToDragArray)
      .then(($images) => {
        const image1 = $images[0]
        const image2 = $images[1]
        image1.parentNode?.insertBefore(image2, image1)
      })
  },
  setWorkingHours(days: string, startTime: string, endTime: string) {
    if (days === 'allDays') {
      cy.get(venueSelectors.workingHoursDropDown).eq(0).click()
      cy.contains(venueSelectors.hourValue, startTime).click()
      cy.get(venueSelectors.workingHoursDropDown).eq(1).click()
      cy.contains(venueSelectors.hourValue, endTime).click()
    } else if (days === 'eachIndividual') {
      clickElement(
        venueSelectors.venueScheduleTab,
        venueSelectors.individualDaysSetterLocales,
      )
      cy.wait(100) // eslint-disable-line cypress/no-unnecessary-waiting
      cy.get(venueSelectors.scheduleDaysWorkTime)
        .its('length')
        .then((count) => {
          Array.from({ length: count }).forEach((_, i) => {
            cy.get(venueSelectors.scheduleDaysWorkTime).should('exist')
            const startTimeIndex = i * 2
            const endTimeIndex = i * 2 + 1
            cy.get(venueSelectors.workingHoursDropDown)
              .eq(startTimeIndex)
              .should('exist')
              .click()
            cy.contains(venueSelectors.hourValue, startTime).click()
            cy.get(venueSelectors.workingHoursDropDown)
              .eq(endTimeIndex)
              .should('exist')
              .click()
            cy.contains(venueSelectors.hourValue, endTime).click()
          })
        })
    }
  },
  selectVenueTags: (amountOfTags: number, clickCompleteButton = true) => {
    cy.get(tagSelector).should('be.visible')
    cy.get(tagSelector)
      .its('length')
      .then((totalTagItems) => {
        const numberOfItemsToSelect = Math.min(amountOfTags, totalTagItems)
        if (numberOfItemsToSelect > 0) {
          const indicesToClick: number[] = []
          while (indicesToClick.length < numberOfItemsToSelect) {
            const randomIndex = Math.floor(Math.random() * totalTagItems)
            if (!indicesToClick.includes(randomIndex)) {
              indicesToClick.push(randomIndex)
            }
          }
          indicesToClick.forEach((index) => {
            cy.get(tagSelector).eq(index).click()
          })

          if (clickCompleteButton) {
            cy.get('button.primary').click()
            if (numberOfItemsToSelect < 3) {
              cy.get('.error-message').should('be.visible')
              cy.i18n('tag.onboarding.error_message').then((text) => {
                cy.get('.error-message').should('to.contain', text)
              })
            }
          }
        }
      })
  },
  verifyVenueDisabledText: () => {
    cy.i18n('venue.venue_page.not_active').then((text) => {
      cy.get('.venue-inactive').should('be.visible').contains(text)
    })
  },
}
