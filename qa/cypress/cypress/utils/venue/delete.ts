import { backendUrl } from '@/utils/getConfig'
import Chainable = Cypress.Chainable
import Response = Cypress.Response

const deleteVenue = (
  accessToken: string,
  venueId: number,
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
): Chainable<Response<any>> =>
  cy.request({
    method: 'DELETE',
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    url: `${backendUrl}/api/venue/${venueId}/`,
    failOnStatusCode: false,
  })

export default deleteVenue
