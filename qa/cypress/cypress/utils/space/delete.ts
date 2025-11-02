const deleteSpace = (accessToken: string, id: number) =>
  cy.request({
    method: 'DELETE',
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    url: `api/space/${id}`,
    failOnStatusCode: false,
  })

export default deleteSpace
