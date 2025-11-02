<template>
  <div class="complete-account--wrapper">
    <div class="complete-account">
      <div class="complete-account--header">
        <h1>{{ $t('signup_email.label_header_social') }}</h1>
        <p v-if="currentSocialProvider">
          {{ $t('signup_email.label_header_social_info') }}
          <span class="social-provider-name">{{ currentSocialProvider }}</span>
        </p>
      </div>
      <div class="complete-account--body">
        <form
          class="complete-account--form"
          @submit.prevent="handleCompleteAccount($v.completeAccountForm)"
        >
          <WMInput
            v-model="$v.completeAccountForm.firstName.$model"
            data-gtm="complete_account_form_first_name_input"
            :error="errors.fields.firstName"
            :placeholder="
              $t('signup_email.input_placeholder_first_name')
            "
          />
          <WMInput
            v-model="$v.completeAccountForm.lastName.$model"
            data-gtm="complete_account_form_last_name_input"
            :error="errors.fields.lastName"
            :placeholder="
              $t('signup_email.input_placeholder_last_name')
            "
          />
          <PhoneNumber
            v-model="$v.completeAccountForm.phone.$model"
            data-gtm="complete_account_form_phone_number_input"
            mobile
            :error="errors.fields.phone"
            :placeholder="$t('signup_email.input_placeholder_phone')"
          />
          <WMInput
            v-model="$v.completeAccountForm.email.$model"
            data-gtm="complete_account_form_email_input"
            disabled
            :error="errors.fields.email"
            :placeholder="$t('signup_email.input_placeholder_email')"
          />
          <WMCheckbox
            v-model="$v.completeAccountForm.isSubscribed.$model"
            data-gtm="complete_account_receive_marketing_updates_checkbox"
            :label="$t('signup_email.checkbox_label_subscribe')"
          />
          <hr />
          <Tip
            v-if="errors.general"
            class="complete-account__error"
            type="error"
          >
            {{ errors.general }}
          </Tip>
          <WMButton
            data-gtm="complete_account_form_continue_button"
            :straight="true"
            class="complete-account--form-submit-button"
            icon-class-name="fa-solid fa-check fa-lg"
          >
            <span style="margin-left: 5px">{{
              $t('signup_email.button_label_action_social')
            }}</span>
          </WMButton>
        </form>
        <Info />
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  computed,
  watch,
  ref,
  SetupContext
} from '@vue/composition-api';
import { validationMixin, Validation } from 'vuelidate';
import { required, email } from 'vuelidate/lib/validators';
import Info from '@/Authentication/components/Info.vue';
import {
  serverValidationMixin,
  server,
  useValidation
} from '@/util/validation';
import PhoneNumber from '@/uikit/PhoneNumber';
import { useCompleteAccountMutation } from '@/generated-types/graphql.types';
import { withAuthMutationHook } from '@/util/hooks';
import omit from 'lodash/omit';
import {
  AuthPopups,
  SocialProviders
} from '@/Authentication/authentication.const';
import Tip from '@/uikit/Tip.vue';
import { toCamelCase } from '@/util/transform';

const completeAccount = withAuthMutationHook(useCompleteAccountMutation);

export default defineComponent({
  components: {
    PhoneNumber,
    Info,
    Tip
  },
  mixins: [validationMixin, serverValidationMixin],
  validations: {
    completeAccountForm: {
      firstName: {
        required
      },
      lastName: {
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
  props: {
    user: {
      type: Object as any,
      default: null
    }
  },
  setup(props: any, context: SetupContext) {
    const { root, emit } = context;
    const completeAccountForm = ref({
      firstName: props.user.first_name,
      lastName: props.user.last_name,
      email: props.user.email,
      phone: {
        formatted_number: props.user.phone
      },
      isSubscribed: false
    });

    const { errors, serverErrors, validate } = useValidation();
    const { mutate } = completeAccount({ clientId: 'legacy' });

    watch(
      () => props.user,
      () => {
        if (props.user && props.user.phone) {
          globalThis.$router.replace({
            query: {
              ...root.$route.query,
              authPopup: undefined
            }
          });
        }
      },
      { immediate: true }
    );

    const handleCompleteAccount = async (completeAccountForm: Validation) => {
      try {
        const valid = validate(completeAccountForm);
        if (!valid) {
          return;
        }

        await mutate({
          profile: {
            ...omit(completeAccountForm.$model, ['email']),
            phone: toCamelCase(completeAccountForm.$model.phone)
          }
        });

        globalThis.$router.replace({
          query: {
            ...root.$route.query,
            authPopup: undefined
          }
        });

        emit('submit', {
          phone: completeAccountForm.$model.phone.formatted_number,
          accountId: props.user.account_id
        });
        globalThis.$router.replace({
          query: {
            ...globalThis.$router.query,
            authPopup: AuthPopups.PHONE_CONFIRMATION
          }
        });
      } catch (error: any) {
        validate(completeAccountForm, error);
      }
    };

    return {
      completeAccountForm,
      currentSocialProvider: computed(() => {
        if (props.user?.social_networks) {
          const keys = Object.keys(props.user?.social_networks);
          return keys[0] as SocialProviders;
        }

        return null;
      }),
      errors,
      serverErrors,
      handleCompleteAccount
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/mixins';

.social-provider-name {
  text-transform: capitalize;
}

.complete-account {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;

  &--header {
    text-align: center;

    p {
      margin-top: 6px;
    }
  }

  &--wrapper {
    padding: 0 65px 7px;
  }

  &__error {
    margin-top: 28px;
  }

  &--body {
    width: 272px;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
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
}
</style>
