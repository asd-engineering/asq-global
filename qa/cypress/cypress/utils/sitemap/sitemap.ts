import checkHttpResponse from '@/utils/check/httpResponse'

const sitemap = () => {
  cy.request({
    method: 'GET',
    url: '/api/sitemap',
    failOnStatusCode: false,
  }).then((resp) => {
    checkHttpResponse(resp, 200, 'text/xhtml+xml')
  })
}

export default sitemap
