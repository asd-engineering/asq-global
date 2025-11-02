/* eslint-disable cypress/unsafe-to-chain-command */
// ***********************************************
// This example commands.ts shows you how to
// create various custom commands and overwrite
// existing commands.
//
// For more comprehensive examples of custom
// commands please read more here:
// https://on.cypress.io/custom-commands
// ***********************************************
//
import checkHttpResponse from '@/utils/check/httpResponse'
import { ProfileType, userData } from '@/data/base'
import 'cypress-localstorage-commands'
import 'cypress-wait-until'
import { ToDo } from '@/global'
import { backendUrl, defaultLocale } from '@/utils/getConfig'
import Chainable = Cypress.Chainable

// Overwrite logging => terminal
Cypress.Commands.overwrite('log', (subject, message) => cy.task('log', message))

// Login
Cypress.Commands.add('getAccessToken', (strategy = 'dev') => {
  if (strategy === 'dev') {
    cy.request(
      'POST',
      `${backendUrl}/api/account/registration/`,
      userData(),
    ).then((resp) => {
      checkHttpResponse(resp, 201)

      cy.request(
        'GET',
        `${backendUrl}/qa/account/login?account_id=${resp.body.account_id}`,
      ).then((response) => {
        checkHttpResponse(response, 200)
        return response.body.access_token
      })
    })
  }
})

// Get token by email
Cypress.Commands.add('getTokensByEmail', (email: string) => {
  cy.request('GET', `${backendUrl}/qa/account/login?email=${email}`).then(
    (response) => {
      checkHttpResponse(response, 200)
      return response.body
    },
  )
})

// Emulate space calendar synchronization
Cypress.Commands.add('syncSpaceCalendar', (spaceId: string) => {
  cy.request(
    'GET',
    `${backendUrl}/qa/trigger/agenda-sync?space_id=${spaceId}`,
  ).then((response) => {
    checkHttpResponse(response, 200)
    return response.body
  })
})

// Get login token by email
Cypress.Commands.add('getLoginTokensByEmail', (email: string) => {
  cy.request('POST', `${backendUrl}/api/account/auth-token/`, {
    login: email,
  }).then((response) => {
    checkHttpResponse(response, 200)
    return response.body
  })
})

Cypress.Commands.add(
  'getTeamMemberVerificationRequestLinkByEmail',
  (email = 'test@test.com') => {
    cy.request(
      'GET',
      `${backendUrl}/qa/account/validation_token?email=${email}`,
      {},
    ).then((response) => {
      checkHttpResponse(response, 200)
      return response.body
    })
  },
)

// Get token by source(email or phone)
Cypress.Commands.add('getValidationTokens', (source: string, data: string) => {
  cy.request(
    'GET',
    `${backendUrl}/qa/account/validation_token?${source}=${data}`,
  ).then((response) => {
    checkHttpResponse(response, 200)
    return response.body
  })
})

Cypress.Commands.add('loginAsAdmin', () => {
  cy.request('GET', `${backendUrl}/qa/account/login/admin`).then((resp) => {
    const vuexAuthentication = {
      authentication: {
        accessToken: resp.body.access_token,
        refreshToken: resp.body.refresh_token,
      },
    }
    cy.setLocalStorage('vuex', JSON.stringify(vuexAuthentication))
    cy.wrap(null).should(() => {
      expect(localStorage.getItem('vuex')).to.equal(
        JSON.stringify(vuexAuthentication),
      )
    })
  })
})

Cypress.Commands.add('makeAdmin', () => {
  // eslint-disable-next-line  @typescript-eslint/no-empty-function
  cy.request('GET', `${backendUrl}/qa/db/make_admin`).then(() => {})
})

Cypress.Commands.add(
  'formRequest',
  (
    method: string,
    url: string,
    formData: FormData,
    accessToken: string,
    done: ToDo,
  ) => {
    const xhr = new XMLHttpRequest()
    xhr.open(method, `${backendUrl}/${url}`, false)
    xhr.setRequestHeader('Authorization', `Bearer ${accessToken}`)
    xhr.onload = () => {
      done(xhr)
    }
    xhr.onerror = () => {
      done(xhr)
    }
    xhr.send(formData)
  },
)

// db/mock
// db/setup
// db/reset
// db/truncate
Cypress.Commands.add('backendDB', (dbType: string) => {
  cy.request({
    method: 'GET',
    headers: {
      Accept: 'text/event-stream',
    },
    url: `${backendUrl}/qa/db/${dbType}`,
    failOnStatusCode: false,
    body: {},
    timeout: 35000,
  }).then((resp) => {
    checkHttpResponse(resp, 200, 'text/event-stream')
  })
})

