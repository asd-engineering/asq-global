import homePage from '@/pages/home'
import { clickElement, shouldBeVisible, startFresh } from '@/utils/common'
import searchPage from '@/pages/search'
import globalActions from '@/pages/global'

describe('Home page', () => {
  before(() => {
    startFresh(true)
  })

  beforeEach(() => {
    homePage.openHomePage()
  })

  it('verify user can use home page search input and see paginated results', () => {
    cy.get('div.search-input input').fill('Amsterdam')
    cy.get('button.search-button').click()
    cy.url().should('contain', '/search?search=Amsterdam')

    cy.get('.page-pagination__pages').should('exist')
    cy.url().should('not.contain', '?page=1')
    cy.get('.page-pagination__pages').contains(2).click()
    cy.url().should('contain', '?page=2')
  })

  it('verify user can see highlighted locations block', () => {
    cy.get('.highlighted-locations').should('be.visible')
    cy.get('.highlighted-locations__list').should('be.visible')
  })

  it('verify user can use home page attendees input', () => {
    cy.get('.attendees-filter').should('be.visible')
    cy.get('.attendees-filter').type('25')
    cy.get('button.search-button').click()
    cy.url().should('contain', '/search?attendees=25')
    searchPage.attendeesCounter(' 25 ')
    searchPage.guestsPerSpace(25)
  })

  it('verify user can use home page MVO checkbox', () => {
    shouldBeVisible('.label-text', 'filter.label_social_venue')
    cy.get('.checkbox__icon').click()
    cy.get('.checkbox__icon').should('have.class', 'checked')
    cy.get('button.search-button').click()
    cy.url().should('contain', '/search?isSocial=true')
    cy.get('[data-filter="socialVenue"] button').should(
      'have.class',
      'highlighted',
    )
  })

  it('verify user can visit city page from right menu', () => {
    homePage.openMenu()
    clickElement('.list-item-content__title', 'header.tab_label_cities')
    homePage.checkLocationTabItemsVisible()
    homePage.selectMenuItem()
  })

  it('verify user can visit region page from right menu', () => {
    homePage.openMenu()
    clickElement('.list-item-content__title', 'header.tab_label_regions')
    homePage.checkLocationTabItemsVisible()
    homePage.selectMenuItem()
  })

  it('verify user can see more items in the right menu', () => {
    homePage.openMenu()
    clickElement('.list-item-content__title', 'header.tab_label_more')
    cy.get('ul.menu-popup-list a[href]').should('have.length.greaterThan', 0)
    globalActions.clickBack()
    shouldBeVisible('.list-item-content__title', 'header.home')
  })

  it('verify user can visit helpdesk page', () => {
    homePage.openMenu()
    clickElement('.list-item-content__title', 'header.tab_label_more')
    clickElement('.list-item-content__title', 'header.faq')
    cy.url().should('contain', '/helpdesk')
    shouldBeVisible('.helpdesk__header', 'helpdesk.title')
    shouldBeVisible('.helpdesk__content', 'helpdesk.subtitle')
    shouldBeVisible('.helpdesk__footer__actions', 'helpdesk.footer.email')
  })

  it('verify user can visit how to page', () => {
    homePage.openMenu()
    clickElement('.list-item-content__title', 'header.tab_label_more')
    clickElement('.list-item-content__title', 'how_to.title')
    cy.url().should('contain', '/how-to')
    shouldBeVisible('.how-to-title', 'how_to.title')
  })

  it('verify user can visit about us page', () => {
    homePage.openMenu()
    clickElement('.list-item-content__title', 'header.tab_label_more')
    clickElement('.list-item-content__title', 'header.about_us')
    cy.url().should('contain', '/about-us')
    cy.get('.about-us').should('be.visible')
  })
})
