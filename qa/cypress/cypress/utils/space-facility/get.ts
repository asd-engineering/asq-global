const getSpaceFacility = (accessToken: string, id: number) =>
  cy.request({
    method: 'GET',
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    url: `/api/space/${id}/facility/`,
    failOnStatusCode: false,
  })

export default getSpaceFacility
