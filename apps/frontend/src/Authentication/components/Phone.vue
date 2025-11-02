<template>
  <div class="verification-wrapper">
    <div class="verification">
      <h1>{{ $t('code_verify.label_header') }}</h1>
      <p class="verification--info">
        {{
          modeType === 'confirmation'
            ? $t('code_verify.label_phone_verification_info')
            : $t('code_verify.label_login_phone_info')
        }}
      </p>
      <span v-if="!showUpdatePhone" class="verification--phone-or-email">
        {{ submittedPhone }}
      </span>
      <form
        v-if="!showUpdatePhone"
        class="verification--code-form"
        @submit.prevent="handlePhoneCode($v.verificationCode)"
      >
        <WMInput
          v-model.trim="$v.verificationCode.code.$model"
          class="code-verification-input"
          input-type="code"
          :max-length="4"
          :placeholder="$t('code_verify.label_phone_code')"
          :error="errors.fields.code"
          :autofocused="true"
        />
        <WMButton icon-class-name="fa-solid fa-arrow-right fa-lg">
          <span style="margin-left: 5px">{{
            modeType === 'confirmation'
              ? $t('code_verify.button_label_phone_verify')
              : $t('code_verify.button_label_code_login')
          }}</span>
        </WMButton>
      </form>
      <form
        v-else
        class="verification--change-form"
        @submit.prevent="handlePhoneUpdateSubmit($v.phoneVerificationForm)"
      >
        <PhoneNumber
          v-model.trim="$v.phoneVerificationForm.$model.phone"
          mobile
          :error="errors.fields.phone"
        />
        <WMButton straight icon-class-name="fa-solid fa-pen fa-lg">
          <span style="margin-left: 5px">{{
            modeType === 'confirmation'
              ? $t('code_verify.button_label_change_phone_number')
              : $t('code_verify.button_label_update_phone_number')
          }}</span>
        </WMButton>
      </form>
      <Tip v-if="errors.general" class="verification__error" type="error">
        {{ errors.general }}
      </Tip>
      <hr />
      <h3 class="verification--question">
        {{ $t('code_verify.label_question_login_phone') }}
      </h3>
      <WMButton
        :straight="true"
        color="accent"
        class="verification--button"
        icon-class-name="fa-solid fa-pen fa-lg"
        @click.prevent="toggleChangePhoneForm"
      >
        <span style="margin-left: 5px">{{
          $t('code_verify.button_label_change_login_phone')
        }}</span>
      </WMButton>
      <WMButton
        straight
        color="accent"
        class="verification--button"
        :disabled="timer > 0"
        :icon-class-name="timer > 0 ? '' : 'fa-solid fa-repeat fa-lg'"
        @click.prevent="resendPhoneLogin($v.phoneVerificationForm)"
      >
        <span v-if="!timer" style="margin-left: 5px">{{
          modeType === 'confirmation'
            ? $t('code_verify.button_label_change_phone_number')
            : $t('code_verify.button_label_resend_login_phone')
        }}</span>
        <span v-else
          >{{ $t('code_verify.button_label_resend_timer') }} 00:{{
            timeZero(timer)
          }}</span
        >
      </WMButton>
    </div>
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  ref,
  watch,
  SetupContext
} from '@vue/composition-api';
import { required } from 'vuelidate/lib/validators';
import { Validation, validationMixin } from 'vuelidate';
import {
  server,
  serverValidationMixin,
  useValidation,
  validationRules
} from '@/util/validation';
import { useResendTimer } from '@/util/hooks';
import Tip from '@/uikit/Tip.vue';
import PhoneNumber from '@/uikit/PhoneNumber';
import { UserRoleState } from '@/generated-types/graphql.types';
import { timeZero } from '@/util/filters';
import { AuthPopups } from '@/Authentication/authentication.const';
import { toCamelCase } from '@/util/transform';
import { useGetLocalizedPath } from '@/util/globalHelpers';

