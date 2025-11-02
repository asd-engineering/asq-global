const getImageBySpace = (token: string, id: number) => {
  return cy.request({
    method: 'GET',
    headers: {
      Authorization: `Bearer ${token}`,
    },
    url: `api/image/space/${id}`,
    failOnStatusCode: false,
  })
}

export default getImageBySpace
