import config from '../../../../config/config.js'
import { getNextWeekDateTime } from '../../../data/getNextWeekDateTime.js'

import http from 'k6/http';
import { Counter, Gauge } from 'k6/metrics';
import { sleep } from 'k6';


const slotFrom = getNextWeekDateTime('10:00', 5); // Outputs the date next Friday after today.
const slotTo = getNextWeekDateTime('14:00', 5); // Outputs the date next Friday after today.

const reqCounter = new Counter('req_counter');
const reqErrors = new Counter('req_error_counter');
const GaugeContentSize = new Gauge('ContentSize');


export function setup() {
  const backend_url = config.BACKEND_URL;
  const url = `${backend_url}/qa/db/mock`

  const dbResponse = http.get(url);
  return dbResponse
}


export const options = {
  discardResponseBodies: true,
  duration: '1m',
  vus: 100,
  thresholds: {
    'http_req_duration': ['avg<2000', 'p(90)<2500', 'p(95)<3000', 'p(99)<6000'],
    'req_counter': ["count>2000"],
    'req_error_counter': ['count <= 2']
  },
};


export default function filteredSearchResponse() {
  const backend_url = config.BACKEND_URL;
  const url = `${backend_url}/api/venue/find/`

  let headers = {'Content-Type': 'application/json'};
  let postData = {
      "filters": {
        "slot_from": slotFrom,
        "slot_to": slotTo
      },
      "search": {
        "location": {
          "latitude": 52.314111999999994,
          "longitude": 4.980735999999999
        }
      },
      "pagination": {
        "page": 1,
        "size": 20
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