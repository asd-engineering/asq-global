import _addOrganisation from '@/utils/organisation/_add'
import getIsValidCoc from '@/utils/coc/get'
import { OrganisationPublicBodyType } from '@/data/organisationPublicBody'

const addOrganisationPublic = (
  accessToken: string,
  body: OrganisationPublicBodyType,
  cocId: string,
) =>
  getIsValidCoc(accessToken, cocId).then((): void => {
    _addOrganisation(accessToken, body, 'public')
  })

export default addOrganisationPublic
