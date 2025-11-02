import checkHttpResponse from '@/utils/check/httpResponse'
import getImageById from '@/utils/image/getById'
import getMultipleImagesByIDs from '@/utils/image/getMultipleByIds'
import getImagesByVenue from '@/utils/image/getByVenue'
import getImagesBySpace from '@/utils/image/getBySpace'
import postImagesBySpace from '@/utils/image/postSpace'
import postImagesByVenue from '@/utils/image/postVenue'
import chainOrganisationVenue from '@/utils/chain/organisationVenue'
import addSpace from '@/utils/space/add'
import spaceResponse from '@/data/spaceResponse'
import spaceBody from '@/data/spaceBody'
import addSpaceConfiguration from '@/utils/space-configurations/add'
import spaceConfigurationBody from '@/data/spaceConfigurationBody'
import venueBody from '@/data/venueBody'
import { backendUrl } from '@/utils/getConfig'
import { ToDo } from '@/global'

let accessToken: string
let venueID: number
let spaceID: number
let imageID: number
let testImage: Blob
let testImage2: Blob
const venueName: string = venueBody.venue_name
const spaceName: string = spaceBody.internal_name
let accountID: number
let organisationID: number
let collectionID: number

describe('Images', (): void => {
  before((): void => {
    cy.backendDB('truncate')
    cy.getAccessToken().then((_accessToken: string): void => {
      accessToken = _accessToken
    })
  })

  before((): void => {
    chainOrganisationVenue(accessToken, 'other').then((venue): void => {
      venueID = venue.body.venue_id
      spaceBody.venue_id = venueID
      spaceBody.label_id = 1
    })
  })

  before((): void => {
    addSpace(accessToken, spaceBody).then((resp): void => {
      checkHttpResponse(resp, 201)
      expect(resp.body).to.contain.keys(spaceResponse)
      spaceID = resp.body.space_id
      addSpaceConfiguration(accessToken, spaceID, spaceConfigurationBody).then(
        (_resp): void => {
          checkHttpResponse(_resp, 201)
        },
      )
    })
  })

  before((): void => {
    cy.fixture('adik.jpg', 'binary').then((imageBin): void => {
      testImage = Cypress.Blob.binaryStringToBlob(imageBin, 'image/jpeg')
    })
    cy.fixture('meetingRoom.jpeg', 'binary').then((imageBin) => {
      testImage2 = Cypress.Blob.binaryStringToBlob(imageBin, 'image/jpeg')
    })
  })

  it('Get image by not existent id', (): void => {
    getImageById(accessToken, 9999999).then((resp): void => {
      checkHttpResponse(resp, 404)
    })
  })

  it('Get image by existent id', (): void => {
    const formData = new FormData()
    formData.set('label_id', '1')
    formData.set('image', testImage)
    cy.formRequest(
      'POST',
      'api/image/',
      formData,
      accessToken,
      (response: ToDo): void => {
        const body = JSON.parse(response.responseText)
        imageID = body.image_id
        getImageById(accessToken, imageID).then((resp): void => {
          checkHttpResponse(resp, 200)
        })
      },
    )
  })

  it('POST image to ImageKit.io via ASQ Global backend', (): void => {
    const formData = new FormData()
    formData.set('label_id', '1')
    formData.set('image', testImage)
    cy.formRequest(
      'POST',
      'api/image/',
      formData,
      accessToken,
      (response: ToDo): void => {
        expect(response.status).to.eq(201)
        const body = JSON.parse(response.responseText)
        imageID = body.image_id
      },
    )
  })

  it('fetch images by IDs not existent', (): void => {
    getMultipleImagesByIDs(accessToken, [1, 9999999]).then((resp): void => {
      checkHttpResponse(resp, 404)
    })
  })

  it('fetch images by valid IDs', (): void => {
    const formData = new FormData()
    formData.set('label_id', '1')
    formData.set('image', testImage)
    cy.formRequest(
      'POST',
      'api/image/',
      formData,
      accessToken,
      (response: ToDo): void => {
        const body = JSON.parse(response.responseText)
        getMultipleImagesByIDs(accessToken, [body.image_id]).then(
          (resp): void => {
            checkHttpResponse(resp, 200)
          },
        )
      },
    )
  })

  it('fetch images by venue that not exist', (): void => {
    getImagesByVenue(accessToken, 999999).then((resp): void => {
      checkHttpResponse(resp, 404)
    })
  })

  it('fetch images by space that not exist', (): void => {
    getImagesBySpace(accessToken, 999999).then((resp): void => {
      checkHttpResponse(resp, 404)
    })
  })

  it('upload venue images then fetch images', (): void => {
    const imageIds = []
    const formData = new FormData()
    formData.set('image', testImage2)
    formData.set('entity_type', 'VENUE')

    Array.from({ length: 3 }).forEach(() => {
      cy.formRequest(
        'POST',
        'api/image/',
        formData,
        accessToken,
        (response) => {
          expect(response.status).to.eq(201)
          const body = JSON.parse(response.responseText)
          imageIds.push(body.image_id)
        },
      )
    })
    postImagesByVenue(accessToken, venueID, imageIds, venueName).then(
      (postResponse) => {
        checkHttpResponse(postResponse, 200)
        getImagesByVenue(accessToken, venueID).then((resp) => {
          checkHttpResponse(resp, 200)
        })
      },
    )
  })

  it('upload space images then fetch images', (): void => {
    const imageIds = []
    const formData = new FormData()
    formData.set('image', testImage2)
    formData.set('entity_type', 'SPACE')

    Array.from({ length: 3 }).forEach(() => {
      cy.formRequest(
        'POST',
        'api/image/',
        formData,
        accessToken,
        (response) => {
          expect(response.status).to.eq(201)
          const body = JSON.parse(response.responseText)
          imageIds.push(body.image_id)
        },
      )
    })
    postImagesBySpace(accessToken, spaceID, imageIds, spaceName).then(
      (postResponse) => {
        checkHttpResponse(postResponse, 200)
        getImagesBySpace(accessToken, spaceID).then((resp) => {
          checkHttpResponse(resp, 200)
        })
      },
    )
  })
})

