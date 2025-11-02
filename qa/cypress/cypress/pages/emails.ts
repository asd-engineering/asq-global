import { ToDo } from '@/global'
import clearEmails from '@/utils/clearEmails'
import getEmails from '@/utils/getEmails'
import { mailcatcherUrl } from '@/utils/getConfig'

export default {
  open: () => {
    cy.waitForAction(
      () => cy.visit(mailcatcherUrl),
      /\/api\/messages\/*/,
      'GET',
    )
  },
  clearEmails: () => {
    cy.waitForAction(() => cy.reload(), /\/api\/category\/.*/, 'GET')
    clearEmails()
  },
  verifyEmailAPI: (
    recipient: string,
    text: string,
    subject: string | null = null,
    checkContent = true,
  ) => {
    getEmails().then((emailList: ToDo) => {
      const filteredEmails: ToDo = []

      emailList.body.data.forEach((email: ToDo) => {
        if (
          email.recipients_envelope[0] === recipient &&
          (subject === null || email.subject === subject)
        ) {
          filteredEmails.push(email)
        }
      })
      expect(filteredEmails.length).to.be.greaterThan(0)

      if (checkContent) {
        expect(filteredEmails[0].source).to.contain(text)
      }
    })
  },
}
