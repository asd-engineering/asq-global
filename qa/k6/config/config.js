let BACKEND_URL;
let FRONTEND_URL;
let VUS_AMOUNT;

if (__ENV.BACKEND_URL) {
  BACKEND_URL = `${__ENV.BACKEND_URL}`
} else {
  BACKEND_URL = 'http://localhost:8000'
}

if (__ENV.FRONTEND_URL) {
  FRONTEND_URL = `${__ENV.FRONTEND_URL}`
} else {
  FRONTEND_URL = 'http://localhost:3000'
}

if (__ENV.VUS_AMOUNT) {
  VUS_AMOUNT = `${__ENV.VUS_AMOUNT}`
} else {
  VUS_AMOUNT = 1
}

export default {
  BACKEND_URL,
  FRONTEND_URL,
  VUS_AMOUNT,
  BACKEND_URL_GRAPHQL: `${BACKEND_URL}/graphql`
}
