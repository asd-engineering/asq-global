import { defineConfig } from 'cypress'
import { devServer } from '@cypress/webpack-dev-server'
import webpackConfig from './webpack.config'
import merge from 'deepmerge'
import requireContext from 'node-require-context'
import baseConfig from './config/config.json'

const testStore = {}

const loadLocaleMessages = (): unknown => {
  const locales = requireContext('./locales/', true, /\.json$/)

  let messages = {}
  const _msg = {}
  locales.keys().forEach((key) => {
    const matched = key.match(/([A-Za-z0-9-_]+)\./i)
    if (matched && matched.length > 1) {
      const locale = matched[1]

      _msg[locale] = locales(key)
      messages = merge(messages, _msg)
    }
  })

  return messages
}

// https://stackoverflow.com/questions/6393943/convert-javascript-string-in-dot-notation-into-an-object-reference
function index(obj, is, value = undefined) {
  if (typeof is === 'string') return index(obj, is.split('.'), value)
  if (is.length === 0) return obj
  return index(obj[is[0]], is.slice(1), value)
}

module.exports = defineConfig({
  e2e: {
    baseUrl: process.env.BASE_URL || 'http://localhost:3000',
    browser: baseConfig.browser,
    chromeWebSecurity: baseConfig.chromeWebSecurity,
    defaultLocale: baseConfig.defaultLocale,
    excludeSpecPattern: baseConfig.excludeSpecPattern,
    // Experimental feature!!! Can be removed in the future. See: https://docs.cypress.io/app/references/experiments
    experimentalMemoryManagement: baseConfig.experimentalMemoryManagement,
    modifyObstructiveCode: baseConfig.modifyObstructiveCode,
    numTestsKeptInMemory: baseConfig.numTestsKeptInMemory,
    pageLoadTimeout: baseConfig.pageLoadTimeout,
    projectId: 'private',
    retries: {
      // Configure retry attempts for `cypress run`
      // Default is 0
      runMode: 1,
      // Configure retry attempts for `cypress open`
      // Default is 0
      openMode: 0,
    },
    responseTimeout: baseConfig.responseTimeout,
    requestTimeout: baseConfig.requestTimeout,
    setupNodeEvents(on, config) {
      require('cypress-terminal-report/src/installLogsPrinter')(on)

      const locales = loadLocaleMessages()

      on('task', {
        pushValue({ name, value }) {
          testStore[name] = value
          return true
        },
      })
      on('task', {
        getValue(name) {
          return testStore[name]
        },
      })
      on('task', {
        i18n({ locale, key }) {
          return index(locales, `${locale}.${key}`)
        },
      })
      on('task', {
        log(message) {
          console.log(message)
          return null
        },
      })
      on('dev-server:start', (options) => {
        return devServer({ options, webpackConfig })
      })
      on('before:browser:launch', (browser, launchOptions) => {
        // https://github.com/cypress-io/cypress/issues/350
        if (browser.family === 'chromium' && browser.name !== 'electron') {
          launchOptions.args.push('--disable-web-security')
          launchOptions.args.push('--disable-dev-shm-usage')
          launchOptions.args.push('--disable-setuid-sandbox')
          return launchOptions
        }
        return true
      })
    },
    video: baseConfig.video,
    videoUploadOnPasses: baseConfig.videoUploadOnPasses,
    viewportWidth: baseConfig.viewportWidth,
    viewportHeight: baseConfig.viewportHeight,
    watchForFileChanges: baseConfig.watchForFileChanges,
  }
})
