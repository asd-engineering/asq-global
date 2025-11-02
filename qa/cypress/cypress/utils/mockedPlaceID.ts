import random from '@/utils/random'
import placesID from '@/data/placesID'

const mockedPlaceID = (): string => {
  return placesID[random(0, placesID.length - 1)]
}

export default mockedPlaceID
