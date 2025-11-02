export default {
  openVendorDashboardPage: () => {
    cy.waitForAction(() => cy.visit('bookings/vendor/'))
  },
}
