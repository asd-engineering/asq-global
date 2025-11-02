import {
  clickElement,
  getTextareaByPlaceholder,
  getToday,
  shouldNotBeVisible,
} from '@/utils/common'
import Chainable = Cypress.Chainable

const getDayString = (day: string): string => {
  let dayString: string
  if (Number(day) < 10) {
    dayString = `0${day}`
  } else {
    dayString = `${day}`
  }
  return dayString
}
const today = getToday()
const getCell = (cellNumber: number): Chainable => {
  return cy
    .get('#container>div.cell div')
    .not('.closed')
    .eq(cellNumber - 1)
}
const findSpacesByDay = (day: string): Chainable => {
  return cy
    .contains('.day-view .day-name', day)
    .parent('.wrapper')
    .parent('.header')
    .parent('.day-view')
    .find('.spaces .space-wrapper')
}

export default {
  checkCellDisabled: (cellNumber = 1) => {
    getCell(cellNumber).should('have.class', 'disabled')
  },
  /**
   * https://dev.to/samelawrence/how-i-implement-drag-and-drop-in-my-cypress-tests-ppg
   */
  dragAndDrop: (cellStart: number, cellEnd: number) => {
    getCell(cellStart)
      .realMouseDown({ button: 'left', position: 'center' })
      .realMouseMove(0, 10, { position: 'center' })
      .wait(200)
    getCell(cellEnd)
      .realMouseMove(0, 0, { position: 'center' })
      .realMouseUp({ position: 'center' })
  },
  checkAllCellsOpen: () => {
    cy.get('.calendars-container tr td.closed').should('not.exist')
    cy.get('.cell-unavailable').should('not.exist')
  },
  checkCalendarIsFullyOpen: () => {
    cy.get('.we-calendar-body .we-calendar-day-item .is-disabled').should(
      'not.exist',
    )
    cy.get('.we-calendar-body .we-calendar-day-item .is-partial').should(
      'not.exist',
    )
  },
  checkCellNotDisabled: (cellNumber = 1) => {
    getCell(cellNumber).should('have.not.class', 'disabled')
  },
  checkMonthCalendarHasPartiallyClosedSlots: (slotsNumber = 1) => {
    if (slotsNumber) {
      cy.get('.partial').should('be.visible')
      cy.get('.left .calendar-table')
        .find('.partial')
        .should('have.length', slotsNumber)
    } else {
      cy.get('.left .partial').should('not.exist')
    }
  },
  checkSpaceHasClosedSlotsMonthView: (spaceNumber: 1 | 2, day: string) => {
    cy.get('.closed').should('to.exist')
    let element
    if (spaceNumber === 1) {
      element = findSpacesByDay(day).first()
    } else {
      element = findSpacesByDay(day).last()
    }

    element.find('.space-grid').first().find('.closed').first().should('exist')
  },
  checkSpaceHasClosedSlotsWeekView: (
    spaceNumber: 1 | 2,
    hasHoverTextVerification: boolean,
  ) => {
    cy.get('.space-closed-slots').should('to.exist')
    const day = getDayString(today)
    let element
    if (spaceNumber === 1) {
      element = findSpacesByDay(day).first()
    } else {
      element = findSpacesByDay(day).last()
    }

    element
      .find('.space-grid')
      .first()
      .find('.space-closed-slots')
      .first()
      .should('exist')
      .realHover()

    if (hasHoverTextVerification) {
      cy.get('.popover-content__description').should('exist')
    }
  },
  checkWeekCalendarIsFullyOpen: () => {
    cy.get('.spaces .space-grid .space-close').should('not.exist')
  },
  clickMonthViewToggle: () => {
    clickElement(
      '.space-availability__mode-toggle-view .ui-toggle-option',
      'common.month',
    )
  },
  clickWeekViewToggle: () => {
    clickElement(
      '.space-availability__mode-toggle-view .ui-toggle-option',
      'common.week',
    )
  },
  closeSelectedSlots: (description = '') => {
    clickElement('span', 'booking.availability.save.actions.close')
    // slot description form must be visible when closing the slots
    cy.get('.slot-description-form__textarea').should('be.visible')

    if (description) {
      getTextareaByPlaceholder(
        '',
        'booking.availability.form.slot_closing_reason_placeholder',
      )
        .clear()
        .fill(description)
        .should('have.value', description)
    }

    cy.waitForAction(() =>
      clickElement(
        'span',
        'booking.availability.save.confirmation.actions.approve',
      ),
    )
  },
  getCell,
  openAvailabilityPage: () => {
    cy.waitForAction(
      () => cy.visit('bookings/vendor/1/availability'),
      /\/api\/category.*/,
      'GET',
    )
    cy.get('.calendars-container .disabled').should('to.exist') // verification that calendar is loaded
  },
  openSelectedSlots: () => {
    clickElement('span', 'booking.availability.save.actions.open')

    // slot description form must not be seen when opening the slots
    cy.get('.slot-description-form__textarea').should('not.exist')

    cy.waitForAction(() =>
      clickElement(
        'span',
        'booking.availability.save.confirmation.actions.approve',
      ),
    )
  },
  selectSpace: (spaceNumber: 1 | 2) => {
    const toggleSpacesSelectorDropdown = () => {
      clickElement('.space-selector--toggler', 'common.spaces')
    }

    toggleSpacesSelectorDropdown() // Open spaces selector dropdown

    if (spaceNumber === 1) {
      // De-select second space so only first is left selected
      cy.get('.spaces-list .space-select--option .checkbox__icon')
        .last()
        .click()
    } else {
      // De-select first space so only second is left selected
      cy.get('.spaces-list .space-select--option .checkbox__icon')
        .first()
        .click()
    }
    toggleSpacesSelectorDropdown() // Close spaces selector dropdown
    shouldNotBeVisible('span', 'components.space_selector.whole_venue')
  },
}
