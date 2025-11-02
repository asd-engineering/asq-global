import { ToDo } from '@/global'

const patchServicesVenueBulk = (accessToken: string, body: ToDo) =>
  cy.request({
    method: 'PATCH',
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    url: `/api/venue/services/bulk`,
    failOnStatusCode: false,
    body,
    followRedirect: true,
  })

export default patchServicesVenueBulk
