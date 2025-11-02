import { ToDo } from '@/global'

const patchSpace = (accessToken: string, id: number, body: ToDo) =>
  cy.request({
    method: 'PATCH',
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    url: `api/space/${id}/`,
    body,
    failOnStatusCode: false,
  })

export default patchSpace
