import { loginExistingUser } from '@/chains/login'
import homePage from '@/pages/home'

const loginAndOpenNotifications = (email: string) => {
  homePage.openHomePage()
  loginExistingUser(email)
  homePage.verifyNotificationIcon()
  homePage.clickNotifications()
}
export default loginAndOpenNotifications
