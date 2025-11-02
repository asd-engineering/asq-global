import { backendUrl } from '@/utils/getConfig'
import Chainable = Cypress.Chainable
import Response = Cypress.Response

// eslint-disable-next-line @typescript-eslint/no-explicit-any
const getVenue = (accessToken: string, id: number): Chainable<Response<any>> =>
  cy.request({
    method: 'GET',
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    url: `${backendUrl}/api/venue/${id}/`,
    failOnStatusCode: false,
  })

export default getVenue
