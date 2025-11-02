const fetchSpaceService = (accessToken: string) =>
  cy.request({
    method: 'GET',
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    url: 'api/service/space',
  })

export default fetchSpaceService
