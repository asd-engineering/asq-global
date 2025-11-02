import { frontendUrl } from '@/utils/getConfig'

export const mock = {
  searchResponse: (
    fixture = 'graphql',
    lat = '52.3946248',
    lng = '4.892453199999999',
  ) => {
    cy.fixture(fixture).then((file) => {
      cy.intercept('POST', `${frontendUrl}/search?lat=${lat}&lng=${lng}`, file)
    })
  },
  searchResponseAmsterdamCentraal: (
    fixture = 'graphqlAmsterdamCentraal',
    lat = '52.37905319999999',
    lng = '4.9003621',
  ) => {
    cy.fixture(fixture).then((file) => {
      cy.intercept(
        'POST',
        `${frontendUrl}/search?lat=${lat}&lng=${lng}&place=Amsterdam%20Centraal%2C%20Stationsplein%2C%20Amsterdam%2C%20Nederland`,
        file,
      )
    })
  },
  sentryRequest: () => {
    cy.intercept('POST', /\/api\/[0-9]*\/store\/\?sentry_key=.*/, {})
  },
  allSearchRequests: () => {
    cy.fixture('graphql').then((file) => {
      cy.intercept(
        'POST',
        /\/search\?lat=[0-9]*.[0-9]*&lng=[0-9]*.[0-9]*/,
        file,
      ) // regex finds every search request with any lat & lng
    })
  },
}

export const mockAll = (): void => {
  // https://github.com/cypress-io/cypress-example-recipes/pull/170/commits/cdd76b014ef2808f63b18f5af0a464a10aae8e9f
  // https://unpkg.com/unfetch@4.1.0/dist/unfetch.umd.js
  /* eslint no-param-reassign: ["error", { "props": false }] */
  cy.readFile('cypress/support/unfetch.umd.js').then((file) => {
    const opts = {
      onBeforeLoad(win) {
        delete win.fetch
        win.eval(file)
        win.fetch = win.unfetch
      },
    }
    cy.visit('/', { ...opts })
  })
  mock.searchResponse()
  mock.sentryRequest()
  mock.allSearchRequests()
}

export default mockAll
