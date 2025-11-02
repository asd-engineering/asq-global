const randomEmail = (): string => {
  return `${Math.random().toString(36).substring(2, 9)}random_mail@asq.global`
}

export default randomEmail
