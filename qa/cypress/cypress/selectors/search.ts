const selectors: Record<string, string> = {
  attendeesCounter: '.number-in-circle',
  guestsPerSpace: '.space-card-info__guests',
  emptySearch: '.search__no-result',
  resetFilterButton: '.button-reset-filter',
  filterSelection: '.number-in-circle',
  resetAllFiltersButton: '.ui-button.search-filter__reset.danger.small.ghost',
  moreFiltersBtn: '.search-more-filter',
  listSearchItems: '.demand-list__item',
  filtersColumnPresentation: '.column-view',
  spaceCard: '.space-card',
  spaceCardPrice: '.space-card .space-card-info__price',
  spaceCardImage: '.space-card .space-card-images',
  spaceCardActivities: '.space-card .space-card-info__activities',
  postpayLabel: '.fa-solid.fa-clock.fa-sm',
  postPayFilter: `[data-filter="postPaymentBooking"] button`,
}

export default selectors
