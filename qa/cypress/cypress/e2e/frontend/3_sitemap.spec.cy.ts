describe('Check sitemap', () => {
  // initialize the url array
  let urls: string[] = []

  // be sure to get the url list before executing any tests
  beforeEach(() => {
    // get the sitemap content
    cy.request('/sitemap.xml').then((response) => {
      // convert sitemap xml body to an array of urls
      urls = Cypress.$(response.body)
        // according to the sitemap.xml spec,
        // the url value should reside in a <loc /> node
        // https://www.google.com/sitemaps/protocol.html
        .find('loc')
        // map to a js array
        .toArray()
        // get the text of the <loc /> node
        .map((el) => el.innerText)
    })
  })

  it('should be able to load the homepage from the sitemap link', () => {
    cy.visit(urls[1])
    cy.url().should('contain', urls[1])
  })
})
