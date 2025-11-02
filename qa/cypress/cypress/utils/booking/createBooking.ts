import { backendUrl } from '@/utils/getConfig'
import Chainable = Cypress.Chainable
import Response = Cypress.Response

const createBooking = (
  accessToken: string,
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  body: any,
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
): Chainable<Response<any>> => {
  return cy.request({
    method: 'POST',
    url: `${backendUrl}/api/booking/space`,
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    body,
    failOnStatusCode: false,
  })
}

export default createBooking
