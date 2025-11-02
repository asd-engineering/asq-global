import mainPageSelectors from '@/selectors/mainPage'
import { loginExistingUser, loginUser, logOutUser } from '@/chains/login'
import { customerProfileData } from '@/data/base'
import { ToDo } from '@/global'

const user: ToDo = customerProfileData()

function validateHomePage() {
  cy.location().should((loc) => {
    expect(loc.search).to.eq('')
    expect(loc.pathname).to.eq('/')
  })
}

function validateUserNotLoggedIn() {
  cy.i18n('profile.side_menu.account')
    .then((text) => {
      cy.get(mainPageSelectors.menuContent).contains(text).should('not.exist')
    })
    .then(() => {
      // tokens have been cleared
      const vuexData = localStorage.getItem('vuex')
      const startIndex = vuexData.indexOf('"authentication":')
      const endIndex = vuexData.indexOf('},"booking":')

      const authenticationData = `${vuexData.substring(startIndex, endIndex)}}`
      expect(authenticationData).to.equal(
        '"authentication":{"accessToken":"","refreshToken":""}',
      )
    })
}

function validateUserLogin() {
  cy.location().should((loc) => {
    expect(loc.search).to.eq('')
    expect(loc.pathname).to.eq('/profile/account')
  })
}

function logoutViaProfilePage() {
  cy.get('.logout.desktop').click()
  cy.location().should((loc) => {
    expect(loc.search).to.eq('')
    expect(loc.pathname).to.eq('/')
  })
}

function verifyUserNotLoginAndTokenNotExist() {
  cy.get('.header div.avatar')
    .should('not.exist')
    .then(() => {
      //   // tokens have been cleared
      const vuexData = localStorage.getItem('vuex')
      const startIndex = vuexData.indexOf('"authentication":')
      const endIndex = vuexData.indexOf('},"booking":')

      const authenticationData = `${vuexData.substring(startIndex, endIndex)}}`
      expect(authenticationData).to.equal(
        '"authentication":{"accessToken":"","refreshToken":""}',
      )
    })
}

describe('Logout', () => {
  before(() => {
    cy.clearLocalStorage()
    loginUser(user)
  })

  it('should be able to logout the user', () => {
    logOutUser()
    validateHomePage()
    validateUserNotLoggedIn()
  })

  it('should be able to logout the user from the profile page', () => {
    loginExistingUser(user.email)
    cy.visit('profile/account')
    validateUserLogin()
    logoutViaProfilePage()
    verifyUserNotLoginAndTokenNotExist()
  })
})
