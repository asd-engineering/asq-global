import addSpace from '@/utils/space/add'
import checkHttpResponse from '@/utils/check/httpResponse'
import spaceResponse from '@/data/spaceResponse'
import activateSpace from '@/utils/space/activate'
import addSpaceConfiguration from '@/utils/space-configurations/add'
import spaceConfigurationBody from '@/data/spaceConfigurationBody'
import addSpaceFeature from '@/utils/space/addFeature'
import { SpaceBodyType } from '@/data/spaceBody'

let spaceID: number

const addActivatedSpaceChain = (token: string, space: SpaceBodyType): void => {
  addSpace(token, space)
    .then((resp) => {
      checkHttpResponse(resp, 201)
      expect(resp.body).to.contain.keys(spaceResponse)
      spaceID = resp.body.space_id
    })
    .then(() => {
      activateSpace(token, spaceID)
      addSpaceConfiguration(token, spaceID, spaceConfigurationBody)
      addSpaceFeature(token, spaceID)
    })
}

export default addActivatedSpaceChain
