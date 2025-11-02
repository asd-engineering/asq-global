## System Requirements
//
- nvm
- npm
- docker
- docker-compose

### [Docker-compose](https://docs.docker.com/compose/install/)

**Install / Upgrade**
1. sudo curl -L "https://github.com/docker/compose/releases/download/1.29.2/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
2. sudo chmod +x /usr/local/bin/docker-compose
3. sudo ln -s /usr/local/bin/docker-compose /usr/bin/docker-compose
4. on error do: rm /usr/bin/docker-compose and run step 3 again

## Build Setup

**Requires Node.js = v14.21.3 to start/build a project**
Recommended use [Node Version Manager](https://github.com/nvm-sh/nvm)

How to install new node.js version:
1. Check your current version with `node -v`
2. Install new version with `nvm install {new_version}`
3. Use new version with `nvm use {new_version}`

``` bash
# Install dependencies
npm install && npm -g install @vue/cli # or yarn

# Fetch submodules
npm run submodule

# serve in dev mode, with hot reload at localhost:3000
cp .env.example.local .env

# Before the first run you need to build a project first time

# Run serve
npm run serve

# The serve command will run:
- generate-types
- oaqgl
- vue-cli-service serve

# NOTICE
# before the running build you need to have generated types
# if there is no folder src/generated-types run a command
npm run generate-schema
npm run generate-types

# build for production
npm run build

# serve in production mode
npm start
```

QA API
```bash
# Verification or login codes
PHONE=31638060874 npm run phone
>> {"phone_request_for_auth_token": null, "phone_verification_request": 3750}

# Mock data
npn run mock
>> -[ RECORD 1 ]-------------+-----
>> role                      | 6
>> feature                   | 14
>> configuration             | 9
>> category                  | 4
>> system_service            | 42
>> account                   | 2139
>> geo                       | 298
>> organisation              | 107
>> organisation_bank         | 53
>> account_organisation_role | 107
>> image                     | 3781
>> venue                     | 159
>> working_time              | 643
>> venue_label               | 159
>> venue_feature             | 444
>> venue_service             | 1141
>> space                     | 286
>> space_label               | 315
>> space_config              | 691
>> space_category            | 415
>> space_feature             | 1095
>> space_venue_service       | 532
>> space_availability        | 43
>> space_booking             | 1113
>> venue_booking             | 37
>> order                     | 1150
>> invoice                   | 398
>> order_item                | 3371
>> venue_images              | 640
>> space_images              | 1430
>> favorite_space            | 3
>> booking_account           | 1204
>> m_delete_statistics       | 38
```

**Eslint & Prettier**

```bash
# Check for lint & format errors
npm run lint

# Fix lint errors
npm run lint-fix
```

## Git

### Hooks

Skipping hooks(never on **git push**):

```bash
HUSKY_SKIP_HOOKS=1 git commit -m "<message>"
or
git commit -m "<message>" --no-verify
```

## Browser compatibility

https://cli.vuejs.org/guide/browser-compatibility.html#modern-mode

## Image Transformations

We use imagekit for image transformations and storage/CDN.

Named transformations can be found here:
- https://imagekit.io/dashboard#settings-named-transforms
- https://docs.imagekit.io/features/image-transformations/resize-crop-and-other-transformations

```html
    <img src="https://media.asq.global/assets/asq/geo/cities/amsterdam.jpg" 
    srcset="https://media.asq.global/assets/asq/geo/cities/amsterdam.jpg/tr:n-150w 150w,
            https://media.asq.global/assets/asq/geo/cities/amsterdam.jpg/tr:n-300w 300w,
            https://media.asq.global/assets/asq/geo/cities/amsterdam.jpg/tr:n-600w 600w,
            https://media.asq.global/assets/asq/geo/cities/amsterdam.jpg/tr:n-900w 900w,
            https://media.asq.global/assets/asq/geo/cities/amsterdam.jpg/tr:n-1200w 1200w"
    alt="some alt">
```

WebP and AVF
- https://imagekit.io/blog/automatic-avif-image-optimization-imagekit/ 

Service Worker optimizations

- Our service worker has implemented 

Docs
- https://dev.to/mustapha/responsive-images-for-better-performance-start-using-srcset-and-picture-11kc

## Debugging

### [vscode](https://code.visualstudio.com/)

In vue.config.js we need the following code:
```
  configureWebpack: {
    devtool: 'source-map'
  },
```

In ./vscode/launch.json we need the following configuration:
```
{
    "version": "0.2.0",
    "configurations": [
        {
            "type": "chrome",
            "request": "launch",
            "name": "Remote debugging",
            "sourceMaps": true,
            "breakOnLoad": true,
            "url": "http://localhost:3000",
            "webRoot": "${workspaceRoot}",
            "skipFiles": [
                "${workspaceFolder}/node_modules/**/*"
            ]
        },
        {
            "type": "node",
            "request": "launch",
            "name": "Launch Webpack",
            "program": "${workspaceRoot}/src/server.js",
            "cwd": "${workspaceRoot}",
            "sourceMaps": true,
            "skipFiles": [
                "${workspaceFolder}/node_modules/**/*"
            ]
        },
    ]
  }
```
You can go to any file in vscode, add a breakpoint then press **F5** or go to vscode tab `Run => Start debugging` and voila you are on your way to debugging in vscode.

# SSR / Page rendering / SEO / Lighthouse

- Run: `docker-compose up -d prerender`
- Check logs: `docker logs prerender --follow`
- add ?_escaped_fragment_= to the url or set your user-agent: Googlebot via F12 => Network Conditions => User agent.
- A prerendered page via a headless-chrome instance will be returned to the browser

Note: lighthouse will now locally give you an Econnrefused error unless you run `docker-compose up -d prerender`

# Workflow
Note: for $route, $i18n and $store please use the global instances

### Dependencies

# Dev dependencies upgrade
`@vue/cli-service>=4.5.19` fails with `Syntax Error: no such file or directory, open '.../node_modules/webpack-dev-server/node_modules/ansi-html-community/index.js'`

### How to run the local environment on your mobile phone for a better mobile debugging experience
1. Have `ngrok` client installed on your computer.
2. Check the ngrok configuration file path by running a command `ngrok config check`.
3. Open the ngrok configuration file in any of the text editors.
4. You will see the default configurations there, like:
```
authtoken: {{your_auth_token}}
version: "2"
region: us
```
5. Update the configurations file and add the `tunnels` parameter as follows:
```
authtoken: {{your_auth_token}}
version: "2"
region: us
tunnels:
  frontend:
    addr: 3000
    proto: http
  backend:
    addr: 8000
    proto: http
```
6. Save and close the configuration file.
7. Run the following command to start the ngrok tunneling: `ngrok start --all`.
8. You will see the ngrok tunneling URLs for the frontend and backend applications.
```
Session Status                online                                                                                                                                                                                                
Account                       .... (Plan: Free)                                                                                                                                                                          
Update                        update available (version 3.8.0, Ctrl-U to update)                                                                                                                                                    
Version                       3.3.5                                                                                                                                                                                                 
Region                        United States (us)                                                                                                                                                                                    
Latency                       144ms                                                                                                                                                                                                 
Web Interface                 http://127.0.0.1:4040                                                                                                                                                                                 
Forwarding                    https://3f9e-159-224-217-28.ngrok-free.app -> http://localhost:8000                                                                                                                                   
Forwarding                    https://5f5e-159-224-217-28.ngrok-free.app -> http://localhost:3000         
```
9. Go to your `docker-compose.yml` file and update the `SITE_URL` parameter for the `backend` container as follows:
```
SITE_URL: 'https://3f9e-159-224-217-28.ngrok-free.app'
```
where the URL is the ngrok tunnel for port 8000 (you can find it in the ngrok output from the step 8).
10. Go to your `.env` file and update next parameters as follows:
```
VUE_APP_SITE_URL=https://5f5e-159-224-217-28.ngrok-free.app  # frontend ngrok URL
VUE_APP_GRAPHQL_URL=https://3f9e-159-224-217-28.ngrok-free.app/graphql  # backend ngrok URL
VUE_APP_GRAPHQL_URL_PROXY=https://5f5e-159-224-217-28.ngrok-free.app/graphql  # frontend ngrok URL
GRAPHQL_OPENAPI_TO_SERVER=https://3f9e-159-224-217-28.ngrok-free.app  # backend ngrok URL
SERVER_API_URL=https://3f9e-159-224-217-28.ngrok-free.app/api/  # backend ngrok URL
VUE_APP_PUBLIC_API_URL=https://3f9e-159-224-217-28.ngrok-free.app/api/  # backend ngrok URL
```
11. Restart all containers by running the following command: `docker-compose up -d --force`.
12. Mock the database if needed.
13. Open the frontend application on your mobile phone using the ngrok URL for the frontend application.

Note! When on mobile, you are not able to create a new user account using the social media.
Create an account using the email signup on your computer and confirm the email.
Then you can log in on your mobile phone by email address.

Do not forget to revert the changes in the `docker-compose.yml` and `.env` files after you finish debugging on your mobile phone.
