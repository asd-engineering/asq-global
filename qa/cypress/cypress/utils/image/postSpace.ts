const setRelationImagesToSpaceById = (
  token: string,
  spaceID: number,
  imageIDs: number[],
  spaceName: string,
) => {
  return cy.request({
    method: 'POST',
    headers: {
      Authorization: `Bearer ${token}`,
    },
    url: `api/image/space/${spaceID}/bulk`,
    failOnStatusCode: false,
    body: {
      images_ids: imageIDs,
      space_name: spaceName,
    },
  })
}

export default setRelationImagesToSpaceById
