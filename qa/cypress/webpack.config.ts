import path from 'path'

const config = {
  mode: 'development',
  entry: './cypress/e2e',
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './cypress'),
    },
    extensions: ['.ts', '.tsx', '.js', '.jsx'],
  },
  devtool: 'inline-source-map',
  cache: true,
  module: {
    rules: [
      {
        test: /\.(ts|tsx|js|jsx)$/,
        exclude: /node_modules/,
        use: [
          'cache-loader',
          {
            loader: require.resolve('babel-loader'),
            options: {
              compact: false,
              plugins: [
                [
                  require.resolve('@babel/plugin-proposal-decorators'),
                  { legacy: true },
                ],
                [
                  require.resolve('@babel/plugin-proposal-class-properties'),
                  { loose: true },
                ],
                [
                  require.resolve('@babel/plugin-proposal-private-methods'),
                  { loose: true },
                ],
                [
                  require.resolve(
                    '@babel/plugin-proposal-private-property-in-object',
                  ),
                  { loose: true },
                ],
              ],
              presets: [
                [
                  require.resolve('@babel/preset-env'),
                  { targets: { chrome: 86 } },
                ],
                require.resolve('@babel/preset-typescript'),
              ],
              babelrc: false,
            },
          },
        ],
      },
    ],
  },
}

export default config
