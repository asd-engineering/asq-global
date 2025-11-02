// https://dennisreimann.de/articles/vue-cli-serve-express.html
const express = require('express');
const history = require('connect-history-api-fallback');
const prerenderio = require('prerender-node');
const cors = require('cors');
const { createProxyMiddleware } = require('http-proxy-middleware');
const siteUrl = process.env.SITE_URL || 'http://localhost:3000';
const serverApiUrl = process.env.SERVER_API_URL || 'http://localhost:8000';
const prerenderToken = process.env.PRERENDERIO_TOKEN;
const serviceUrl = process.env.PRERENDERIO_SERVICE_URL;
const serverId = process.env.SERVER_INSTANCE_ID || 0;

module.exports = app => {
  // When the Google-Adwords-Instant does not send an accept header we reply with a 404.
  // @types/express-serve-static-core/ts4.0/index.d.ts: _first_callback code does not work with vuejs/current libraries
  // The fallback does not kick-in so when the header is missing our server replies with a 404.
  app.use((req, res, next) => {
    if (!req.headers.accept) {
      req.headers.accept = '*/*';
    }
    res.setHeader(
      'Strict-Transport-Security',
      'max-age=31536000; includeSubDomains'
    );
    res.setHeader(
      'Content-Security-Policy',
      "frame-ancestors 'self' https://*.storyblok.com;"
    );
    res.setHeader('X-Content-Type-Options', 'nosniff');

    next();
  });

  // Needed this to test locally on mobile, and we need it for future embedding purposes
  app.use(
    cors({
      origin: '*'
    })
  );

  if (prerenderToken) {
    prerenderio.set('prerenderToken', prerenderToken);

    if (serviceUrl) prerenderio.set('prerenderServiceUrl', serviceUrl);
  }

  // Test page by adding this to the url: ?_escaped_fragment_=
  // Or set browser user-agent to Googlebot
  if (parseInt(serverId) === 0) {
    app.use(prerenderio);
  }

  // Make sure this line is executed before rendering static assets and APIs
  // but after prerenderio or else prerenderio will not work.
  app.use('/', history());

  // Development strategy for pre-production
  // we keep this proxy here until we are sure we need it for production
  // of course before production we need to split this into a microservice
  // const proxy = require('express-http-proxy');
  app.use(
    '/graphql',
    createProxyMiddleware({
      target: 'http://localhost:3777/graphql'
    })
  );

  if (!siteUrl.includes('zone')) {
    app.use(
      '/sitemap.xml',
      createProxyMiddleware({
        target: `${serverApiUrl}sitemap`,
        ignorePath: true
      })
    );
  }

  // This needs to go after the all proxies
  app.use(express.json());
};
