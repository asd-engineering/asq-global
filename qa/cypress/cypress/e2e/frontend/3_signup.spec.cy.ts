import homePage from '@/pages/home'
import signUpPane from '@/pages/signUp'
import verifyEmailPopup from '@/pages/verifyEmail'
import randomEmail from '@/utils/randomEmail'
import randomPhone from '@/utils/randomPhone'
import { clickElement } from '@/utils/common'
import { ToDo } from '@/global'

const email: ToDo = randomEmail()
const _newEmail = `updated_${randomEmail()}`
const testFirstName = 'Test'
const testLastName = 'User'

describe('Sign up', () => {
  beforeEach(() => {
    homePage.openHomePage()
    clickElement('button', 'login.link_url_label')
  })
  it('should open the Create an account modal', () => {
    signUpPane.verifySignUpModalContent()
  })
  it('should open Login modal when Login button is selected', () => {
    signUpPane.clickLogin()
  })
  it('should open the Sign Up modal as Vendor', () => {
    signUpPane.decideUserTypeRegistration('venue')
    signUpPane.verifySignUpModal()
  })
  it('should open the Sign Up modal as Booker', () => {
    signUpPane.decideUserTypeRegistration('tenant')
    signUpPane.verifySignUpModal()
  })
  it('should close the modal when clicked Close button', () => {
    signUpPane.clickClose()
  })
  it('should redirect back to choosing vendor/booker', () => {
    signUpPane.decideUserTypeRegistration('tenant')
    signUpPane.clickVendorBooker()
    signUpPane.verifySignUpModalContent()
  })
  it('should redirect back to choosing vendor/booker', () => {
    signUpPane.decideUserTypeRegistration('venue')
    signUpPane.clickVendorBooker()
    signUpPane.verifySignUpModalContent()
  })
  it('should close the modal when clicked outside', () => {
    signUpPane.clickOutsideModal()
  })
  describe('"Create your account" modal', () => {
    beforeEach(() => {
      signUpPane.decideUserTypeRegistration('venue')
    })
    it('should close the modal when clicked Close button', () => {
      signUpPane.clickClose()
    })
    it('should open Login modal when Login button is selected', () => {
      signUpPane.clickLogin()
    })
    it('should open Sign Up using email modal', () => {
      signUpPane.clickSignUpWithEmail()
      signUpPane.verifySignUpUsingEmailModal()
    })
    it('should close the modal when clicked outside', () => {
      signUpPane.clickOutsideModal()
    })
    describe('Sign up using email', () => {
      beforeEach(() => {
        signUpPane.clickSignUpWithEmail()
      })
      it('should redirect to the "Just one more thing" when all the fields are filled with proper values', () => {
        signUpPane.enterFirstName(testFirstName)
        signUpPane.enterLastName(testLastName)
        signUpPane.enterPhoneNumber(randomPhone())
        signUpPane.enterEmail(`1${email}`)
        signUpPane.clickSignUp()
        signUpPane.verifySignUpVerifyModal(email)
      })
      it('should highlight First Name if filled with improper data', () => {
        signUpPane.enterFirstName('Name1')
        signUpPane.clickSignUp()
        signUpPane.verifyError('first_name')
      })
      it('should highlight Last Name if filled with HTML injection', () => {
        signUpPane.enterLastName('<a href=google.com>Name</a>')
        signUpPane.clickSignUp()
        signUpPane.verifyError('first_name')
      })
      it('should not redirect if form is empty', () => {
        signUpPane.clickSignUp()
        signUpPane.verifyError('first_name')
        signUpPane.verifyErrorPhone()
        signUpPane.verifyError('email')
        signUpPane.verifyError('last_name')
        signUpPane.verifySignUpUsingEmailModal()
      })
      it('Sign up with email and update email on email verification popup', () => {
        signUpPane.enterFirstName(testFirstName)
        signUpPane.enterLastName(testLastName)
        signUpPane.enterPhoneNumber(randomPhone())
        signUpPane.enterEmail(email)
        signUpPane.clickSignUp()
        verifyEmailPopup.clickChangeEmailAddress()
        verifyEmailPopup.typeNewEmail(_newEmail)
        verifyEmailPopup.clickUpdateEmail()
      })
      it('should close the modal when clicked Close button', () => {
        signUpPane.clickClose()
      })
      it('should redirect back to choosing vendor/booker', () => {
        signUpPane.clickVendorBooker()
        signUpPane.verifySignUpModalContent()
      })
      it('should close the modal when clicked outside', () => {
        signUpPane.clickOutsideModal()
      })
    })
  })
})

describe('Become a host button', () => {
  before(() => {
    homePage.openHomePage()
  })

  it(`should see the Become a host button in a header and click it`, () => {
    cy.expectedFail(() => {
      clickElement('.button-marnix', 'header.link_label_host')
    })
  })

  it(`should click Become a host button and see signup modal`, () => {
    cy.url().should('contain', '/vendor')
    clickElement(
      '.vendor-home-header__register button',
      'home.vendor.heading.actions.register',
    )
    cy.get('.sign-up-wrapper').should('be.visible')
  })
})
