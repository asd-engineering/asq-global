const getSpaceByVenue = (accessToken: string, id: number) =>
  cy.request({
    method: 'GET',
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    url: `/api/venue/${id}/space/`,
    failOnStatusCode: false,
  })

export default getSpaceByVenue
