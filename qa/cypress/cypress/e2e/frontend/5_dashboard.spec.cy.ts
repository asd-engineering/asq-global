import dashboardPage from '@/pages/dashboard'
import availabilityPage from '@/pages/availability'
import { loginUser, loginTeamMemberByEmailLink } from '@/chains/login'
import {
  vendorProfileData,
  teamMemberData,
  ProfileType,
  TeamMemberType,
} from '@/data/base'
import createTwoSpaces from '@/utils/steps/createTwoSpaces'
import createVenueWithoutSpaces from '@/chains/createVenueWithoutSpaces'
import spaceBody from '@/data/spaceBodyLongRefund'
import profilePage from '@/pages/profile'
import home from '@/pages/home'
import { getToday, getDayWeekAfter, startFresh } from '@/utils/common'
import venue from '@/data/venueBody'
import globalActions from '@/pages/global'

const vendor: ProfileType = vendorProfileData()

describe('Empty dashboard', () => {
  before(() => {
    startFresh()
    loginUser(vendor)
    home.closeMenu()
    createVenueWithoutSpaces(vendor.email)
  })

  it('verify vendor can view empty dashboard', () => {
    dashboardPage.openVendorDashboardPage()
    cy.visit('bookings/vendor/')
    cy.get('.space-not-found').should('be.visible')
  })
})

const closingReason = 'Test'
const dateToday = getToday()
const dateWeekAfter = getDayWeekAfter()

