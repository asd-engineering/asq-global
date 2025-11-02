import { randomString, randomIntBetween } from "https://jslib.k6.io/k6-utils/1.1.0/index.js";
import ws from 'k6/ws';
import { check } from 'k6';
import http from "k6/http";
import config from '../../../../config/config.js'

export let options = {
  vus: 100,
  iterations: 100, 
};

const publicWSUrl = 'ws://localhost:8000/ws/'

export function setup() {
  const backend_url = config.BACKEND_URL;
  const url = `${backend_url}/qa/db/mock`

  const dbResponse = http.get(url);
  return dbResponse
}

export default function () {
    const accountId = randomIntBetween(100,1000)

    let params = { account_id: accountId};

    let res = ws.connect(`${publicWSUrl}${accountId}/`, params, function (socket) {

        socket.on('open', function open() {
            console.log(`VU ${__VU}: connected with account subscription ${params.account_id}`);
            socket.setInterval(function timeout() {
                socket.close()
            }, randomIntBetween(2000, 8000)); // close randomly between 2-8seconds
        });
  });

  check(res, { 'Connected successfully': (r) => r && r.status === 101 });
}
