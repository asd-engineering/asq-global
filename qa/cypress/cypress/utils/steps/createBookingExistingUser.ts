import { loginExistingUser } from '@/chains/login'
import search from '@/pages/search'
import spaces from '@/pages/spaces'
import bookingPage from '@/pages/booking'
import emailsClient from '@/pages/emails'

const createBookingExistingUser = (
  email: string,
  day: number,
  start: string,
  end: string,
) => {
  loginExistingUser(email)
  emailsClient.clearEmails()
  search.openSearchPage()
  search.clickOnSearchResult(0)
  spaces.nextWeekBtn()
  spaces.pickerDayOption(day, start, end)
  bookingPage.addAmountOfAttendees('2')
  spaces.bookingNowBtn()
  bookingPage.enterMeetingInfo()
  bookingPage.clickContinueOnMeetingInfo()
}
export default createBookingExistingUser
