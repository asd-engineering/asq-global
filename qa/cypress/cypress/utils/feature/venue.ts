const featureVenue = (accessToken: string) =>
  cy.request({
    method: 'GET',
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    url: 'api/feature/venue',
  })

export default featureVenue
