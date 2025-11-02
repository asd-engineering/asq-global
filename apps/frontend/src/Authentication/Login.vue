<template>
  <div class="login-wrapper">
    <div class="login">
      <div class="login--header">
        <h1>{{ $t('login.label_header') }}</h1>
        <span>{{ $t('login.label_continue') }}</span>
      </div>
      <div class="login--body">
        <WMButton
          :straight="true"
          color="accent"
          class="login--social-button"
          @click="getOAuthLink(SocialProviders.FACEBOOK)"
        >
          <img
            src="https://media.asq.global/gallery/assets/common/facebook.png?tr=w-18,h-18"
            alt="Facebook"
            class="social-icon"
            loading="lazy"
          />
          {{ $t('social.facebook') }}
        </WMButton>
        <WMButton
          :straight="true"
          color="accent"
          class="login--social-button"
          @click="getOAuthLink(SocialProviders.GOOGLE)"
        >
          <img
            src="https://media.asq.global/gallery/assets/common/google.png?tr=w-18,h-18"
            alt="Google"
            class="social-icon"
            loading="lazy"
          />
          {{ $t('social.google') }}
        </WMButton>
        <WMButton
          :straight="true"
          color="accent"
          class="login--social-button"
          @click="getOAuthLink(SocialProviders.LINKEDIN)"
        >
          <img
            src="https://media.asq.global/gallery/assets/common/linkedin.png?tr=w-18,h-18"
            alt="LinkedIn"
            class="social-icon"
            loading="lazy"
          />
          {{ $t('social.linkedin') }}
        </WMButton>
        <form
          v-if="loginMethod"
          class="login--form"
          @submit.prevent="handleLoginForm($v.loginForm)"
          @keyup.enter="handleLoginForm($v.loginForm)"
        >
          <i class="fa-solid fa-arrow-right-arrow-left fa-xs" />
          <span
            class="login--change-button"
            style="margin-left: 5px"
            @click.stop="toggleLoginMethod(null, $v.loginForm)"
          >
            {{ $t('login.change_login_method') }}
          </span>
          <PhoneNumber
            v-if="loginMethod === LoginMethods.PHONE"
            v-model.trim="$v.loginForm.phone.$model"
            mobile
            :placeholder="$t('login.input_placeholder_phone_login')"
            :error="errors.fields.phone"
            :autofocused="true"
          />
          <WMInput
            v-if="loginMethod === LoginMethods.EMAIL"
            v-model.trim="$v.loginForm.email.$model"
            class="email-input"
            :error="errors.fields.email"
            :placeholder="$t('login.input_placeholder_email_login')"
            :autofocused="true"
          />
          <Tip v-if="errors.general" class="login-error" type="error">
            {{ $t(`${errors.general}`) }}
          </Tip>
          <WMButton :straight="true" class="login--submit-button">{{
            $t('login.button_label_login')
          }}</WMButton>
        </form>
        <span v-if="!loginMethod" class="login--or">{{
          $t('login.label_or')
        }}</span>
        <WMButton
          v-if="!loginMethod"
          :straight="true"
          color="accent"
          class="login--submit-button"
          icon-class-name="fa-solid fa-envelope fa-lg"
          @click.stop="toggleLoginMethod(LoginMethods.EMAIL)"
        >
          <span style="margin-left: 5px">{{
            $t('login.button_label_continue_with_email')
          }}</span>
        </WMButton>
        <WMButton
          v-if="!loginMethod"
          :straight="true"
          color="accent"
          class="login--submit-button"
          icon-class-name="fa-solid fa-phone fa-lg"
          @click.stop="toggleLoginMethod(LoginMethods.PHONE)"
        >
          <span style="margin-left: 5px">
            {{ $t('login.button_label_continue_with_phone') }}
          </span>
        </WMButton>
        <p class="login--sign-up">
          {{ $t('login.link_label') }}
          <router-link
            :to="{
              query: { ...$route.query, authPopup: AuthPopups.SIGN_UP }
            }"
            >{{ $t('login.link_url_label') }}
          </router-link>
        </p>
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  ref,
  onMounted,
  onUnmounted,
  reactive,
  SetupContext
} from '@vue/composition-api';
import { validationMixin, Validation } from 'vuelidate';
import { required, email } from 'vuelidate/lib/validators';
import {
  AuthPopups,
  SocialProviders,
  LoginMethods,
  AUTH_SESSION_STORAGE_KEYS,
  AuthFlow
} from '@/Authentication/authentication.const';
import PhoneNumber from '@/uikit/PhoneNumber';
import Tip from '@/uikit/Tip.vue';
import {
  isValid,
  prefixError,
  server,
  serverValidationMixin,
  useValidation
} from '@/util/validation';
import {
  UserRoleState,
  useUpdateUserStateMutation,
  useGetSocialNetworkAuthUrlQuery,
  GetSocialNetworkAuthUrlQuery,
  GetSocialNetworkAuthUrlQueryVariables
} from '@/generated-types/graphql.types';
import { withAuthMutationHook } from '@/util/hooks';
import i18n from '@/i18n/i18n-setup';
import { redirectUserToPrev } from '@/Authentication/utils/user';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { BookingRoutes } from '@/Booking/booking.const';
import { Nullable } from '@/typings/global';
import { useMeta } from '@/shared/composables/useMeta';
import { ApolloQueryResult } from 'apollo-client/core/types';
import {
  UseQueryReturn,
  UseQueryOptions
} from '@vue/apollo-composable/dist/useQuery';

