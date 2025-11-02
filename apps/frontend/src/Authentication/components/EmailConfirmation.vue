<template>
  <div class="verification-wrapper">
    <div class="verification">
      <h1>{{ $t('code_verify.label_header') }}</h1>
      <p class="verification--info">
        {{ $t('code_verify.label_signup_email_info') }}
      </p>
      <span v-if="!showUpdateEmailForm" class="verification--phone-or-email">{{
        submittedConfirmationEmail
      }}</span>
      <form
        v-else
        class="verification--change-form"
        @submit.prevent="handleEmailUpdate($v.emailConfirmationForm)"
      >
        <WMInput
          v-model.trim="$v.emailConfirmationForm.email.$model"
          :error="errors.fields.email"
        />
        <Tip v-if="errors.general" class="verification__error" type="error">
          {{ errors.general }}
        </Tip>
        <WMButton straight icon-class-name="fa-solid fa-pen fa-lg">
          <span style="margin-left: 5px">{{
            $t('code_verify.button_label_update_email')
          }}</span>
        </WMButton>
      </form>
      <hr />
      <h3 class="verification--question">
        {{ $t('code_verify.label_question_signup_email') }}
      </h3>
      <WMButton
        color="accent"
        class="verification--button"
        icon-class-name="fa-solid fa-envelope fa-lg"
        @click.prevent="toggleUpdateEmail"
      >
        <span style="margin-left: 5px">{{
          $t('code_verify.button_label_change_login_email')
        }}</span>
      </WMButton>
      <WMButton
        color="accent"
        class="verification--button"
        :disabled="timer > 0"
        :icon-class-name="timer > 0 ? '' : 'fa-solid fa-repeat fa-lg'"
        @click.prevent="resendVerificationLink"
      >
        <span v-if="!timer" style="margin-left: 5px">
          {{ $t('code_verify.button_label_resend_login_email') }}
        </span>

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
import { validationMixin, Validation } from 'vuelidate';
import { required, email } from 'vuelidate/lib/validators';
import Tip from '@/uikit/Tip.vue';
import {
  serverValidationMixin,
  server,
  validationRules,
  useValidation,
  prefixError
} from '@/util/validation';
import { useResendTimer } from '@/util/hooks';
import { timeZero } from '@/util/filters';

export default defineComponent({
  components: {
    Tip
  },
  mixins: [validationMixin, serverValidationMixin],
  validations: {
    emailConfirmationForm: {
      email: {
        required,
        email,
        _email: server('_email')
      }
    }
  },
  props: {
    signUpData: {
      type: Object,
      default: () => {}
    }
  },
  setup(props: any, context: SetupContext) {
    const { root } = context;
    const emailConfirmationForm = ref({
      email: props.signUpData.email
    });
    const { timer, startTimer } = useResendTimer(root);
    const { errors, serverErrors, validate } = useValidation();
    const showUpdateEmailForm = ref<boolean>(false);

    const submittedConfirmationEmail = ref<string>('');

    const handleEmailUpdate = async (emailConfirmationForm: Validation) => {
      const valid = validate(emailConfirmationForm);
      if (!valid) {
        return;
      }
      const email = emailConfirmationForm.$model.email.toLowerCase();

      if (submittedConfirmationEmail.value === email) {
        errors.fields.email = validationRules.same;
        return;
      }

      try {
        const updatedUserData = {
          ...props.signUpData,
          email
        };

        await globalThis.$store.dispatch(
          'authentication/signUpEmail',
          updatedUserData
        );
        submittedConfirmationEmail.value = email;
        showUpdateEmailForm.value = false;
        startTimer();
      } catch (error: any) {
        validate(emailConfirmationForm, prefixError('email', error));
      }
    };
    const resendVerificationLink = async () => {
      await globalThis.$store.dispatch('authentication/resendVerification', {
        method: 'email',
        accountId: props.signUpData.accountId
      });
      showUpdateEmailForm.value = false;
      startTimer();
    };
    const toggleUpdateEmail = () =>
      (showUpdateEmailForm.value = !showUpdateEmailForm.value);

    watch(
      () => props.signUpData,
      () => {
        if (!props.signUpData.email) {
          globalThis.$router.replace({
            query: {
              ...root.$route.query,
              authPopup: undefined
            }
          });
        } else {
          submittedConfirmationEmail.value = props.signUpData.email;
        }
      },
      { immediate: true }
    );

    return {
      emailConfirmationForm,
      errors,
      showUpdateEmailForm,
      serverErrors,
      submittedConfirmationEmail,
      timer,
      handleEmailUpdate,
      resendVerificationLink,
      timeZero,
      toggleUpdateEmail
    };
  }
});
</script>

<style lang="scss">
.verification {
  &__error {
    margin-bottom: 12px;
  }
}
</style>
