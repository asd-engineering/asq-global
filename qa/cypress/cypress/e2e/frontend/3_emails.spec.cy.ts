import { loginUser, loginExistingUser } from '@/chains/login'
import { vendorProfileData, customerProfileData } from '@/data/base'
import homePage from '@/pages/home'
import emailsClient from '@/pages/emails'
import createVenueWithSpaceAndActivate from '@/utils/steps/createVenueWithSpaceAndActivate'
import createBookingRequest from '@/utils/steps/createBookingRequest'
import spaceBodyManual from '@/data/spaceBodyManual'
import spaceBody from '@/data/spaceBody'
import spaceBodyLongTimeRefund from '@/data/spaceBodyLongRefund'
import createBooking from '@/utils/steps/createBooking'
import bookingPage from '@/pages/booking'
import profilePage from '@/pages/profile'
import randomEmail from '@/utils/randomEmail'
import organisationDetailsPage from '@/pages/organisationDetails'
import { baseAsqDetails } from '@/data/settings'
import getEmails from '@/utils/getEmails'
import loginModal from '@/pages/login'
import { startFresh } from '@/utils/common'

const vendorUser = vendorProfileData()
const customerUser = customerProfileData()
const teamMember = randomEmail()

const cancelBooking = () => {
  loginExistingUser(customerUser.email)
  emailsClient.clearEmails()
  bookingPage.openOrder()
  bookingPage.cancelBookingAsCustomer()
  bookingPage.verifyCancelled()
}

describe('Signup/login emails verification', () => {
  before(() => {
    startFresh()
    homePage.openHomePage()
    emailsClient.clearEmails()
    loginUser(vendorUser)
  })

  it('Vendor should receive registration email', () => {
    cy.i18n('email_engine.signup_email_verification').then((loc) => {
      emailsClient.verifyEmailAPI(vendorUser.email, loc.text, loc.title, false)
    })
  })

  it('Vendor should receive welcome email', () => {
    cy.i18n('email_engine.welcome_email').then((loc) => {
      emailsClient.verifyEmailAPI(
        vendorUser.email,
        loc.block_1,
        loc.title,
        false,
      )
    })
  })

  it('Register new guest user', () => {
    emailsClient.clearEmails()
    loginUser(customerUser)
  })

  it('Customer should receive registration email', () => {
    cy.i18n('email_engine.signup_email_verification').then((loc) => {
      emailsClient.verifyEmailAPI(
        customerUser.email,
        loc.text,
        loc.title,
        false,
      )
    })
  })

  it('Login as a vendor user', () => {
    emailsClient.clearEmails()
    cy.getLoginTokensByEmail(vendorUser.email)
    cy.wait(2000) // eslint-disable-line cypress/no-unnecessary-waiting
  })

  it('Vendor should receive login email', { retries: 3 }, () => {
    cy.i18n('email_engine.login_email_verification').then((loc) => {
      emailsClient.verifyEmailAPI(vendorUser.email, loc.text, loc.title)
    })
  })

  it('Login as a guest user', () => {
    emailsClient.clearEmails()
    cy.getLoginTokensByEmail(customerUser.email)
    cy.wait(2000) // eslint-disable-line cypress/no-unnecessary-waiting
  })

  it('Customer should receive login email', () => {
    cy.i18n('email_engine.login_email_verification').then((loc) => {
      emailsClient.verifyEmailAPI(customerUser.email, loc.text, loc.title)
    })
  })
})

describe('Email for booking request', () => {
  it('Create new users and booking request', () => {
    createVenueWithSpaceAndActivate(vendorUser, 'default', spaceBodyManual)
    createBookingRequest(customerUser)
  })

  it(
    'Guest must receive booking request confirmation email (booking_request_created_for_customer)',
    {
      retries: 2,
    },
    () => {
      cy.i18n('email_engine.booking_request_created_for_customer', (loc) => {
        emailsClient.verifyEmailAPI(
          customerUser.email,
          loc.text.slice(0, 111),
          loc.title,
        )
      })
    },
  )

  it('Decline booking as vendor', () => {
    homePage.openHomePage()
    loginExistingUser(vendorUser.email)
    bookingPage.openBooking('1')
    emailsClient.clearEmails()
    bookingPage.clickDecline()
    bookingPage.verifyDeclined(customerUser)
  })

  it(
    'Guest must receive booking request declined email (booking_request_declined)',
    {
      retries: 2,
    },
    () => {
      cy.i18n('email_engine.booking_request_declined').then((loc) => {
        emailsClient.verifyEmailAPI(
          customerUser.email,
          loc.text.slice(0, 65),
          loc.title,
          false,
        )
      })
    },
  )

  function extractEmailToken(emailContent: string): string | null {
    const tokenPattern = /email_token=([a-zA-Z0-9]+)/
    const match = emailContent.match(tokenPattern)
    return match ? match[1] : null
  }

  // TODO: Figure out why email doesn't arrive
  it.skip(
    'Guest must be able to follow the booking link and end up on the booking page having been logged in',
    {
      retries: 2,
    },
    () => {
      cy.expectedFail(() => {
        getEmails().then((emailList) => {
          emailList.body.data.forEach((email) => {
            if (email.recipients_envelope[0] === customerUser.email) {
              const userToken = extractEmailToken(email.source)
              cy.log(`User token: ${userToken}`)
              cy.visit(`?${userToken}&redirect_url=/bookings/1`)
              loginModal.verifyLoggedIn()
            }
          })
        })
      })
    },
  )
})

