export default function () {
  const prefix = '097'
  const suffix = Math.floor(1000000 + Math.random() * 7000000)
  return `+38${prefix}${suffix}`
}
