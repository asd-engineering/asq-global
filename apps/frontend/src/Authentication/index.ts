import { Module } from '@/typings/general';

import AuthenticationStore from '@/Authentication/authentication.store';

const authenticationModule: Module = {
  store: AuthenticationStore
};

export default authenticationModule;
