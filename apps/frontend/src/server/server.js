const express = require('express');
const { resolve } = require('path');
const configureServer = require('./configure');
const app = express();

// Assets
const publicPath = resolve(__dirname, '../../dist');
const staticConf = { maxAge: '1y', etag: false };

// Configure the Express Server (Proxies and Oauth)
configureServer(app);
// Static assets/ index.html
app.use(express.static(publicPath, staticConf));

const port = process.env.SERVER_PORT;
const host = process.env.SERVER_HOST;
const envNode = process.env.NODE_ENV;

app.listen(port, host, () => {
  console.log(
    `server started at http(s)://${host}:${port}, Node name ${envNode}`
  );
});
