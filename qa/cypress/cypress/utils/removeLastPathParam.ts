const removeLastPathParam = (url: string): string => {
  let _url: string = url

  if (url.endsWith('/')) {
    _url = url.substring(0, url.length - 1)
  }
  return _url.substring(0, url.lastIndexOf('/'))
}

export default removeLastPathParam
