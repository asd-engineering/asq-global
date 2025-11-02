import checkHttpResponse from '@/utils/check/httpResponse'

const getGeo = (accessToken: string, geoID: number) =>
  cy
    .request({
      method: 'GET',
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
      url: `api/geo/${geoID}`,
    })
    .then((resp) => {
      checkHttpResponse(resp, 200)
    })

export default getGeo
