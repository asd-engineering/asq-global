import { loginUser } from '@/chains/login'
import bookingPage from '@/pages/booking'
import homePage from '@/pages/home'
import searchPage from '@/pages/search'
import spacesPage from '@/pages/spaces'
import emailsClient from '@/pages/emails'
import mockExternalRequests from '@/utils/mockExternalRequest'
import { ProfileType } from '@/data/base'

const createBookingRequest = (
  user: ProfileType,
  spaceCardNumber = 0,
  login = true,
) => {
  homePage.openHomePage()
  if (login) {
    loginUser(user)
  }
  emailsClient.clearEmails()
  mockExternalRequests()
  searchPage.openSearchPage()
  searchPage.clickOnSearchResult(spaceCardNumber)
  spacesPage.nextWeekBtn()
  spacesPage.pickerDayOption(2, '9:00', '21:00')
  bookingPage.addAmountOfAttendees('2')
  spacesPage.bookingNowBtn(false)
  spacesPage.exitBookingRequestConfirmation()
  spacesPage.bookingNowBtn(false)
  spacesPage.acceptBookingRequestConfirmation()
  bookingPage.enterMeetingInfo()
  bookingPage.clickContinueOnMeetingInfo()
}
export default createBookingRequest
