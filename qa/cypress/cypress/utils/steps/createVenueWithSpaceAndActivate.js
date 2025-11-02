import { loginUser } from '../../chains/login'
import createVenueWithSpace from '../../chains/createVenueWithSpace'
import spaceBody from '../../data/spaceBody'

const createVenueWithSpaceAndActivate = (
  user,
  organisationBody = 'default',
  spaceToCreate = spaceBody,
  cleanup = true,
  login = true,
) => {
  if (cleanup) {
    cy.backendDB('truncate')
  }
  if (login) {
    loginUser(user)
  }
  createVenueWithSpace(user.email, organisationBody, spaceToCreate)
}

export default createVenueWithSpaceAndActivate
