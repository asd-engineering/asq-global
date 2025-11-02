rm cypress_debug.log cypress_debug.html
script -f cypress_debug.log -c " \
DEBUG='cypress*' npm run spec-local ./cypress/e2e/frontend/0_bookingCancellation.spec.cy.js \
&& cat cypress_debug.log | aha --black > cypress_debug.html"
