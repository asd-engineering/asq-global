const postSlug = (accessToken: string, slug: string) =>
  cy.request({
    method: 'POST',
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    url: `/api/page`,
    body: {
      slug,
    },
    failOnStatusCode: false,
  })

export default postSlug
