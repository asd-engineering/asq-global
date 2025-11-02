import venueBody from '../../data/venueBody'
import addVenue from '../venue/add'
import mockedPlaceID from '../mockedPlaceID'
import addOrganisationPublic from '../organisation/addPublic'
import organisationPublicBody from '../../data/organisationPublicBody'
import organisationPublicBody2 from '../../data/organisationPublicBody2'

const chainOrganisationVenue = (
  accessToken,
  organisationBody = 'default',
  venue = venueBody,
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
