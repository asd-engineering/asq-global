import sitemap from '@/utils/sitemap/sitemap'

describe('Sitemap endpoint', () => {
  it('endpoint returns 200 OK and the content is not empty', () => {
    sitemap()
  })
})

// Hangs up forever in CI (>20 min with no response), but locally runs fast
describe.skip('Verify Sitemap url-s and load each url', () => {
  let urls = []

  before(() => {
    const parser = new DOMParser()

    cy.request({
      method: 'GET',
      url: `http://localhost:8000/api/sitemap`,
    }).then((resp) => {
      const document = parser.parseFromString(resp.body, 'application/xml')
      const parsedUrls = document.getElementsByTagName('loc')
      const first10Urls = Array.from(parsedUrls).slice(0, 10)

      urls = Array.from(first10Urls).map((item) => item.innerHTML)
    })
  })

  it('Should load first 10 URLs from the sitemap', () => {
    urls.slice(0, 10).forEach(cy.visit)
  })
})
