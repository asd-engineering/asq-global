<template>
  <div class="sign-up-wrapper">
    <div v-if="!signUpWithEmailForm" class="sign-up">
      <h1>{{ $t('signup.label_header') }}</h1>
      <div v-if="!accountRole" class="sign-up">
        <WMButton
          :straight="true"
          class="sign-up--role-select"
          color="primary"
          icon-class-name="fa-solid fa-handshake fa-lg"
          @click="selectAccountRole(UserRoleState.Booker)"
        >
          <span style="margin-left: 5px">
            {{ $t('signup.tab_label_tenant') }}
          </span>
        </WMButton>
        <WMButton
          :straight="true"
          class="sign-up--role-select"
          color="accent"
          icon-class-name="fa-solid fa-house-user fa-lg"
          @click="selectAccountRole(UserRoleState.Vendor)"
        >
          <span style="margin-left: 5px">
            {{ $t('signup.tab_label_venue') }}
          </span>
        </WMButton>
      </div>
      <div v-else class="sign-up">
        <span class="sign-up--continue">{{ $t('signup.label_continue') }}</span>
        <ChangeRole
          :account-role="accountRole"
          @click.native="selectAccountRole(null)"
        />
        <WMButton
          :straight="true"
          color="accent"
          class="sign-up--social-button"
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
          class="sign-up--social-button"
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
          class="sign-up--social-button"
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
        <span class="sign-up--or">{{ $t('signup.label_or') }}</span>
        <WMButton
          :straight="true"
          color="accent"
          class="sign-up--email-button"
          @click.stop="toggleSignUpWihEmail"
        >
          <i class="fa-solid fa-envelope fa-lg" />
          <span style="margin-left: 5px">{{
            $t('signup.button_label_email_signup')
          }}</span>
        </WMButton>
      </div>
      <p class="sign-up--login">
        {{ $t('signup.label_signup') }}
        <router-link
          :to="{
            query: { ...$route.query, authPopup: AuthPopups.LOGIN }
          }"
          >{{ $t('signup.label_signup_link') }}
        </router-link>
      </p>
    </div>
    <div v-else class="sign-up">
      <h1>
        {{ $t('signup_email.label_header') }}
      </h1>
      <div class="sign-up--info">
        <p>
          {{ $t('signup_email.label_social') }}
          <span
            class="link-dark"
            @click="getOAuthLink(SocialProviders.FACEBOOK)"
            >{{ $t('social.facebook') }}</span
          >,
          <span
            class="link-dark"
            @click="getOAuthLink(SocialProviders.GOOGLE)"
            >{{ $t('social.google') }}</span
          >
          {{ $t('signup_email.label_or') }}
          <span
            class="link-dark"
            @click="getOAuthLink(SocialProviders.LINKEDIN)"
            >{{ $t('social.linkedin') }}</span
          >
        </p>
        <ChangeRole
          :account-role="accountRole"
          @click.native="selectAccountRole(null)"
        />
      </div>
      <form class="sign-up--form" @submit.prevent="handleSignUp($v.signUpForm)">
        <WMInput
          v-model="$v.signUpForm.firstName.$model"
          :error="errors.fields.firstName"
          :placeholder="
            $t('signup_email.input_placeholder_first_name')
          "
          :max-length="80"
        />
        <WMInput
          v-model="$v.signUpForm.lastName.$model"
          :error="errors.fields.lastName"
          :placeholder="
            $t('signup_email.input_placeholder_last_name')
          "
          :max-length="80"
        />
        <InfoBlock class="infoblock-phone-usage">
          {{ $t('signup_email.infoblock_phone_usage') }}
        </InfoBlock>
        <PhoneNumber
          v-model="$v.signUpForm.phone.$model"
          mobile
          :error="errors.fields.phone"
          :placeholder="$t('signup_email.input_placeholder_phone')"
        />
        <WMInput
          v-model="$v.signUpForm.email.$model"
          :error="errors.fields.email"
          :placeholder="$t('signup_email.input_placeholder_email')"
        />
        <WMCheckbox
          v-model="$v.signUpForm.isSubscribed.$model"
          :label="$t('signup_email.checkbox_label_subscribe')"
        />
        <hr />
        <Tip v-if="errors.general" class="sign-up__error" type="error">
          {{ errors.general }}
        </Tip>
        <WMButton :straight="true" class="sign-up--form-submit-button">{{
          $t('signup_email.button_label_action')
        }}</WMButton>
      </form>
      <Info />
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
  computed,
  SetupContext
} from '@vue/composition-api';
import { Validation, validationMixin } from 'vuelidate';
import { email, required, helpers } from 'vuelidate/lib/validators';
import {
  useGetSocialNetworkAuthUrlQuery,
  UserRoleState,
  GetSocialNetworkAuthUrlQuery,
  GetSocialNetworkAuthUrlQueryVariables
} from '@/generated-types/graphql.types';
import { toKebabCase } from '@/util/transform';
import {
  AuthPopups,
  SignUpSources,
  SocialProviders,
  AUTH_SESSION_STORAGE_KEYS,
  AuthFlow
} from '@/Authentication/authentication.const';
import ChangeRole from '@/Authentication/components/ChangeRole.vue';
import Info from '@/Authentication/components/Info.vue';
import PhoneNumber from '@/uikit/PhoneNumber';
import Tip from '@/uikit/Tip.vue';
import {
  prefixError,
  server,
  serverValidationMixin,
  useValidation
} from '@/util/validation';
import InfoBlock from '@/shared/components/InfoBlock.vue';
import i18n from '@/i18n/i18n-setup';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { Nullable } from '@/typings/global';
import { useMeta } from '@/shared/composables/useMeta';
import { ApolloQueryResult } from 'apollo-client/core/types';
import {
  UseQueryReturn,
  UseQueryOptions
} from '@vue/apollo-composable/dist/useQuery';

