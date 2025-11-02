import homePage from '@/pages/home'
import searchPage from '@/pages/search'
import {
  vendorProfileData,
  customerProfileData,
  ProfileType,
} from '@/data/base'
import { loginUser, logOutUser } from '@/chains/login'
import favorites from '@/pages/favorites'
import favoritesSelectors from '@/selectors/favorites'
import { startFresh } from '@/utils/common'
import addTwoSpaces from '@/utils/createTwoSpacesForSearch'
import searchSelectors from '@/selectors/search'

const user: ProfileType = customerProfileData()
const vendor: ProfileType = vendorProfileData()

describe('User favorites', () => {
  before(() => {
    startFresh()
    addTwoSpaces(vendor, false)
    loginUser(user)
    searchPage.openSearchPage()
  })

  beforeEach(() => {
    cy.restoreLocalStorage()
  })

  afterEach(() => {
    cy.saveLocalStorage()
  })

  it('verify user can see visit empty favorites page', () => {
    homePage.clickOnFavoriteSpaces()
    cy.get(searchSelectors.spaceCard).should('not.exist')
  })

  it('verify user can add space to favorites', () => {
    searchPage.openSearchPage()
    favorites.addSpaceToFavorites(0)
    favorites.checkSpaceIsAddedToFavorites(0)
  })

  it('verify user can click on the favorite space and be redirected to the space page', () => {
    homePage.clickOnFavoriteSpaces()
    cy.get(favoritesSelectors.favoriteSpaceCard)
      .eq(0)
      .invoke('removeAttr', 'target')
      .click()
    cy.url().should('include', '/customer/space/')
  })

  it('verify user can filter search results by favorites', () => {
    searchPage.openSearchPage()
    cy.get(`[data-filter="favoriteLocations"]`).scrollIntoView()
    cy.waitForAction(() => cy.get(`[data-filter="favoriteLocations"]`).click())
    searchPage.verifyFilterResult(1)
    favorites.checkSpaceIsAddedToFavorites(0)
  })

  it('verify user can remove space from favorites by clicking on the heart icon', () => {
    homePage.clickOnFavoriteSpaces()
    favorites.removeSpaceFromFavorites(0)
    logOutUser()
  })

  it('verify anonymous users cannot add spaces to favorites', () => {
    searchPage.openSearchPage()
    favorites.addSpaceToFavorites(0)
    cy.get('.modal__popup').should('be.visible')
  })
})
