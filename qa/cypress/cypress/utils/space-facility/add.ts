import { SpaceFacilityBodyType } from '@/data/spaceFacilityBody'

const addSpaceFacilityBulk = (
  accessToken: string,
  body: SpaceFacilityBodyType,
) =>
  cy.request({
    method: 'POST',
    headers: {
      Authorization: `Bearer ${accessToken}`,
      'Content-Type': 'application/json',
    },
    url: `/api/space/facility/bulk/`,
    body,
    failOnStatusCode: false,
  })

export default addSpaceFacilityBulk
