const glob = require('glob');
const fs = require('fs');
const { sentryWebpackPlugin } = require('@sentry/webpack-plugin');
// Cleaning modules
const MomentLocalesPlugin = require('moment-locales-webpack-plugin');
const MomentTimezoneDataPlugin = require('moment-timezone-data-webpack-plugin');
// Server
const configureServer = require('./src/server/configure');

let usedFiles = [];
let filesInSrc = ['check.js'];

const writeToFile = (file, content) =>
  fs.writeFile(file, content, function (err) {
    if (err) return console.log(err);
    console.log(`Data has been written to ${file}`);
  });

// https://stackoverflow.com/questions/29966345/how-to-get-a-list-of-all-files-or-modules-included-per-chunk-in-webpack
class PrintChunksPlugin {
  apply(compiler) {
    compiler.hooks.compilation.tap('PrintChunksPlugin', compilation => {
      compilation.hooks.afterOptimizeChunkAssets.tap(
        'PrintChunksPlugin',
        chunks => {
          let _usedFiles = chunks.map(chunk =>
            Array.from(chunk._modules).map(module => module.id)
          );
          // Flatten arrays
          usedFiles = [].concat.apply([], _usedFiles);
        }
      );
    });
  }
}

filesInSrc = [
  ...glob.sync(
    '{src/**/**/*.js,src/**/**/*.vue,src/**/**/*.ts,src/**/**/*.css,src/**/**/*.scss}'
  ),
  ...filesInSrc
];

const webPackPlugins = [
  new PrintChunksPlugin(),
  // https://stackoverflow.com/questions/30312715/run-command-after-webpack-build
  {
    apply: compiler => {
      compiler.hooks.afterEmit.tap('AfterEmitPlugin', compilation => {
        writeToFile('./build/used_files.log', JSON.stringify(usedFiles));
        writeToFile('./build/src_files.log', JSON.stringify(filesInSrc));
      });
    }
  },
  // Moment cleaning reduces vendor chunk bundle by 400kb! and 100kb gzipped
  new MomentLocalesPlugin({
    localesToKeep: ['en', 'nl']
  }),
  new MomentTimezoneDataPlugin({
    matchCountries: ['NL', 'UA'],
    startYear: 2021,
    endYear: 2022
  })
];

if (Number(process.env.VUE_APP_ENABLE_SENTRY_LOGS || 0)) {
  webPackPlugins.push(
    sentryWebpackPlugin({
      authToken: process.env.SENTRY_AUTH_TOKEN,
      org: 'we-meet-bv',
      project: 'asq-frontend-dev',
    })
  )
}

/**
 * @type {import('@vue/cli-service').ProjectOptions}
 */
