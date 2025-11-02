const selectors: Record<string, string> = {
  loginBtn: '.button-marnix',
  avatar: '.avatar img',
  profileMenu: '.account-modal',
  logoutBtn: '[data-cy=logout-link]',
  profilePageBtn: '[data-cy=account-link]',
  headerLink: '.header a',
  notificationIcon: '.menu-link__notifications .red-dot',
  notificationsButton: '.header-container .menu-bookings-link',
  adminButton: '.header-right .menu-admin-link',
  stateToggle: '.ui-toggle',
  attendeesFilterInput: "input[placeholder='10']",
  menuContent: '.list-item-content__title',
  menuNotificationsLocales: 'profile.side_menu.notifications',
  menuHelpdeskLocales: 'header.faq',
  menuContactLocales: 'header.contact',
  menuBlogLocales: 'header.blog',
  menuHowToLocales: 'how_to.title',
  menuAboutUsLocales: 'header.about_us',
  subTabMenuItem: 'ul.menu-popup-list li.list-item',
}

export default selectors
