import { sleep, group, check } from "k6";
import http from "k6/http";
import { Counter, Rate } from 'k6/metrics';
import config from '../../../../config/config.js'

const reqCounter = new Counter('req_counter');
const reqErrors = new Rate('errors');

const checkResponse200 = (res) => {
  const result = check(res, {
    'is status 200': (r) => r.status && r.status === 200,
  });
  reqCounter.add(result);
  reqErrors.add(!result);
};

export const options = {
  discardResponseBodies: true,
  duration: '30s',
  vus: 100,
  thresholds: {
    'http_req_duration': ['max < 3000', 'p(90) < 600', 'p(99.9) < 2000'],  
    'checks': ['rate>0.9'],
    'errors': ['rate<0.1'],
    'req_counter': ['count > 6']
  },
};


export default function () {
  const backend_url = config.BACKEND_URL;
  let response;
  
  group("Home Page - ASQ Global - Find a space for your needs", function () {
    
    response = http.options(`${backend_url}/api/category/`, null, {
      headers: {
        Accept: "*/*",
        "Accept-Language": "en-US,en;q=0.5",
        "Accept-Encoding": "gzip, deflate",
        "Access-Control-Request-Method": "GET",
        "Access-Control-Request-Headers": "authorization,content-type",
      },
    });
    checkResponse200(response);

    response = http.options(`${backend_url}/api/label/`, null, {
      headers: {
        Accept: "*/*",
        "Accept-Language": "en-US,en;q=0.5",
        "Accept-Encoding": "gzip, deflate",
        "Access-Control-Request-Method": "GET",
        "Access-Control-Request-Headers": "authorization,content-type",
      },
    });
    checkResponse200(response);

    response = http.get(`${backend_url}/api/category/`, {
      headers: {
        Accept: "*/*",
        "Accept-Language": "en-US,en;q=0.5",
        "Accept-Encoding": "gzip, deflate",
        "Content-Type": "application/json",
        Authorization: "Bearer",
      },
    });
    checkResponse200(response);

    response = http.get(`${backend_url}/api/label/`, {
      headers: {
        Accept: "*/*",
        "Accept-Language": "en-US,en;q=0.5",
        "Accept-Encoding": "gzip, deflate",
        "Content-Type": "application/json",
        Authorization: "Bearer",
      },
    });
    checkResponse200(response);
  });

  sleep(1);
}