describe('Vendor dashboard', () => {
  before(() => {
    startFresh()
    createTwoSpaces(vendor, spaceBody, false)
    cy.saveLocalStorage()
    dashboardPage.openVendorDashboardPage()
  })

  beforeEach(() => {
    cy.restoreLocalStorage()
  })

  it('verify vendor can open dashboard and have access to main functionality', () => {
    cy.get('.we-calendar-body').should('be.visible')
    cy.get('.bookings-vendor-page-header .option-selected').should(
      'to.contain',
      venue.venue_name,
    )
    cy.get('.bookings-content .calendar').should('be.visible')

    availabilityPage.checkCalendarIsFullyOpen()
    availabilityPage.checkWeekCalendarIsFullyOpen()
  })

  it('verify vendor can navigate to availability management page', () => {
    availabilityPage.openAvailabilityPage()
  })

  it('verify vendor can toggle view to week view', () => {
    availabilityPage.clickWeekViewToggle()
    cy.get('.availability-week-calendar .we-calendar-body-week').should(
      'be.visible',
    )
    availabilityPage.checkAllCellsOpen()
  })

  it('verify vendor can close a slot for one space', () => {
    cy.visit('bookings/vendor/1/availability?spaces[]=1&spaces[]=2&view=week')
    availabilityPage.selectSpace(1)
    availabilityPage.dragAndDrop(1, 2)
    availabilityPage.closeSelectedSlots()
  })

  it('verify vendor can see changes on the week calendar', () => {
    availabilityPage.checkCellDisabled(1)
    availabilityPage.checkCellDisabled(2)
    availabilityPage.checkCellNotDisabled(3)
  })

  it('verify vendor can see changes on the month calendar', () => {
    availabilityPage.clickMonthViewToggle()
    availabilityPage.checkMonthCalendarHasPartiallyClosedSlots(1)
  })

  it('verify vendor can see changes on the dashboard calendar', () => {
    globalActions.clickBack()
    availabilityPage.checkSpaceHasClosedSlotsWeekView(1, false)
  })

  it('verify vendor can open a slot in the week view', () => {
    cy.visit('bookings/vendor/1/availability?spaces[]=1&spaces[]=2&view=week')
    availabilityPage.selectSpace(1)
    availabilityPage.checkCellDisabled(1)
    availabilityPage.checkCellDisabled(2)
    availabilityPage.dragAndDrop(1, 2)
    availabilityPage.openSelectedSlots()
  })

  it('verify vendor can see changes on the week calendar', () => {
    availabilityPage.checkCellNotDisabled(1)
    availabilityPage.checkCellNotDisabled(2)
    availabilityPage.checkAllCellsOpen()
  })

  it('verify vendor can see changes on the month calendar', () => {
    availabilityPage.clickWeekViewToggle()
    availabilityPage.checkMonthCalendarHasPartiallyClosedSlots(0)
    globalActions.clickBack()
  })

  it('verify vendor can see changes on the dashboard calendar', () => {
    availabilityPage.checkCalendarIsFullyOpen()
    cy.get('.we-calendar-body-row .we-calendar-item')
      .not('.is-otherMonth')
      .not('.is-today')
      .not('.is-selected')
      .first()
      .click()
    availabilityPage.checkWeekCalendarIsFullyOpen()
  })

  it('verify vendor can close slots in the week view for another space', () => {
    cy.visit('bookings/vendor/1/availability?spaces[]=1&spaces[]=2&view=week')
    availabilityPage.selectSpace(2)
    availabilityPage.dragAndDrop(1, 2)
    availabilityPage.closeSelectedSlots(closingReason)
  })

  it('verify vendor can see changes', () => {
    availabilityPage.checkCellDisabled(1)
    availabilityPage.checkCellDisabled(2)
    availabilityPage.checkCellNotDisabled(3)
    globalActions.clickBack()
    availabilityPage.checkSpaceHasClosedSlotsWeekView(2, true)
  })

  it('verify vendor can close slots in the month view', () => {
    availabilityPage.openAvailabilityPage()
    cy.contains('.calendars-container .left tr td', dateToday).click()
    cy.contains('.calendars-container .right tr td', dateWeekAfter).click()
    availabilityPage.closeSelectedSlots()
  })

  it('verify vendor can see changes on the month calendar', () => {
    cy.get('.calendars-container td.closed').should((closedCell) => {
      // >7 because some dates at the month start and end are duplicated on the right and left calendars
      expect(closedCell.length).be.gte(7)
    })
  })

  it('verify vendor can see changes on the dashboard calendar', () => {
    dashboardPage.openVendorDashboardPage()
    cy.get('.we-calendar-item.small.is-disabled').should((closedCell) => {
      // check there are at least 2 closed cells
      // (hard to calculate exact number because current month can have different number of days)
      expect(closedCell.length).to.gt(1)
    })
    cy.waitForAction(() =>
      cy.get('.we-calendar-item.small.is-disabled').first().click(),
    )
    availabilityPage.checkSpaceHasClosedSlotsMonthView(1, dateToday)
  })

  it('verify vendor can open slots in the month view', () => {
    availabilityPage.openAvailabilityPage()
    cy.contains('.calendars-container .left tr td', dateToday).click()
    cy.contains('.calendars-container .right tr td', dateWeekAfter).click()
    availabilityPage.openSelectedSlots()
  })

  it('verify vendor can see changes on the month calendar', () => {
    cy.get('.calendars-container td.closed').should('not.exist')
  })
})

const teamMember: TeamMemberType = teamMemberData()

describe('Team member dashboard', () => {
  before(() => {
    startFresh()
    createTwoSpaces(vendor, spaceBody, false)
    profilePage.openTeamTab()
    profilePage.sendInvitationLink(teamMember.email)
    loginTeamMemberByEmailLink(teamMember.email)
    dashboardPage.openVendorDashboardPage()
  })

  it('verify team member has access to main functionality', () => {
    cy.get('.we-calendar-body').should('be.visible')
    cy.get('.bookings-vendor-page-header .option-selected').should(
      'to.contain',
      venue.venue_name,
    )
    cy.get('.bookings-content .calendar').should('be.visible')
    cy.visit('bookings/vendor/1/availability?spaces[]=1&spaces[]=2&view=week')
    cy.visit('bookings/vendor/1/availability?spaces[]=1&spaces[]=2&view=week')
    availabilityPage.selectSpace(1)
    availabilityPage.dragAndDrop(1, 2)
    availabilityPage.closeSelectedSlots()
    availabilityPage.checkCellDisabled(1)
    availabilityPage.checkCellDisabled(2)
    availabilityPage.checkCellNotDisabled(3)
  })
})
