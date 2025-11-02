import dayjs from 'dayjs'

export const getToday = (): string => {
  return dayjs().format('D')
}

export const getDayWeekAfter = (): string => {
  return dayjs().add(7, 'day').format('D')
}

export const removeParamsFromText = (text: string) =>
  text.replace(/\s?\{[^}]+\}/g, '')

export const removeTagsFromText = (text: string) =>
  text.replace(/<\/?[^>]+(>|$)/g, '')

export const roundPrice = (value: number, decimalPlaces = 2): number => {
  const factorOfTen = 10 ** decimalPlaces
  return parseFloat(
    (Math.round(value * factorOfTen) / factorOfTen).toFixed(decimalPlaces),
  )
}

export const replaceDotWithComma = (value: string | number): string => {
  const stringValue = typeof value === 'number' ? value.toString() : value
  return stringValue.replace('.', ',')
}

export const getElement = (selector: string, key: string) =>
  cy
    .i18n(key)
    .then((text) =>
      cy.contains(selector, removeTagsFromText(removeParamsFromText(text))),
    )

export const shouldBeVisible = (selector: string, key: string) => {
  cy.i18n(key).then((text) => {
    return cy.contains(selector, text).should('be.visible')
  })
}

export const shouldHaveText = (selector: string, key: string) => {
  cy.i18n(key).then((text) => {
    return cy.get(selector).should('have.text', ` ${text} `)
  })
}

export const shouldNotBeVisible = (selector: string, key: string) => {
  cy.i18n(key).then((text) => {
    return cy.contains(selector, text).should('not.exist')
  })
}

export const clickElement = (selector: string, key: string, force = false) => {
  return cy.i18n(key).then((text) => {
    // eslint-disable-next-line cypress/no-force
    cy.contains(selector, text).click({ force })
  })
}

export const shouldHave = (
  selector: string,
  key: string,
  have: string,
  attr: string,
  link: string,
) => {
  cy.i18n(key).then((text) => {
    return cy
      .contains(selector, text)
      .should('be.visible')
      .should(have, attr, link)
  })
}

export const shouldContain = (selector: string, key: string) => {
  cy.i18n(key).then((text) => {
    return cy.get(selector).should('be.visible').should('to.contain', text)
  })
}

export const getInputByPlaceholder = (selector: string, key: string) => {
  return cy.i18n(key).then((text) => {
    return cy.get(`${selector} input[placeholder='${text}'`)
  })
}

export const getTextareaByPlaceholder = (selector: string, key: string) => {
  return cy.i18n(key).then((text) => {
    return cy.get(`${selector} textarea[placeholder='${text}'`)
  })
}

export const startFresh = (hasMockData = false) => {
  cy.clearLocalStorageSnapshot()
  cy.backendDB('truncate')
  cy.redisDB('flush_all')

  if (hasMockData) {
    cy.backendDB('mock')
  }
}
