const getImageByVenue = (token: string, id: number) => {
  return cy.request({
    method: 'GET',
    headers: {
      Authorization: `Bearer ${token}`,
    },
    url: `api/image/venue/${id}`,
    failOnStatusCode: false,
  })
}

export default getImageByVenue
