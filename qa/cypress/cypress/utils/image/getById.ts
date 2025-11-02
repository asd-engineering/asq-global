const getImageById = (token: string, id: number) => {
  return cy.request({
    method: 'GET',
    headers: {
      Authorization: `Bearer ${token}`,
    },
    url: `api/image/${id}`,
    failOnStatusCode: false,
  })
}

export default getImageById
