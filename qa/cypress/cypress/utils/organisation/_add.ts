import { backendUrl } from '@/utils/getConfig'
import { OrganisationPublicBodyType } from '@/data/organisationPublicBody'
import Chainable = Cypress.Chainable
import Response = Cypress.Response

const _addOrganisation = (
  accessToken: string,
  orgBody: OrganisationPublicBodyType,
  organisationType: string,
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
): Chainable<Response<any>> =>
  cy.request({
    method: 'POST',
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    url: `${backendUrl}/api/organisation/${organisationType}`,
    body: orgBody,
    failOnStatusCode: false,
  })

export default _addOrganisation
