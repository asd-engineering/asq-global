import { loginUser } from '@/chains/login'
import search from '@/pages/search'
import spaces from '@/pages/spaces'
import bookingPage from '@/pages/booking'
import emailsClient from '@/pages/emails'
import mockExternalRequests from '@/utils/mockExternalRequest'
import { ProfileType } from '@/data/base'

const createBooking = (user: ProfileType, login = true) => {
  if (login) {
    loginUser(user)
  }
  emailsClient.clearEmails()
  mockExternalRequests()
  search.openSearchPage()
  search.clickOnSearchResult(0)
  spaces.nextWeekBtn()
  spaces.pickerDayOption()
  bookingPage.addAmountOfAttendees('2')
  spaces.bookingNowBtn(true)
  bookingPage.enterMeetingInfo()
  bookingPage.clickContinueOnMeetingInfo()
}

export default createBooking
