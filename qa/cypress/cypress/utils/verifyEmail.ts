import { ToDo } from '@/global'
import getEmails from '@/utils/getEmails'

// recipient - email of the receiver of an email
// text - text of the email
// emailNumber - number in the order of email Inbox
// count - amount of emails Inbox
const verifyEmail = (
  recipient: string,
  text: string,
  emailNumber = 0,
  count = 1,
) => {
  getEmails().then((emailList: ToDo) => {
    expect(emailList.body.data[emailNumber].recipients_envelope[0]).to.equal(
      recipient,
    )
    expect(emailList.body.data[emailNumber].source).to.contain(text)
    expect(emailList.body.data.length).to.equal(count)
  })
}

export default verifyEmail
