import { ToDo } from '@/global'

const addServicesVenueBulk = (accessToken: string, body: ToDo) =>
  cy.request({
    method: 'POST',
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    url: `/api/venue/services/bulk/`,
    failOnStatusCode: false,
    body,
  })

export default addServicesVenueBulk
