import { backendUrl } from '@/utils/getConfig'
import { SpaceConfigurationBodyType } from '@/data/spaceConfigurationBody'
import Chainable = Cypress.Chainable
import Response = Cypress.Response

const addSpaceConfiguration = (
  accessToken: string,
  id: number,
  body: SpaceConfigurationBodyType,
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
): Chainable<Response<any>> =>
  cy.request({
    method: 'POST',
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    url: `${backendUrl}/api/space/${id}/configuration/bulk`,
    body,
    failOnStatusCode: false,
  })

export default addSpaceConfiguration