export default defineComponent({
  components: {
    PhoneNumber,
    Tip
  },
  mixins: [validationMixin, serverValidationMixin],
  validations: {
    phoneVerificationForm: {
      phone: {
        formatted_number: {
          required,
          phone: server('phone')
        }
      }
    },
    verificationCode: {
      code: {
        required,
        code: server('code')
      }
    }
  },
  props: {
    phoneData: {
      type: Object,
      default: () => {}
    },
    modeType: {
      type: String,
      default: 'confirmation'
    }
  },
  setup(props: any, context: SetupContext) {
    const { root, emit } = context;
    const phoneVerificationForm = ref({
      phone: {
        formatted_number: props.phoneData.val
      }
    });
    const verificationCode = ref({
      code: ''
    });
    const { timer, startTimer } = useResendTimer(root);
    const showUpdatePhone = ref<boolean>(false);
    const submittedPhone = ref<string>('');
    const { errors, serverErrors, validate } = useValidation();

    const handlePhoneCode = async (codeForm: Validation) => {
      try {
        const valid = validate(codeForm);
        if (!valid) {
          return;
        }
        const data = await globalThis.$store.dispatch(
          props.modeType === 'confirmation'
            ? 'authentication/verifyPhoneCode'
            : 'authentication/loginByToken',
          codeForm.$model.code
        );

        emit('submit', data);

        globalThis.$router.replace({
          query:
            props.modeType === 'confirmation'
              ? {
                  ...root.$route.query,
                  authPopup: AuthPopups.PHONE_CONFIRMED
                }
              : { authPopup: undefined }
        });

        if (
          props.modeType === 'login' &&
          data.account_state === UserRoleState.Vendor &&
          !data.organisation_id
        ) {
          globalThis.$router.push(
            useGetLocalizedPath('vendor/onboarding/organisation-details')
          );
        }
      } catch (error: any) {
        validate(codeForm, error);
      }
    };

    const handlePhoneUpdateSubmit = async (phoneForm: Validation) => {
      const valid = validate(phoneForm);
      if (!valid) {
        return;
      }

      if (phoneForm.$model.phone.formatted_number === submittedPhone.value) {
        errors.fields.phone = validationRules.same;
        return;
      }

      try {
        props.modeType === 'confirmation'
          ? await mutate({
              profile: {
                phone: toCamelCase(phoneForm.$model.phone)
              }
            })
          : await globalThis.$store.dispatch(
              'authentication/login',
              phoneForm.$model.phone
            );
        submittedPhone.value = phoneForm.$model.phone.formatted_number;
        showUpdatePhone.value = false;

        startTimer();
      } catch (error: any) {
        validate(phoneForm, error);
      }
    };

    const resendPhoneLogin = async (phoneForm: Validation) => {
      showUpdatePhone.value = false;
      await globalThis.$store.dispatch(
        props.modeType === 'confirmation'
          ? {
              method: 'phone',
              accountId: props.accountData.accountId
            }
          : 'authentication/login',
        phoneForm.$model.phone.formatted_number
      );
      startTimer();
    };
    const toggleChangePhoneForm = () =>
      (showUpdatePhone.value = !showUpdatePhone.value);

    watch(
      () => props.phoneData,
      () => {
        if (!props.phoneData.val) {
          globalThis.$router.replace({
            query: {
              ...root.$route.query,
              authPopup: undefined
            }
          });
        } else {
          submittedPhone.value = props.phoneData.val;
        }
      },
      { immediate: true }
    );

    return {
      errors,
      phoneVerificationForm,
      serverErrors,
      showUpdatePhone,
      submittedPhone,
      timer,
      verificationCode,
      handlePhoneUpdateSubmit,
      handlePhoneCode,
      resendPhoneLogin,
      timeZero,
      toggleChangePhoneForm
    };
  }
});
</script>

<style lang="scss">
.verification {
  &__error {
    margin-top: 12px;
  }
}
</style>
