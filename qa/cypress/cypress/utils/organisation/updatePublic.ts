import _updateOrganisation from '@/utils/organisation/_update'
import { OrganisationPublicBodyType } from '@/data/organisationPublicBody'

const updateOrganisationPublic = (
  accessToken: string,
  body: OrganisationPublicBodyType,
) => _updateOrganisation(accessToken, body, 'public')

export default updateOrganisationPublic
