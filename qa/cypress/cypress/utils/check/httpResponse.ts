type RequestStatus = {
  status: number
  headers: {
    [key: string]: string | string[] | undefined
  }
}

const checkHttpResponse = (
  resp: RequestStatus,
  code: number,
  contentType = 'application/json',
): void => {
  expect(resp.status).to.eq(code)
  expect(resp.headers['content-type']).to.contain(contentType)
}

export default checkHttpResponse
