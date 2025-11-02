import searchSelectors from '@/selectors/search'
import favoritesSelectors from '@/selectors/favorites'

export default {
  addSpaceToFavorites: (spaceCardNumber: number) => {
    cy.get(searchSelectors.spaceCard)
      .eq(spaceCardNumber)
      .within(() => {
        cy.get(favoritesSelectors.favoriteBtn).click()
      })
  },
  checkSpaceIsAddedToFavorites: (spaceCardNumber: number) => {
    cy.get(searchSelectors.spaceCard)
      .eq(spaceCardNumber)
      .within(() => {
        cy.get(favoritesSelectors.favoriteBtn).should('have.class', 'fa-solid')
      })
  },
  removeSpaceFromFavorites: (spaceCardNumber: number) => {
    cy.get(favoritesSelectors.favoriteSpaceCard)
      .eq(spaceCardNumber)
      .within(() => {
        cy.get(favoritesSelectors.favoriteBtn).should('have.class', 'fa-solid')
        cy.get(favoritesSelectors.favoriteBtn).click()
        cy.get('.fa-heart').should('have.class', 'fa-regular')
      })
  },
}
