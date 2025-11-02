const getSpaceConfiguration = (accessToken: string, id: number) =>
  cy.request({
    method: 'GET',
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    url: `/api/space/${id}/configuration`,
    failOnStatusCode: false,
  })

export default getSpaceConfiguration