// Allows only alphabetical symbols (with support of acute accents/umlauts/etc.) and hyphens
const alphabetAndDashOnlyValidator = helpers.regex(
  'alphabetAndDashOnly',
  /^[a-zA-ZÀ-ÿ- ]*$/i
);

export default defineComponent({
  components: {
    ChangeRole,
    Info,
    PhoneNumber,
    InfoBlock,
    Tip
  },
  mixins: [validationMixin, serverValidationMixin],
  validations: {
    signUpForm: {
      firstName: {
        alphabetAndDashOnlyValidator,
        required
      },
      lastName: {
        alphabetAndDashOnlyValidator,
        required
      },
      email: {
        required,
        email,
        _email: server('_email')
      },
      phone: {
        formatted_number: {
          required,
          phone: server('phone')
        }
      },
      isSubscribed: {
        required
      }
    }
  },
  setup(_: unknown, context: SetupContext) {
    const { root, emit } = context;
    const signUpForm = ref({
      firstName: '',
      lastName: '',
      email: '',
      phone: {},
      isSubscribed: true
    });

    const { errors, validate, serverErrors } = useValidation();
    const accountRole = ref<Nullable<UserRoleState>>(null);
    const signUpWithEmailForm = ref<boolean>(false);
    const socialNetworkAuthQueryVariables =
      reactive<GetSocialNetworkAuthUrlQueryVariables>({
        socialNetwork: '',
        authFlow: AuthFlow.SIGNUP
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
    const oauthCode = ref<Nullable<string>>(null);
    const query = root.$route.query;
    oauthCode.value = query.code;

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

    const signUpSource = computed(() => query.source);
    if (signUpSource.value === SignUpSources.BECOME_VENDOR_PAGE) {
      accountRole.value = UserRoleState.Vendor;
      signUpWithEmailForm.value = false;
    }

    onMounted(async () => {
      if (process.browser) {
        const role = window.sessionStorage.getItem(
          AUTH_SESSION_STORAGE_KEYS.ACTION_FLOW_ROLE_TYPE
        );

        window.sessionStorage.removeItem(
          AUTH_SESSION_STORAGE_KEYS.ACTION_FLOW_ROLE_TYPE
        );

        if (role) {
          accountRole.value = role as UserRoleState;
        }
      }

      if (oauthCode.value) {
        await handleSocialSignUp(oauthCode.value);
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

    const selectAccountRole = (role: Nullable<UserRoleState>): void => {
      accountRole.value = role;
      signUpWithEmailForm.value = false;
    };

    const getOAuthLink = async (socialProvider: SocialProviders) => {
      try {
        // enable useGetSocialNetworkAuthUrlQuery
        socialNetworkAuthQueryOptions.enabled = true;
        socialNetworkAuthQueryVariables.socialNetwork = socialProvider;

        refetch();

        onResult((result: ApolloQueryResult<GetSocialNetworkAuthUrlQuery>) => {
          const authLink =
            result?.data?.get_social_network_authorization_url
              ?.authorization_url;

          localStorage.setItem('socialNetworkProviderName', socialProvider);
          if (accountRole.value) {
            localStorage.setItem(
              'socialNetworkSelectedAccountRole',
              accountRole.value.toString()
            );
          }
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

    const handleSocialSignUp = async (code: string) => {
      try {
        const userData = await globalThis.$store.dispatch(
          'authentication/socialAuth',
          {
            socialProvider: localStorage.getItem('socialNetworkProviderName'),
            accessToken: code,
            authFlow: AuthFlow.SIGNUP,
            accountRole: localStorage.getItem(
              'socialNetworkSelectedAccountRole'
            )
          }
        );

        localStorage.removeItem('socialNetworkProviderName');
        localStorage.removeItem('socialNetworkSelectedAccountRole');

        if (userData?.is_created) {
          if (userData?.account_state === UserRoleState.Vendor) {
            globalThis.$router.push(
              useGetLocalizedPath('vendor/onboarding/organisation-details')
            );
            return;
          }

          globalThis.$router.replace({
            query: {
              ...root.$route.query,
              authPopup: AuthPopups.COMPLETE_ACCOUNT
            }
          });
        } else {
          globalThis.$router.replace({
            query: {
              ...root.$route.query,
              authPopup: undefined
            }
          });
        }
      } catch (error) {
        console.log(error, 'handleSocialSignUp error');
      }
    };
    const toggleSignUpWihEmail = (): void => {
      signUpWithEmailForm.value = true;
    };

    const handleSignUp = async (sigUpForm: Validation) => {
      const userData: { [k: string]: any } = {
        ...toKebabCase(sigUpForm.$model),
        locale: globalThis.$i18n.locale.toUpperCase(),
        account_state: accountRole.value,
        email: sigUpForm.$model.email.toLowerCase()
      };
      const valid = validate(sigUpForm);
      if (!valid) {
        return;
      }

      try {
        const { account_id } = await globalThis.$store.dispatch(
          'authentication/signUpEmail',
          userData
        );

        emit('submit', {
          ...userData,
          accountId: account_id,
          phone: userData.phone.formatted_number
        });
        globalThis.$router.replace({
          query: {
            ...root.$route.query,
            authPopup: AuthPopups.EMAIL_CONFIRMATION
          }
        });
        return;
      } catch (error: any) {
        validate(sigUpForm, prefixError('email', error));
      }
    };

    return {
      accountRole,
      errors,
      serverErrors,
      signUpForm,
      signUpWithEmailForm,
      AuthPopups,
      SocialProviders,
      UserRoleState,
      getOAuthLink,
      handleSignUp,
      selectAccountRole,
      toggleSignUpWihEmail
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.sign-up-wrapper {
  max-width: 400px;

  @media #{var.$medium}, #{var.$large} {
    padding: 0 42px 7px;
  }

  .infoblock-phone-usage {
    margin-bottom: 15px;
  }
}

.sign-up {
  min-width: 280px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;

  @media #{var.$small} {
    padding: 0 15px;
    background: var.$white;
  }

  &__error {
    margin-top: 28px;
  }

  &--form {
    margin-top: 22px;
    margin-bottom: 14px;

    ::v-deep {
      .form-input,
      .form-tel-input {
        margin-bottom: 12px;
      }

      .checkbox {
        padding: 0;

        .label-text {
          @include mixins.font-14px-20lh-Regular;
        }
      }
    }

    &-submit-button {
      margin-top: 28px;
    }
  }

  &--role-select {
    margin-top: 20px;
  }

  &--info {
    @include mixins.font-16px-22lh-Regular;
    color: var.$dark-3;
    margin-top: 14px;
    text-align: center;
  }

  &--login {
    margin-top: 16px;

    a {
      color: var.$blue-1;
      @include mixins.font-16px-22lh-Regular;
    }
  }

  &--account-role {
    margin-top: 29px;
    margin-bottom: 20px;
  }

  &--continue {
    margin-bottom: 12px;
    color: var.$dark-2;
    @include mixins.font-16px-22lh-Medium;
  }

  &--or {
    display: inline-block;
    margin-bottom: 12px;
    margin-top: 8px;
    color: var.$dark-3;
    @include mixins.font-16px-22lh-Regular;
  }

  ::v-deep {
    .sign-up--social-button {
      display: flex;
      justify-content: center;
      @include mixins.font-16px-22lh-Medium;
      position: relative;

      &:not(:last-child) {
        margin-bottom: 12px;
      }

      .social-icon {
        position: absolute;
        left: 18px;
        width: 18px;
        height: 18px;
      }
    }

    .sign-up--email-button {
      position: relative;
      @include mixins.font-16px-22lh-Regular;
    }
  }
}
</style>
