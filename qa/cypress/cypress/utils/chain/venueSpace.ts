import addSpaceConfiguration from '@/utils/space-configurations/add'
import spaceConfigurationBody from '@/data/spaceConfigurationBody'
import checkHttpResponse from '@/utils/check/httpResponse'
import chainOrganisationVenue from '@/utils/chain/organisationVenue'
import addSpace from '@/utils/space/add'
import defaultSpaceBody from '@/data/spaceBody'

const chainVenueSpace = (accessToken: string) =>
  chainOrganisationVenue(accessToken)
    .then(
      // Create spaceBody
      (venue) => ({
        ...defaultSpaceBody,
        venue_id: venue.body.venue_id,
        // label_id: venue.body.label_id // regression of response?
        label_id: 1,
      }),
    )
    .then((spaceBody) =>
      addSpace(accessToken, spaceBody).then((resp) => {
        checkHttpResponse(resp, 201)
        addSpaceConfiguration(
          accessToken,
          resp.body.space_id,
          spaceConfigurationBody,
        )
      }),
    )

export default chainVenueSpace