// https://www.npmjs.com/package/@vue/preload-webpack-plugin
// https://cli.vuejs.org/guide/html-and-static-assets.html#prefetch
// https://stackoverflow.com/questions/66670617/vue-router-loads-all-my-lazy-loaded-components-at-startup
// https://3perf.com/blog/link-rels/
// https://www.npmjs.com/package/lodash-es
module.exports = {
  pages: {
    index: {
      entry: 'src/main.ts',
      template: 'public/index.html',
      filename: 'index.html',
      chunks: ['chunk-vendors', 'chunk-common', 'index']
    }
  },
  css: {
    extract: false
  },
  chainWebpack: config => {
    // Ignore TypeScript compilation
    config.plugins.delete('fork-ts-checker');
    // config.plugins.delete('prefetch');
    // config.plugins.delete('preload');
    // if (process.env.VUE_CLI_MODERN_BUILD) {
    //   // config.plugins.delete('preload');
    //   // config.plugins.delete('prefetch'); // Disable it to go down in LH from 25 => 12
    //   config.plugin('preload').tap(options => {
    //     options[0].include = ['main_layout.route'];
    //     options[0].fileBlacklist = options[0].fileBlacklist || [];
    //     options[0].fileBlacklist.push(/vendor(.)+?\.js$/);
    //     console.log(options);
    //     return options;
    //   });
    //   config.plugin('prefetch').tap(options => {
    //     options[0].fileBlacklist = options[0].fileBlacklist || [];
    //     options[0].fileBlacklist.push(/vendor(.)+?\.js$/);
    //     console.log(options);
    //     return options;
    //   });
    // }
    if (process.env.NODE_ENV === 'production') {
      config.module
        .rule('strip')
        .test(/\.(js?|tsx?|mjs|vue)$/)
        .use('webpack-strip-block')
        .loader('webpack-strip-block')
        .end();
    }
  },
  devServer: {
    before: configureServer,
    // https://stackoverflow.com/questions/43619644/i-am-getting-an-invalid-host-header-message-when-connecting-to-webpack-dev-ser
    disableHostCheck: true, // Now we can use 1ts.me server to validate ssl specific features
    https: false
  },
  configureWebpack: {
    devtool: 'source-map',
    plugins: webPackPlugins,
    // optimization: {
    //   minimize: true,
    //   // splitChunks: false
    //   // LH 27
    //   splitChunks: {
    //     minSize: 10000,
    //     maxSize: 512000
    //   },
    // }
    // optimization: { // LH 46 => 34 points with production bundle
    //   runtimeChunk: 'single',
    //   splitChunks: {
    //     chunks: 'all',
    //     maxInitialRequests: Infinity,
    //     minSize: 0,
    //     cacheGroups: {
    //       vendor: {
    //         test: /[\\/]node_modules[\\/]/,
    //         name(module) {
    //           const packageName = module.context.match(
    //             /[\\/]node_modules[\\/](.*?)([\\/]|$)/
    //           )[1];
    //           return `npm.${packageName.replace('@', '')}`;
    //         }
    //       }
    //     }
    //   }
    // }
  },
  lintOnSave: false,
  pwa: {
    name: 'ASQ Global',
    shortName: 'ASQ Global',
    applicationName: 'ASQ Global',
    themeColor: '#009FE3',
    display: 'standalone',
    manifestOptions: {
      start_url: './?utm_source=pwa',
      appleMobileWebAppCapable: 'yes',
      appleMobileWebAppStatusBarStyle: 'black',
      msTileColor: '#404955',
      icons: [
        // {
        //   src: '/img/icons/favicon-16x16.png',
        //   sizes: '16x16',
        //   type: 'image/png'
        // },
        // {
        //   src: '/img/icons/favicon-32x32.png',
        //   sizes: '32x32',
        //   type: 'image/png'
        // },
        // {
        //   src: '/img/icons/favicon-57x57.png',
        //   sizes: '57x57',
        //   type: 'image/png'
        // },
        // {
        //   src: '/img/icons/favicon-60x60.png',
        //   sizes: '60x60',
        //   type: 'image/png'
        // },
        // {
        //   src: '/img/icons/favicon-70x70.png',
        //   sizes: '70x70',
        //   type: 'image/png'
        // },
        // {
        //   src: '/img/icons/favicon-72x72.png',
        //   sizes: '72x72',
        //   type: 'image/png'
        // },
        // {
        //   src: '/img/icons/favicon-76x76.png',
        //   sizes: '76x76',
        //   type: 'image/png'
        // },
        // {
        //   src: '/img/icons/favicon-96x96.png',
        //   sizes: '96x96',
        //   type: 'image/png'
        // },
        // {
        //   src: '/img/icons/favicon-114x114.png',
        //   sizes: '114x114',
        //   type: 'image/png'
        // },
        // {
        //   src: '/img/icons/favicon-120x120.png',
        //   sizes: '120x120',
        //   type: 'image/png'
        // },
        // {
        //   src: '/img/icons/favicon-128x128.png',
        //   sizes: '128x128',
        //   type: 'image/png'
        // },
        // {
        //   src: '/img/icons/favicon-144x144.png',
        //   sizes: '144x144',
        //   type: 'image/png'
        // },
        // {
        //   src: '/img/icons/favicon-150x150.png',
        //   sizes: '150x150',
        //   type: 'image/png'
        // },
        {
          src: '/img/icons/favicon-152x152.png',
          sizes: '152x152',
          type: 'image/png'
        },
        {
          src: '/img/icons/favicon-167x167.png',
          sizes: '167x167',
          type: 'image/png'
        },
        {
          src: '/img/icons/favicon-180x180.png',
          sizes: '180x180',
          type: 'image/png'
        },
        {
          src: '/img/icons/favicon-196x196.png',
          sizes: '196x196',
          type: 'image/png'
        },
        {
          src: '/img/icons/favicon-310x150.png',
          sizes: '310x150',
          type: 'image/png'
        },
        {
          src: '/img/icons/favicon-310x310.png',
          sizes: '310x310',
          type: 'image/png'
        }
      ]
    },
    // configure the workbox plugin
    workboxPluginMode: 'InjectManifest',
    workboxOptions: {
      // swSrc is required in InjectManifest mode.
      swSrc: 'src/service-worker.js',
      swDest: 'service-worker.js'
      // ...other Workbox options...
    }
  },
  runtimeCompiler: true
};
