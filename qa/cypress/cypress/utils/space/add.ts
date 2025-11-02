import { backendUrl } from '@/utils/getConfig'
import { SpaceBodyType } from '@/data/spaceBody'
import Chainable = Cypress.Chainable
import Response = Cypress.Response

const addSpace = (
  accessToken: string,
  body: SpaceBodyType,
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
): Chainable<Response<any>> => {
  return cy.request({
    method: 'POST',
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    url: `${backendUrl}/api/space/`,
    body,
    failOnStatusCode: false,
  })
}

export default addSpace
