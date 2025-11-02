import venueBody, { VenueBodyType } from '@/data/venueBody'
import addVenue from '@/utils/venue/add'
import mockedPlaceID from '@/utils/mockedPlaceID'
import addOrganisationPublic from '@/utils/organisation/addPublic'
import organisationPublicBody from '@/data/organisationPublicBody'
import organisationPublicBody2 from '@/data/organisationPublicBody2'

const chainOrganisationVenue = (
  accessToken: string,
  organisationBody = 'default',
  venue: VenueBodyType = venueBody,
) => {
  // eslint-disable-next-line prefer-const
  let organisationData =
    organisationBody === 'default'
      ? organisationPublicBody
      : organisationPublicBody2
  return addOrganisationPublic(
    accessToken,
    organisationData,
    organisationData.coc,
  )
    .then(() => ({
      ...venue,
      place_id: mockedPlaceID(),
    }))
    .then((organisation) => addVenue(accessToken, organisation))
}

export default chainOrganisationVenue
