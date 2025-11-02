import { loginUser } from '@/chains/login'
import createVenueWithSpace from '@/chains/createVenueWithSpace'
import spaceBody, { SpaceBodyType } from '@/data/spaceBody'
import { SpaceBodyManualType } from '@/data/spaceBodyManual'
import { ProfileType } from '@/data/base'

type SpaceBodyTypeExtended = SpaceBodyType | SpaceBodyManualType

const createVenueWithSpaceAndActivate = (
  user: ProfileType,
  organisationBody = 'default',
  spaceToCreate: SpaceBodyTypeExtended = spaceBody,
  cleanup = true,
  login = true,
): void => {
  if (cleanup) {
    cy.backendDB('truncate')
    cy.redisDB('flush_all')
  }
  if (login) {
    loginUser(user)
  }
  createVenueWithSpace(user.email, organisationBody, spaceToCreate)
}
export default createVenueWithSpaceAndActivate
