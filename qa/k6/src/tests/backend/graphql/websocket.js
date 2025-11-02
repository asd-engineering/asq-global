import {
  randomString,
  randomIntBetween
} from "https://jslib.k6.io/k6-utils/1.1.0/index.js";
import ws from 'k6/ws';
import { check } from 'k6';
import http from "k6/http";
import config from '../../../../config/config.js'

// let sessionDuration = randomIntBetween(10000, 60000); // user session between 10s and 1m
// let chatRoomName = 'publicRoom'; // choose your chat room name

export let options = {
  vus: 10,
  iterations: 100,
};

const publicWSUrl = 'ws://localhost:8000/ws/'

const wsUrl = (accountId) => `${publicWSUrl}${accountId}`
const authUrl = (accountId) => `http://localhost:8000/qa/account/login?account_id=${accountId}`

export function setup() {
  const backend_url = config.BACKEND_URL;
  const url = `${backend_url}/qa/db/mock`

  const dbResponse = http.get(url);
  return dbResponse
}

// https://stackoverflow.com/questions/66410400/testing-graphql-subscriptions-with-k6
export default function () {
  let accountId = randomIntBetween(100, 2000)
  let response, accessToken;
  const unreadNotificationsSubscription = `
    subscription UnreadNotifications($venue_id: Int $account_id: Int!) {
      unread_notifications (
          venue_id: $venue_id
          account_id: $account_id
      ) {
          count
      }
    }`
  // const headers = { // Not Implemented BE side
  //   "Sec-WebSocket-Protocol": "graphql-ws",
  // };

  // Acquire accessToken from a random account
  response = http.get( 
    `${authUrl(accountId)}`, {
      headers: {
        Accept: "application/json",
        "Accept-Language": "en-US,en;q=0.5",
        "Accept-Encoding": "gzip, deflate",
        "Content-Type": "application/json;charset=utf-8",
      },
    }
  );

  // accessToken = response.json().access_token // Not Implemented; Security Risk
  // if (accessToken != null) Object.assign(headers, {
  //   Authorization: `Bearer ${accessToken}`
  // });

  // console.log(accessToken) // Not Implemented; Security Risk
  // console.log(headers) // Not Implemented
  console.log(accountId)

  response = ws.connect(
    publicWSUrl,
    // { // Not Implemented
    //   headers,
    // },
    (socket) => {
      socket.on("message", (msg) => {
        const message = JSON.parse(msg);
        if (message.type == "connection_ack")
          console.log("WebSocket Connection has been established.");
        if (message.type == "data") console.log(`Message Received: ${JSON.stringify(message)}`)
      });

      socket.on("open", () => {
        socket.send(
          JSON.stringify({
            type: "connection_init",
            // payload: headers,
            payload: {}
          })
        );
        
        console.log(`Subscribe to unreadNotifications`)
        // Subscribe to notifications
        socket.send(
          JSON.stringify({
            type: "start",
            // id: 1,
            payload: {
              extensions: {},
              // "Unknown operation named < unreadNotifications >."
              // operationName: 'unreadNotifications', // But it is used and works in the browser ?!
              query: unreadNotificationsSubscription,
              variables: {account_id: accountId}
            },
          })
        );
        socket.setInterval(function timeout() {
          console.log('Closing websocket')
          socket.close()
        }, randomIntBetween(200, 800)); 
      });
    }
  );

  check(response, { 'Connected successfully': (r) => r && r.status === 101 });
}