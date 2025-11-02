export default {
  uploadImage: (imageFileName: string) => {
    cy.intercept('POST', '/api/image').as('uploadPhoto')
    cy.get('p.info').selectFile(
      {
        contents: `cypress/fixtures/${imageFileName}`,
        mimeType: 'image/jpeg',
      },
      {
        action: 'drag-drop',
      },
    )
    cy.get('.loading', { timeout: 10000 }).should('be.visible')
    cy.wait(2000) // eslint-disable-line cypress/no-unnecessary-waiting
    cy.wait('@uploadPhoto')
    cy.get('div.photo-selector').scrollIntoView()
  },
}
