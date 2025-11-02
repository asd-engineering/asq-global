const fetchVenueService = (accessToken: string) =>
  cy.request({
    method: 'GET',
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    url: 'api/service/venue/',
  })

export default fetchVenueService
