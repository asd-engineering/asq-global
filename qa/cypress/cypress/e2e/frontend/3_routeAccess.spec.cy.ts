import homePage from '@/pages/home'
import { login, loginUser } from '@/chains/login'
import organisationDetailsPage from '@/pages/organisationDetails'
import { customerProfileData } from '@/data/base'
import profile from '@/pages/profile'
import { clickElement } from '@/utils/common'

describe('Route access for customer', () => {
  beforeEach(() => {
    homePage.openHomePage()
    loginUser(customerProfileData())
  })

  it('should not be able to access organisation page', () => {
    profile.openOrganisationTab()
    profile.verifyNotFoundPage()
  })

  it('should not be able to access financial page', () => {
    profile.openFinanceTab()
    profile.verifyNotFoundPage()
  })

  it('should not be able to access team members page', () => {
    profile.openTeamTab()
    profile.verifyNotFoundPage()
  })
})

describe('Route Access for vendor', () => {
  beforeEach(() => {
    login('VENDOR')
  })

  it('should not be able to reach team members page when has no organisation created', () => {
    cy.visit('profile/account')
    clickElement('.menu-item-link', 'profile.side_menu.team')
    // after click on Team section, the page should be redirected to the organisation page
    organisationDetailsPage.verifyOnboardingIsOpened()
  })
})
