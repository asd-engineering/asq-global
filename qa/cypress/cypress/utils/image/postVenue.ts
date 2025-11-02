const setRelationImagesToVenueById = (
  token: string,
  venueID: number,
  imageIDs: number[],
  venueName: string,
) => {
  return cy.request({
    method: 'POST',
    headers: {
      Authorization: `Bearer ${token}`,
    },
    url: `api/image/venue/${venueID}/bulk`,
    failOnStatusCode: false,
    body: {
      images_ids: imageIDs,
      venue_name: venueName,
    },
  })
}

export default setRelationImagesToVenueById
