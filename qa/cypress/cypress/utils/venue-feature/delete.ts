const deleteFeatureVenue = (
  accessToken: string,
  venueID: number,
  deleteFeatureList: number[],
) =>
  cy.request({
    method: 'PATCH',
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    url: `/api/venue/feature/bulk`,
    body: {
      venue_id: venueID,
      feature_ids_to_delete: deleteFeatureList,
    },
    failOnStatusCode: false,
  })

export default deleteFeatureVenue
