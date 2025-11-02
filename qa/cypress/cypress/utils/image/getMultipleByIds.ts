const getImagesById = (token: string, IDs: number[]) => {
  return cy.request({
    method: 'POST',
    headers: {
      Authorization: `Bearer ${token}`,
    },
    url: `api/images/`,
    failOnStatusCode: false,
    body: {
      images_ids: IDs,
      height: 100,
      width: 100,
    },
  })
}

export default getImagesById