const VerificationPopups = {
  [LoginMethods.PHONE]: AuthPopups.PHONE_LOGIN,
  [LoginMethods.EMAIL]: AuthPopups.EMAIL_LOGIN
};

const updateProfile = withAuthMutationHook(useUpdateUserStateMutation);

export default defineComponent({
  components: {
    PhoneNumber,
    Tip
  },
  mixins: [validationMixin, serverValidationMixin],
  validations: {
    loginForm: {
      phone: {
        formatted_number: {
          required,
          phone: server('phone')
        }
      },
      email: {
        required,
        email,
        _email: server('_email')
      }
    }
  },
  setup(_: unknown, context: SetupContext) {
    const { root, emit } = context;
    const loginForm = ref({
      phone: {},
      email: ''
    });
    const { mutate } = updateProfile({ clientId: 'legacy' });
    const loginMethod = ref<Nullable<LoginMethods>>(null);
    const socialNetworkAuthQueryVariables =
      reactive<GetSocialNetworkAuthUrlQueryVariables>({
        socialNetwork: '',
        authFlow: AuthFlow.LOGIN
      });
    const socialNetworkAuthQueryOptions = reactive<
      UseQueryOptions<
        GetSocialNetworkAuthUrlQuery,
        GetSocialNetworkAuthUrlQueryVariables
      >
    >({
      enabled: false,
      fetchPolicy: 'network-only'
    });
    const oauthCode = ref<string>('');
    const query = root.$route.query;
    const oAuthCode = query.code;
    oauthCode.value =
      oAuthCode && typeof oAuthCode === 'string' ? oAuthCode : '';

    const { errors, validate, reset, serverErrors } = useValidation();

    const {
      refetch,
      onResult
    }: UseQueryReturn<
      GetSocialNetworkAuthUrlQuery,
      GetSocialNetworkAuthUrlQueryVariables
    > = useGetSocialNetworkAuthUrlQuery(
      socialNetworkAuthQueryVariables,
      socialNetworkAuthQueryOptions
    );

    const handleSocialLogin = async (code: string) => {
      try {
        const userData = await globalThis.$store.dispatch(
          'authentication/socialAuth',
          {
            socialProvider: localStorage.getItem('socialNetworkProviderName'),
            accessToken: code,
            authFlow: AuthFlow.LOGIN
          }
        );

        localStorage.removeItem('socialNetworkProviderName');

        if (userData.account_state === UserRoleState.Vendor) {
          if (!userData.organisation_id) {
            globalThis.$router.push(
              useGetLocalizedPath('vendor/onboarding/organisation-details')
            );
          } else {
            globalThis.$router.push(
              useGetLocalizedPath(
                `${BookingRoutes.BOOKINGS}/${BookingRoutes.VENDOR}`
              )
            );
          }
          return;
        }

        if (userData?.is_created) {
          if (process.browser) {
            const role = window.sessionStorage.getItem(
              AUTH_SESSION_STORAGE_KEYS.ACTION_FLOW_ROLE_TYPE
            );

            window.sessionStorage.removeItem(
              AUTH_SESSION_STORAGE_KEYS.ACTION_FLOW_ROLE_TYPE
            );

            if (role) {
              await mutate({ profile: { accountState: role } });
            }

            globalThis.$router.replace({
              query: {
                ...root.$route.query,
                authPopup: role
                  ? AuthPopups.COMPLETE_ACCOUNT
                  : AuthPopups.SELECT_ROLE
              }
            });
          }
        } else {
          redirectUserToPrev(true);
        }
      } catch (error) {
        console.log(error, 'Social login error');
      }
    };

    const getOAuthLink = async (socialProvider: SocialProviders) => {
      try {
        // enable useGetSocialNetworkAuthUrlQuery
        socialNetworkAuthQueryOptions.enabled = true;
        socialNetworkAuthQueryVariables.socialNetwork = socialProvider;

        refetch(socialNetworkAuthQueryVariables);

        onResult((result: ApolloQueryResult<GetSocialNetworkAuthUrlQuery>) => {
          const authLink =
            result?.data?.get_social_network_authorization_url
              ?.authorization_url;

          localStorage.setItem('socialNetworkProviderName', socialProvider);
          const locale = i18n.locale
            ? i18n.locale.toUpperCase()
            : i18n.fallbackLocale?.toString().toUpperCase();
          localStorage.setItem('signupLocale', locale);
          if (authLink) window.location.href = authLink;
        });
      } catch (error) {
        console.log(error, 'Social login error');
      }
    };

    const handleLoginForm = async (loginForm: Validation) => {
      try {
        let val = '';
        let verifyPopupType = '';
        const {
          $model: { phone, email }
        } = loginForm;

        validate(loginForm);
        if (loginMethod.value) {
          if (!isValid(loginForm[loginMethod.value])) return;

          verifyPopupType = VerificationPopups[loginMethod.value];
          val =
            verifyPopupType === AuthPopups.PHONE_LOGIN
              ? phone
              : email.toLowerCase();
        }

        const { account_id } = await globalThis.$store.dispatch(
          'authentication/login',
          val
        );
        emit('submit', {
          val:
            verifyPopupType === AuthPopups.PHONE_LOGIN
              ? phone.formatted_number
              : email.toLowerCase(),
          accountId: account_id,
          loginMethod: loginMethod.value
        });
        globalThis.$router.replace({
          query: {
            ...root.$route.query,
            authPopup: verifyPopupType
          }
        });
      } catch (error: any) {
        validate(loginForm, prefixError('email', error));
      }
    };

    const toggleLoginMethod = (
      method: Nullable<LoginMethods>,
      loginForm?: Validation
    ) => {
      loginMethod.value = method;
      if (loginForm) {
        loginForm.$model.email = '';
        loginForm.$model.phone = '';
        loginForm?.$reset();
        reset();
      }
    };

    onMounted(async () => {
      if (oauthCode.value) {
        await handleSocialLogin(oauthCode.value);
      }

      useMeta({
        noIndex: true
      });
    });

    onUnmounted(() => {
      useMeta({
        noIndex: false
      });
    });

    return {
      errors,
      loginForm,
      loginMethod,
      serverErrors,
      AuthPopups,
      LoginMethods,
      SocialProviders,
      UserRoleState,
      getOAuthLink,
      handleLoginForm,
      toggleLoginMethod
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.login-wrapper {
  padding: 0 56px;
}

.login {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  flex-shrink: 0;

  &-error {
    margin-top: 12px;
  }

  &--body {
    margin-top: 18px;
    width: 272px;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }

  &--header {
    span {
      display: inline-block;
      margin-top: 20px;
      color: var.$dark-2;
      @include mixins.font-16px-22lh-Regular;
    }
  }

  &--or {
    display: inline-block;
    margin-bottom: 12px;
    margin-top: 20px;
    color: var.$dark-3;
    @include mixins.font-16px-22lh-Regular;
  }

  &--sign-up {
    margin-top: 16px;

    a {
      color: var.$blue-1;
      @include mixins.font-16px-22lh-Regular;
    }
  }

  @media #{var.$small} {
    width: 100%;
  }

  &--form {
    margin-top: 20px;

    ::v-deep {
      .form-input {
        width: 100%;
      }
    }
  }

  &--change-button {
    display: inline-block;
    margin-bottom: 15px;

    &:hover {
      cursor: pointer;
      text-decoration: underline;
    }

    i {
      font-size: 22px;
    }
  }

  ::v-deep {
    .login--submit-button {
      margin-top: 12px;
    }

    .login--social-button {
      display: flex;
      justify-content: center;
      @include mixins.font-16px-22lh-Medium;
      position: relative;

      &:not(:last-of-type) {
        margin-bottom: 12px;
      }

      .social-icon {
        position: absolute;
        left: 18px;
        width: 18px;
        height: 18px;
      }
    }
  }
}
</style>
