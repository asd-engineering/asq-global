import { SpaceFacilityBodyType } from '@/data/spaceFacilityBody'

const patchSpaceFacilityBulk = (
  accessToken: string,
  body: SpaceFacilityBodyType,
) =>
  cy.request({
    method: 'PATCH',
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    url: `/api/space/facility/bulk/`,
    body,
    failOnStatusCode: false,
  })

export default patchSpaceFacilityBulk