describe('Email for Team Membership invitation', () => {
  it('Login as Vendor and send the Team Membership invitation', () => {
    createVenueWithSpaceAndActivate(vendorUser, 'default', spaceBody)
    profilePage.openTeamTab()
    emailsClient.clearEmails()
    profilePage.sendInvitationLink(teamMember)
  })

  it('Team Member should receive invitation email', () => {
    cy.i18n('email_engine.team_membership_invitation').then((loc) => {
      emailsClient.verifyEmailAPI(teamMember, loc.text.slice(0, 20), loc.title)
    })
  })
})

describe('Email for cancelled booking with refund (booking_cancelled_by_customer_with_refund)', () => {
  it('Create new users and booking request', () => {
    createVenueWithSpaceAndActivate(vendorUser, 'default', spaceBody)
    createBooking(customerUser)
    bookingPage.saveMollieLink()
    bookingPage.payBooking()
  })

  it(
    'Vendor receive email about completely paid order',
    {
      retries: 2,
    },
    () => {
      cy.i18n('email_engine.order_paid').then((loc) => {
        emailsClient.verifyEmailAPI(vendorUser.email, loc.title, null, false)
      })
    },
  )

  it('Cancel booking as a guest', () => {
    cancelBooking()
  })

  it(
    'Vendor must receive cancelled booking email (booking_cancelled_by_customer_with_refund)',
    {
      retries: 2,
    },
    () => {
      cy.i18n('email_engine.booking_cancelled_by_customer_with_refund').then(
        (loc) => {
          emailsClient.verifyEmailAPI(
            vendorUser.email,
            loc.text.slice(-185),
            loc.title,
            false,
          )
        },
      )
    },
  )
})

describe('Email for cancelled booking without refund', () => {
  it('Create new users and booking request', () => {
    createVenueWithSpaceAndActivate(
      vendorUser,
      'default',
      spaceBodyLongTimeRefund,
    )
    createBooking(customerUser)
    bookingPage.saveMollieLink()
    bookingPage.payBooking()
  })

  it('Cancel booking as a guest', () => {
    cancelBooking()
  })

  it(
    'Vendor should receive cancelled booking email(booking_cancelled_by_customer_without_refund)',
    {
      retries: 2,
    },
    () => {
      cy.i18n('email_engine.booking_cancelled_by_customer_without_refund').then(
        (loc) => {
          emailsClient.verifyEmailAPI(
            vendorUser.email,
            loc.text.slice(-220),
            loc.title,
            false,
          )
        },
      )
    },
  )
})

describe('Email for host after the organization creation (host_welcome)', () => {
  before(() => {
    startFresh()
    loginUser(vendorUser)
    homePage.closeMenu()
  })

  it('should create a private organization', () => {
    cy.visit('vendor/onboarding/organisation-details')
    emailsClient.clearEmails()

    // Organisation Page
    organisationDetailsPage.verifyOnboardingIsOpened()
    organisationDetailsPage.enterOrganisationName(
      baseAsqDetails.fullCompanyName,
    )
    organisationDetailsPage.clickOnFirstItem()
    organisationDetailsPage.enterVAT(baseAsqDetails.vatNumber)
    organisationDetailsPage.changeVATRate()
    organisationDetailsPage.clickContinue()
  })

  it(
    'Vendor should receive host welcome email(host_welcome)',
    {
      retries: 2,
    },
    () => {
      cy.i18n('email_engine.first_organisation_created').then((loc) => {
        emailsClient.verifyEmailAPI(
          vendorUser.email,
          loc.block_6,
          loc.title,
          false,
        )
      })
    },
  )
})