Cypress.Commands.add('redisDB', (dbType: string) => {
  cy.request({
    method: 'GET',
    headers: {
      Accept: 'application/json',
    },
    url: `${backendUrl}/qa/redis/${dbType}`,
    failOnStatusCode: false,
    body: {},
    timeout: 15000,
  }).then((resp) => {
    checkHttpResponse(resp, 200, 'application/json')
  })
})

Cypress.Commands.add('registerUser', (userInfo: ProfileType) => {
  return cy
    .request('POST', `${backendUrl}/api/account/registration/`, userInfo)
    .then((resp) => checkHttpResponse(resp, 201))
})

Cypress.Commands.add('getValidationToken', (email: string) => {
  cy.request(
    'GET',
    `${backendUrl}/qa/account/validation_token?email=${email}`,
  ).then((resp) => {
    checkHttpResponse(resp, 200)
    // ToDo: Move base64 logic to qa endpoint.
    // Backend logic at: backend/apps/account/mixins/account_mixin.py
    const { body } = resp
    const base64EncodedToken = Buffer.from(
      `${body.token}:${body.account.email}:None`,
    ).toString('base64')
    return base64EncodedToken.replace('=', '') // browser will fail on = sign.
  })
})

Cypress.Commands.add(
  'fill',
  {
    prevSubject: 'element',
  },
  ($subject, value: string) => {
    return cy.wrap($subject).clear().invoke('val', value).trigger('input')
  },
)

Cypress.Commands.add('i18n', (key: string) => {
  return cy.task('i18n', { locale: defaultLocale, key })
})

Cypress.Commands.add(
  'createDiscountCouponSpace',
  (
    spaceId: number,
    couponCode: string,
    discountSize: number,
    isMultiUse: boolean,
    usageLimit: number,
  ) => {
    cy.request(
      'GET',
      `${backendUrl}/qa/query/create_coupon?space_id=${spaceId}&code=${couponCode}&discount=${discountSize}&is_multi_use=${isMultiUse}&usage_limit=${usageLimit}`,
    ).then((resp) => {
      checkHttpResponse(resp, 200)
    })
  },
)

Cypress.Commands.add(
  'createDiscountCouponVenue',
  (
    venueId: number,
    couponCode: string,
    discountSize: number,
    isMultiUse: boolean,
    usageLimit: number,
  ) => {
    cy.request(
      'GET',
      `${backendUrl}/qa/query/create_coupon?venue_id=${venueId}&code=${couponCode}&discount=${discountSize}&is_multi_use=${isMultiUse}&usage_limit=${usageLimit}`,
    ).then((resp) => {
      checkHttpResponse(resp, 200)
    })
  },
)

Cypress.Commands.add(
  'setBookingStatus',
  (bookingId: number, status: string) => {
    // Status types:
    // 1. passed
    // 2. paid
    // 3. expired
    cy.request(
      'GET',
      `${backendUrl}/qa/trigger/booking?booking_id=${bookingId}&status=${status}`,
    ).then((resp) => {
      checkHttpResponse(resp, 200)
    })
  },
)

Cypress.Commands.add('getTokenAndEmail', (customerData: ProfileType) => {
  return cy
    .request('POST', `${backendUrl}/api/account/registration/`, customerData)
    .then((resp) => {
      checkHttpResponse(resp, 201)
      return cy
        .request(
          'GET',
          `${backendUrl}/qa/account/login?account_id=${resp.body.account_id}`,
        )
        .then((response) => {
          checkHttpResponse(response, 200)
          const result: Record<string, string> = {
            access_token: response.body.access_token,
          }
          if (response.body.email) {
            result.email = response.body.email
          }
          return result
        })
    })
})

Cypress.Commands.add(
  'checkElementHasValue',
  (selector: string, value: string) => {
    cy.get(selector).contains(value).should('exist')
  },
)

Cypress.Commands.add('expectedFail', (testFunction: () => void) => {
  cy.wrap(null).then(() => {
    cy.once('fail', (error) => {
      Cypress.log({
        name: 'expectedFail',
        message: 'Test failed as expected',
        consoleProps: () => error,
      })
      return false
    })
    testFunction()
  })
})

Cypress.Commands.add(
  'waitForAction',
  (
    action: () => Chainable,
    url: string | RegExp = '/graphql',
    method = 'POST',
  ) => {
    cy.intercept(method, url).as('request')
    action()
    cy.wait('@request')
  },
)
