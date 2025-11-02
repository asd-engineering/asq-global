import { backendUrl } from '@/utils/getConfig'
import Chainable = Cypress.Chainable
import Response = Cypress.Response

const activateVenue = (
  accessToken: string,
  venueID: number,
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
): Chainable<Response<any>> =>
  cy.request({
    method: 'PATCH',
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    url: `${backendUrl}/api/venue/${venueID}`,
    body: { is_active: true },
    failOnStatusCode: false,
  })

export default activateVenue
