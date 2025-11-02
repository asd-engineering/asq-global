import LocalDB from '@/shared/services/db';

const SET_USER = (state: any, user: any): void => {
  state.user = user;
};

const UPDATE_USER = (state: any, user: any): void => {
  Object.keys(user).forEach((key: string): void => {
    state.user[key] = user[key];
  });
};

const SET_CHAT = (state: any, chat: any) => {
  state.chat = chat;
};

const SET_TOKENS = (state: any, data: any): void => {
  if (data.access_token && data.refresh_token) {
    LocalDB.instance().setItem(LocalDB.FIELDS.ACCESS_TOKEN, data.access_token);
    LocalDB.instance().setItem(
      LocalDB.FIELDS.REFRESH_TOKEN,
      data.refresh_token
    );
  }
};

const CLEAR_TOKENS = (): void => {
  LocalDB.instance().setItem(LocalDB.FIELDS.ACCESS_TOKEN, '');
  LocalDB.instance().setItem(LocalDB.FIELDS.REFRESH_TOKEN, '');
};

const TOGGLE_USER_LOGGED = (state: any, flag: boolean): void => {
  state.userLoggedIn = flag;
  LocalDB.instance().setCookie(LocalDB.FIELDS.LOGGED_IN, flag);
};

export default {
  SET_USER,
  SET_CHAT,
  UPDATE_USER,
  SET_TOKENS,
  CLEAR_TOKENS,
  TOGGLE_USER_LOGGED
};