describe('DELETE "Delete account image with specified ID"', (): void => {
  before((): void => {
    cy.request({
      method: 'GET',
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
      url: `${backendUrl}/api/account`,
      failOnStatusCode: false,
    }).then((resp): void => {
      expect(resp.status).to.eq(200)
      accountID = resp.body.account_id
    })
  })

  it('No access to the resource - 401', (): void => {
    cy.request({
      method: 'DELETE',
      url: `${backendUrl}/api/image/account/${accountID}`,
      failOnStatusCode: false,
    }).then((resp): void => {
      checkHttpResponse(resp, 401)
    })
  })

  it('Access denied - 403', (): void => {
    cy.request({
      method: 'DELETE',
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
      url: `${backendUrl}/api/image/account/999999999`,
      failOnStatusCode: false,
    }).then((resp): void => {
      checkHttpResponse(resp, 403)
    })
  })

  it('Resource is not found - 404', (): void => {
    cy.request({
      method: 'DELETE',
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
      url: `${backendUrl}/api/image/account/a1s2`,
      failOnStatusCode: false,
    }).then((resp): void => {
      checkHttpResponse(resp, 404)
    })
  })

  it('The account image is successfully deleted - 204', (): void => {
    cy.request({
      method: 'DELETE',
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
      url: `${backendUrl}/api/image/account/${accountID}`,
      failOnStatusCode: false,
    }).then((resp): void => {
      checkHttpResponse(resp, 204)
    })
  })
})

describe('DELETE "Collection image with specified ID"', (): void => {
  before((): void => {
    cy.request({
      method: 'GET',
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
      url: `${backendUrl}/qa/trigger/collection?venue_id=${venueID}`,
    }).then((resp): void => {
      expect(resp.status).to.eq(200)
      collectionID = resp.body.collection_id
    })
    cy.request({
      method: 'GET',
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
      url: `${backendUrl}/api/organisation`,
      failOnStatusCode: false,
    }).then((resp): void => {
      expect(resp.status).to.eq(200)
      organisationID = resp.body.organisation_id
    })
  })

  it('No access to the resource - 401', (): void => {
    cy.request({
      method: 'DELETE',
      url: `${backendUrl}/api/image/organisation/${organisationID}`,
      failOnStatusCode: false,
    }).then((resp): void => {
      checkHttpResponse(resp, 401)
    })
  })

  it('Resource is not found - 404', (): void => {
    cy.request({
      method: 'DELETE',
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
      url: `${backendUrl}/api/image/organisation/999999`,
      failOnStatusCode: false,
    }).then((resp): void => {
      checkHttpResponse(resp, 404)
    })
  })

  it('Image is deleted succesfully - 204', (): void => {
    cy.request({
      method: 'DELETE',
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
      url: `${backendUrl}/api/image/organisation/${collectionID}`,
      failOnStatusCode: false,
    }).then((resp): void => {
      checkHttpResponse(resp, 204)
    })
  })
})
