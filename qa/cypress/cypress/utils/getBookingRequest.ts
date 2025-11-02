import { backendUrl } from '@/utils/getConfig'
import Chainable = Cypress.Chainable

const getBookingRequest = (email: string): Chainable<void> => {
  return cy.getTokensByEmail(email).then((body) => {
    cy.fixture('getBookingRequestBody').then((bookingFixture) => {
      cy.request({
        method: 'POST',
        url: `${backendUrl}/graphql`,
        headers: {
          Authorization: `Bearer ${body.access_token}`,
        },
        body: bookingFixture,
      })
    })
  })
}

export default getBookingRequest
