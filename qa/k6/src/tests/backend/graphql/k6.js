import { sleep, check } from "k6"
import http from 'k6/http'
import { Counter, Rate } from 'k6/metrics'
import config from '../../../../config/config.js'
import userData from '../../../data/userData.js';

const reqCounter = new Counter('req_counter')
const reqErrors = new Rate('errors')
const queries = JSON.parse(open('../../../../easygraphql-load-tester-queries.json'))

const checkRequest = (res) => {
  const result = check(res, {
    'contains data': (r) => r.data && Object.keys(r.data).length > 0,
  })
  const ErrorResult = check(res, {
    'doesn`t contain error': (r) => !r.errors,
  })
  console.log(JSON.stringify(res))
  reqCounter.add(1)
  reqErrors.add(!ErrorResult)
}

export const options = {
  discardResponseBodies: false,
  duration: '10s',
  vus: 10,
  thresholds: {
    'http_req_duration': ['max < 5000', 'p(90) < 600', 'p(99.9) < 3000'],  
    'checks': ['rate>0.9'],
    'errors': ['rate<0.1'],
    'req_counter': ['count > 6']
  },
}

export function setup() {
  // http.get(`${config.BACKEND_URL}/qa/db/mock`)
  let user = userData;
  http.post(
    `${config.BACKEND_URL}/api/account/registration/`,
    JSON.stringify(user),
    {
      headers: {Accept: "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.5",
        "Accept-Encoding": "gzip, deflate",
        "Content-Type": "application/json;charset=utf-8"
      },
    }
  )
  let login_responce = http.get(`${config.BACKEND_URL}/qa/account/login?email=${user.email}`)
  login_responce = JSON.parse(login_responce.body)
  return login_responce
}

export default function(login_responce) {
  for (const query of queries) {
    let response
    const url = config.BACKEND_URL_GRAPHQL
    const payload = JSON.stringify({
      query: query.query,
      variables: query.variables,
    })
    const params = { headers: { 'Content-Type': 'application/json', 'authorization': `Bearer ${login_responce.access_token}` } }
    response = http.post(url, payload, params)
    checkRequest(JSON.parse(response.body))
    sleep(1);
  }
}
