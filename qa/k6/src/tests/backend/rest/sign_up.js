import { sleep, group, check } from "k6";
import http from "k6/http";
import { Counter, Rate } from 'k6/metrics';
import config from '../../../../config/config.js';
import userData from '../../../data/userData.js';
import randomPhone from '../../../data/randomPhone.js'
import randomEmail from '../../../data/randomEmail.js'


const reqCounter = new Counter('req_counter');
const reqErrors = new Rate('errors');

const checkResponse201 = (res) => {
  const result = check(res, {
    'is status 201': (r) => r.status && r.status === 201,
  });
  reqCounter.add(result);
  reqErrors.add(!result);
}

export const options = {
  discardResponseBodies: true,
  duration: '1m',
  vus: 100,
  thresholds: {
    'http_req_duration': ['max < 7000', 'p(90) < 600', 'p(99.9) < 5000'],  
    'checks': ['rate>0.9'],
    'errors': ['rate<0.1'],
    'req_counter': ['count > 6']
  },
};


export default function () {
  const backend_url = config.BACKEND_URL;
  let response;

  group("SignUp", function () {
    let user = userData;
    user.email = randomEmail();
    user.phone.formatted_number = randomPhone();

    response = http.post(
      `${backend_url}/api/account/registration/`,
      JSON.stringify(user),
      {
        headers: {Accept: "application/json, text/plain, */*",
          "Accept-Language": "en-US,en;q=0.5",
          "Accept-Encoding": "gzip, deflate",
          "Content-Type": "application/json;charset=utf-8",
        },
      }
    );
    checkResponse201(response);
  });

  sleep(1);
}
