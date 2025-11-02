import randomEmail from '@/utils/randomEmail'

const getRandomInt = (min: number, max: number): number => {
  const _min = Math.ceil(min)
  const _max = Math.floor(max)
  return Math.floor(Math.random() * (_max - _min)) + _min
}

export const getRandomPhone = (): string => {
  return `+38097${getRandomInt(1000000, 9999999)}`
}

export const ID = (): string => {
  // Math.random should be unique because of its seeding algorithm.
  // Convert it to base 36 (numbers + letters), and grab the first 9 characters
  // after the decimal.
  return `_${Math.random().toString(36).substr(2, 9)}`
}

export const randomChars = (): string => {
  // Math.random should be unique because of its seeding algorithm.
  // Convert it to base 36 (numbers + letters), and grab the first 9 characters
  // after the decimal.
  return `${Math.random().toString(36).substr(2, 9)}`
}

export const randomNumber = (max: number): number => {
  return Math.floor(Math.random() * Math.floor(max))
}

export type ProfileType = {
  email: string
  first_name: string
  last_name: string
  phone: string
  locale: string
  account_state?: string
}

export type TeamMemberType = Pick<ProfileType, 'email' | 'account_state'>

// Test user data
export const userData = (): ProfileType => {
  return {
    email: `testing_${ID()}@asq.global`,
    first_name: 'John',
    last_name: 'Doe',
    phone: getRandomPhone(),
    locale: 'NL',
  }
}

const baseProfile = (): ProfileType => {
  return {
    email: randomEmail(),
    first_name: randomChars(),
    last_name: randomChars(),
    phone: getRandomPhone(),
    locale: 'NL',
  }
}

export const vendorProfileData = (): ProfileType => {
  return {
    ...baseProfile(),
    account_state: 'VENDOR',
  }
}

export const customerProfileData = (): ProfileType => {
  return {
    ...baseProfile(),
    account_state: 'BOOKER',
  }
}

export const teamMemberData = (): {
  email: string
  account_state: string
} => {
  return {
    email: randomEmail(),
    account_state: 'TEAM_MEMBER',
  }
}
