const addFeatureVenueBulk = (
  accessToken: string,
  body: {
    venue_id?: number
    feature_ids: number[]
    label_id: number
    random_value?: number
  },
) =>
  cy.request({
    method: 'POST',
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    url: `/api/venue/feature/bulk`,
    failOnStatusCode: false,
    body,
  })

export default addFeatureVenueBulk
