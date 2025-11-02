// const backenUrl = 'http://'

import { Counter } from 'k6/metrics';
import http from 'k6/http';
import { sleep } from 'k6';
import { Gauge } from 'k6/metrics';
import config from '../../../../config/config.js'


const reqCounter = new Counter('req_counter');
const reqErrors = new Counter('req_error_counter');
const GaugeContentSize = new Gauge('ContentSize');


export const options = {
  discardResponseBodies: true,
  duration: '1m',
  vus: 100,
  thresholds: {
    'http_req_duration': ['avg<1000', 'p(90)<1200', 'p(95)<1500', 'p(99)<2000'],
    'req_counter': ["count>4000"],
    'req_error_counter': ['count <= 2']
  },
};


export default function emptySearchResponse() {
  const backend_url = config.BACKEND_URL;
  const url = `${backend_url}/api/venue/find/`

  let headers = {'Content-Type': 'application/json'};
  let postData = {
    "filters": {},
    "pagination": {
        "page": 1,
        "size": 20
    },
    "search": {
        "location": { // North Sea; no data
            "latitude": 56.5110164,
            "longitude": 3.515649
        }
    }
  }

  const response = http.post(url, JSON.stringify(postData), {headers: headers});

  if (response.status === 200){
    reqCounter.add(1)
  }

  if (response.status !== 200){
    reqErrors.add(1);
  }

  GaugeContentSize.add(response.headers['Content-Length']);

  sleep(1);
}
