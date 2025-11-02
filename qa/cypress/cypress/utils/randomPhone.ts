const randomPhone = (): string => {
  const prefix = Math.floor(1 + Math.random() * 5)
  const suffix = Math.floor(1000000 + Math.random() * 7000000)
  return `6${prefix}${suffix}`
}

export default randomPhone
